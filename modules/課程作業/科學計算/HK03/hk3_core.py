"""HK3 影像壓縮：壓縮核心、畫圖、載入影像與報告資料（HK3.py 與 Word 說明共用的最底層檔案，不 import 其他 hk3_ 檔）。"""
from io import BytesIO
from pathlib import Path
import os
import time

import matplotlib
import numpy as np
from matplotlib.patches import Rectangle

# 【關鍵】指定 Mac 內建支援中文的字型，避免 Mac 上出現方塊亂碼（圖裡的文字都用英文，不受影響）
matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'PingFang TC', 'Microsoft JhengHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False  # 正確顯示負號

####################################################################
### 影像壓縮核心（只用 numpy；JPEG 式 DCT 壓縮 + SVD 低秩近似）
####################################################################
# 這一整段只用 numpy 與標準庫，完全不需要 scipy。
# 流程：RGB -> YCbCr(3x3 矩陣) -> 色度子取樣 -> 8x8 區塊 -> DCT(C B C^T) -> 量化
#       -> Zigzag + 零游程編碼 RLE -> Huffman 位元數 / zlib 位元組數
#       -> 解碼 RLE -> 反量化 -> IDCT(C^T D C) -> 上取樣 -> YCbCr -> RGB

# JPEG 標準亮度量化表 (ITU-T T.81 Annex K)
HK3_QY = np.array([
    [16, 11, 10, 16, 24, 40, 51, 61],
    [12, 12, 14, 19, 26, 58, 60, 55],
    [14, 13, 16, 24, 40, 57, 69, 56],
    [14, 17, 22, 29, 51, 87, 80, 62],
    [18, 22, 37, 56, 68, 109, 103, 77],
    [24, 35, 55, 64, 81, 104, 113, 92],
    [49, 64, 78, 87, 103, 121, 120, 101],
    [72, 92, 95, 98, 112, 100, 103, 99]], dtype=float)
# JPEG 標準色度量化表（色度比亮度更不敏感，量得更粗）
HK3_QC = np.array([
    [17, 18, 24, 47, 99, 99, 99, 99],
    [18, 21, 26, 66, 99, 99, 99, 99],
    [24, 26, 56, 99, 99, 99, 99, 99],
    [47, 66, 99, 99, 99, 99, 99, 99],
    [99, 99, 99, 99, 99, 99, 99, 99],
    [99, 99, 99, 99, 99, 99, 99, 99],
    [99, 99, 99, 99, 99, 99, 99, 99],
    [99, 99, 99, 99, 99, 99, 99, 99]], dtype=float)

# RGB -> YCbCr 的 3x3 矩陣（ITU-R BT.601，JPEG/JFIF 使用）。Cb、Cr 另外加 128 平移到 0~255
HK3_M = np.array([
    [0.299, 0.587, 0.114],
    [-0.168736, -0.331264, 0.5],
    [0.5, -0.418688, -0.081312]])
HK3_MINV = np.linalg.inv(HK3_M)          # 反變換就是反矩陣（約 1.402, 0.344, 0.714, 1.772）
HK3_OFF = np.array([0.0, 128.0, 128.0])

def HK3_rgb2ycc(rgb):
    # rgb: (...,3) 浮點數 0~255；每個像素的 (R,G,B) 乘上 3x3 矩陣
    return rgb @ HK3_M.T + HK3_OFF

def HK3_ycc2rgb(ycc):
    return (ycc - HK3_OFF) @ HK3_MINV.T

def HK3_dct_matrix(n=8):
    # 正交 DCT-II 矩陣：C[k,m] = a_k cos((2m+1) k pi / (2n))，a_0 = sqrt(1/n)，其他 sqrt(2/n)
    k = np.arange(n)[:, None]
    m = np.arange(n)[None, :]
    C = np.cos((2 * m + 1) * k * np.pi / (2.0 * n))
    C[0, :] *= np.sqrt(1.0 / n)
    C[1:, :] *= np.sqrt(2.0 / n)
    return C

HK3_C = HK3_dct_matrix(8)

def HK3_zigzag_order(n=8):
    # Zigzag：沿反對角線 (i+j 固定) 來回掃描，低頻排前面、高頻排後面
    cells = [(i, j) for i in range(n) for j in range(n)]
    cells.sort(key=lambda p: (p[0] + p[1], p[0] if (p[0] + p[1]) % 2 == 1 else -p[0]))
    return np.array([i * n + j for i, j in cells])

HK3_ZZ = HK3_zigzag_order(8)

def HK3_qtable(base, Q):
    # 品質係數 Q (1~100) 縮放標準量化表（與 libjpeg / PIL 相同的公式）
    Q = int(min(max(int(Q), 1), 100))
    scale = 5000 // Q if Q < 50 else 200 - 2 * Q      # libjpeg 用整數除法
    return np.clip((base * scale + 50.0) // 100.0, 1, 255)

def HK3_pad(a, mh, mw):
    # 邊緣複製補到 mh、mw 的倍數（圖片大小不是 8 的倍數時使用）
    H, W = a.shape[:2]
    ph = (-H) % mh
    pw = (-W) % mw
    if ph == 0 and pw == 0:
        return a
    pad = [(0, ph), (0, pw)] + [(0, 0)] * (a.ndim - 2)
    return np.pad(a, pad, mode='edge')

def HK3_subsample(ch):
    # 色度子取樣 4:2:0：每 2x2 個像素取平均
    ch = HK3_pad(ch, 2, 2)
    return 0.25 * (ch[0::2, 0::2] + ch[1::2, 0::2] + ch[0::2, 1::2] + ch[1::2, 1::2])

def HK3_upsample(ch, shape):
    # 上取樣：每個色度樣本複製成 2x2 (nearest)，再裁回原尺寸
    up = np.repeat(np.repeat(ch, 2, axis=0), 2, axis=1)
    return up[:shape[0], :shape[1]]

def HK3_to_blocks(ch):
    # (H,W) -> (H/8, W/8, 8, 8)
    H, W = ch.shape
    return ch.reshape(H // 8, 8, W // 8, 8).transpose(0, 2, 1, 3)

def HK3_from_blocks(b):
    nby, nbx = b.shape[:2]
    return b.transpose(0, 2, 1, 3).reshape(nby * 8, nbx * 8)

def HK3_dct_blocks(b):
    return HK3_C @ b @ HK3_C.T          # D = C B C^T（對所有區塊一次做矩陣乘法）

def HK3_idct_blocks(d):
    return HK3_C.T @ d @ HK3_C          # B = C^T D C

def HK3_quantize(D, table):
    # 量化：除以量化表再四捨五入（0.5 往遠離 0 的方向進位，與 libjpeg 一致）。這是整個流程中唯一的失真來源
    x = D / table
    return (np.sign(x) * np.floor(np.abs(x) + 0.5)).astype(np.int32)

def HK3_bitlen(a):
    # 非負整數 a 的二進位位數（0 -> 0, 1 -> 1, 2~3 -> 2, 4~7 -> 3 ...），也就是 JPEG 的 size category
    a = np.asarray(a, dtype=np.int64)
    out = np.zeros(a.shape, dtype=np.int64)
    t = a.copy()
    while t.any():
        out += (t > 0)
        t >>= 1
    return out

def HK3_rle(qblocks):
    # Zigzag 之後把每個區塊變成：DC 差值 + 一串 (零的個數 run, 非零值 val) + 區塊結束
    nby, nbx = qblocks.shape[:2]
    nb = nby * nbx
    zz = qblocks.reshape(nb, 64)[:, HK3_ZZ]
    dc = zz[:, 0]
    dcdiff = np.diff(dc, prepend=0)                  # DC 與前一個區塊的差值（相鄰區塊的 DC 很接近）
    ac = zz[:, 1:]
    bi, pi = np.nonzero(ac)                          # 非零 AC 係數的 (區塊, zigzag 位置)，依區塊排序
    vals = ac[bi, pi]
    first = np.ones(len(bi), dtype=bool)
    if len(bi) > 1:
        first[1:] = bi[1:] != bi[:-1]
    prev = np.empty_like(pi)
    if len(pi):
        prev[1:] = pi[:-1]
    prev[first] = -1
    runs = pi - prev - 1                             # 與前一個非零係數之間有幾個 0
    counts = np.bincount(bi, minlength=nb)
    last = np.full(nb, -1, dtype=np.int64)
    if len(bi):
        np.maximum.at(last, bi, pi)                  # 每個區塊最後一個非零係數的位置
    return dict(nby=nby, nbx=nbx, nb=nb, dcdiff=dcdiff.astype(np.int16), runs=runs.astype(np.uint8),
                vals=vals.astype(np.int16), counts=counts.astype(np.uint8), last=last)

def HK3_rle_decode(r):
    # RLE 的逆運算：由符號序列還原每個區塊 64 個 zigzag 係數，再還原成 8x8
    nb = r['nb']
    zz = np.zeros((nb, 64), dtype=np.int32)
    zz[:, 0] = np.cumsum(r['dcdiff'].astype(np.int64))
    counts = r['counts'].astype(np.int64)
    if len(r['vals']):
        bi = np.repeat(np.arange(nb), counts)
        cs = np.cumsum(r['runs'].astype(np.int64) + 1)
        start = np.concatenate([[0], np.cumsum(counts)[:-1]])
        base = np.concatenate([[0], cs])[start]      # 該區塊第一個符號之前的累計位置
        pos = cs - base[bi] - 1                      # 0..62，對應 zigzag 第 1..63 個
        zz[bi, pos + 1] = r['vals']
    out = np.zeros((nb, 64), dtype=np.int32)
    out[:, HK3_ZZ] = zz
    return out.reshape(r['nby'], r['nbx'], 8, 8)

def HK3_huffman_lengths(freq):
    # 由符號出現次數用 Huffman 演算法求每個符號的碼長（越常出現的符號碼越短）
    import heapq
    lens = np.zeros(len(freq), dtype=np.int64)
    heap = [(int(f), i, [i]) for i, f in enumerate(freq) if f > 0]
    if len(heap) == 1:
        lens[heap[0][2][0]] = 1
        return lens
    heapq.heapify(heap)
    uid = len(freq)
    while len(heap) > 1:
        f1, _, s1 = heapq.heappop(heap)
        f2, _, s2 = heapq.heappop(heap)
        for s in s1 + s2:
            lens[s] += 1
        heapq.heappush(heap, (f1 + f2, uid, s1 + s2))
        uid += 1
    return lens

def HK3_symbol_freq(rles):
    # 統計 DC 差值的 size category、AC 的 (run<<4 | size) 符號出現次數，以及振幅位元數
    # JPEG 的 AC 符號：長零游程每 16 個 0 多一個 ZRL(0xF0)，區塊最後一個非零係數不在最末位時要 EOB(0x00)
    dc_freq = np.zeros(12, dtype=np.int64)
    ac_freq = np.zeros(256, dtype=np.int64)
    amp = 0
    for r in rles:
        cat = HK3_bitlen(np.abs(r['dcdiff'].astype(np.int64)))
        dc_freq += np.bincount(cat, minlength=12)[:12]
        amp += int(cat.sum())
        size = HK3_bitlen(np.abs(r['vals'].astype(np.int64)))
        runs = r['runs'].astype(np.int64)
        sym = ((runs % 16) << 4) | size
        ac_freq += np.bincount(sym, minlength=256)[:256]
        ac_freq[0xF0] += int((runs // 16).sum())
        ac_freq[0x00] += int((r['last'] < 62).sum())
        amp += int(size.sum())
    return dc_freq, ac_freq, amp

def HK3_symbol_bits(rles):
    # 回傳 (總位元數 = Huffman 碼位元 + 振幅位元, 兩張表的符號數, 振幅位元數)
    dc_freq, ac_freq, amp = HK3_symbol_freq(rles)
    bits = 0
    nsym = []
    for fr in (dc_freq, ac_freq):
        lens = HK3_huffman_lengths(fr)
        bits += int((fr * lens).sum())
        nsym.append(int((fr > 0).sum()))
    return bits + amp, nsym, amp

def HK3_zlib_bytes(rles):
    # 另一種估法：把 RLE 符號（DC 差值、run、值、每區塊符號數）直接交給 zlib 壓縮
    import zlib
    parts = []
    for r in rles:
        parts += [r['dcdiff'].tobytes(), r['counts'].tobytes(), r['runs'].tobytes(), r['vals'].tobytes()]
    return len(zlib.compress(b''.join(parts), 9))

def HK3_header_bytes(ncomp, nsym, huff=True):
    # JPEG 檔頭的估計位元組數：SOI/APP0/DQT/SOF0/DHT/SOS/EOI（亮度、色度各一組 Huffman 表）
    nq = 1 if ncomp == 1 else 2
    nh = 2 if ncomp == 1 else 4
    b = 2 + 18 + nq * 67 + (13 if ncomp == 1 else 19) + (10 if ncomp == 1 else 14) + 2
    if huff:
        for n in nsym[:nh]:
            b += 21 + n
    return b

def HK3_psnr(a, b):
    mse = float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))
    if mse <= 1e-12:
        return mse, 99.0
    return mse, 10.0 * np.log10(255.0 ** 2 / mse)

def HK3_dct_codec(img, Q, chroma='4:2:0'):
    # img: (H,W,3) uint8 彩色影像，或 (H,W) uint8 灰階。回傳壓縮統計與重建影像
    img = np.asarray(img)
    gray = (img.ndim == 2)
    H, W = img.shape[:2]
    if gray:
        planes = [img.astype(np.float64)]
        qt = [HK3_qtable(HK3_QY, Q)]
        sub = [False]
    else:
        ycc = HK3_rgb2ycc(img.astype(np.float64))
        planes = [ycc[:, :, 0], ycc[:, :, 1], ycc[:, :, 2]]
        qt = [HK3_qtable(HK3_QY, Q), HK3_qtable(HK3_QC, Q), HK3_qtable(HK3_QC, Q)]
        sub = [False, chroma == '4:2:0', chroma == '4:2:0']
    rles = []
    Dfirst = None
    Qfirst = None
    nzero = 0
    ntot = 0
    for i, p in enumerate(planes):
        if sub[i]:
            p = HK3_subsample(p)
        p = HK3_pad(p, 8, 8) - 128.0                 # 邊緣補成 8 的倍數，並把中心平移到 0
        D = HK3_dct_blocks(HK3_to_blocks(p))         # 所有區塊同時做 D = C B C^T
        q = HK3_quantize(D, qt[i])
        if i == 0:
            Dfirst, Qfirst = D, q
        nzero += int((q == 0).sum())
        ntot += q.size
        rles.append(HK3_rle(q))
    # ---- 熵編碼：實際位元數 ----
    if gray:
        bits, nsym, amp = HK3_symbol_bits(rles)
        nsym = nsym + [0, 0]
    else:
        b1, n1, a1 = HK3_symbol_bits(rles[:1])
        b2, n2, a2 = HK3_symbol_bits(rles[1:])
        bits, nsym, amp = b1 + b2, n1 + n2, a1 + a2
    nbytes = int(np.ceil(bits / 8.0)) + HK3_header_bytes(1 if gray else 3, nsym)
    zbytes = HK3_zlib_bytes(rles) + HK3_header_bytes(1 if gray else 3, nsym, huff=False)
    # ---- 解碼：由 RLE 符號還原 -> 反量化 -> IDCT -> 上取樣 -> 色彩轉換 ----
    out = []
    for i, r in enumerate(rles):
        q2 = HK3_rle_decode(r)
        D2 = q2 * qt[i]
        p2 = HK3_from_blocks(HK3_idct_blocks(D2)) + 128.0
        if sub[i]:
            p2 = HK3_upsample(p2, (H, W))
        out.append(p2[:H, :W])
    if gray:
        rec = np.clip(np.round(out[0]), 0, 255).astype(np.uint8)
    else:
        rec = np.clip(np.round(HK3_ycc2rgb(np.stack(out, axis=2))), 0, 255).astype(np.uint8)
    mse, psnr = HK3_psnr(img, rec)
    raw = img.size
    return dict(Q=int(Q), chroma=('gray' if gray else chroma), recon=rec, bytes=nbytes, bytes_zlib=zbytes,
                bits_payload=bits, ratio=raw / nbytes, ratio_zlib=raw / zbytes, bpp=nbytes * 8.0 / (H * W),
                mse=mse, psnr=psnr, zero_frac=nzero / float(ntot), nnz=ntot - nzero, ncoef=ntot,
                D0=Dfirst, Q0=Qfirst, qt=qt, nsym=nsym, rles=rles, raw=raw)

def HK3_pil_jpeg(img, Q, chroma='4:2:0'):
    # 對照組：用 PIL（libjpeg）以相同的 Q 做真正的 JPEG，存在記憶體裡不寫檔
    from PIL import Image, ImageFile
    buf = BytesIO()
    im = Image.fromarray(np.asarray(img))
    kw = {}
    if np.asarray(img).ndim == 3:
        kw['subsampling'] = 2 if chroma == '4:2:0' else 0
    # optimize=True 需要比較大的編碼緩衝區（高品質時預設緩衝區不夠會出現 broken data stream）
    old = ImageFile.MAXBLOCK
    ImageFile.MAXBLOCK = max(old, 4 * np.asarray(img).size)
    try:
        try:
            im.save(buf, 'JPEG', quality=int(Q), optimize=True, **kw)
        except OSError:
            buf = BytesIO()
            im.save(buf, 'JPEG', quality=int(Q), **kw)
    finally:
        ImageFile.MAXBLOCK = old
    n = buf.tell()
    buf.seek(0)
    rec = np.array(Image.open(buf))
    mse, psnr = HK3_psnr(img, rec)
    H, W = np.asarray(img).shape[:2]
    return dict(Q=int(Q), bytes=n, recon=rec, psnr=psnr, mse=mse, bpp=n * 8.0 / (H * W), ratio=np.asarray(img).size / n)

def HK3_svd_prepare(img):
    # 每個 RGB 通道各做一次 SVD：A = U diag(S) V^T（之後取前 k 個奇異值就是低秩近似）
    return [np.linalg.svd(img[:, :, c].astype(np.float64), full_matrices=False) for c in range(img.shape[2])]

def HK3_svd_codec(img, svds, k):
    # 保留前 k 個奇異值；每個通道儲存 U[:,:k]、S[:k]、V[:,:k] 共 k(m+n+1) 個數
    # U、V 的元素介於 -1~1，用 16 位元浮點數儲存；奇異值最大可到十幾萬（超過 float16 上限），用 32 位元
    H, W = img.shape[:2]
    k = int(min(max(int(k), 1), min(H, W)))
    out = []
    for U, S, Vt in svds:
        U16 = U[:, :k].astype(np.float16).astype(np.float64)
        S32 = S[:k].astype(np.float32).astype(np.float64)
        V16 = Vt[:k, :].astype(np.float16).astype(np.float64)
        out.append((U16 * S32) @ V16)
    rec = np.clip(np.round(np.stack(out, axis=2)), 0, 255).astype(np.uint8)
    mse, psnr = HK3_psnr(img, rec)
    nums = img.shape[2] * k * (H + W + 1)
    nbytes = img.shape[2] * k * (2 * (H + W) + 4)
    return dict(k=k, recon=rec, numbers=nums, bytes=nbytes, ratio=img.size / float(nbytes),
                ratio_count=img.size / float(nums), bpp=nbytes * 8.0 / (H * W), mse=mse, psnr=psnr)

def HK3_svd_k_for_bpp(bpp, shape):
    # 給定 bpp，求 SVD 可以保留的 k（讓 SVD 與 DCT 在相同位元率下比較）
    H, W, c = shape
    k = int(round(bpp * H * W / (8.0 * c * (2 * (H + W) + 4))))
    return int(min(max(k, 1), min(H, W)))

def HK3_error_map(a, b, gain=None):
    # |原圖-重建| 對通道取平均，放大後轉成 0~255 的灰階圖
    e = np.abs(a.astype(np.float64) - b.astype(np.float64))
    if e.ndim == 3:
        e = e.mean(axis=2)
    if gain is None:
        p = np.percentile(e, 99.5)
        gain = float(np.clip(255.0 / max(p, 1.0), 1.0, 32.0))
    return np.clip(e * gain, 0, 255), gain

####################################################################
### 影像載入與報告資料（畫面與 Word 說明共用）
####################################################################
HK3_IMGNAME = 'HK3C.png'
HK3_IMG = {'path': None, 'arr': None}

def HK3_find_image():
    # 固定用作業資料夾裡的 HK3Space/HK3C.png（原本找不到會跳出檔案選擇視窗，這裡不跳）
    c = os.path.join(str(Path(__file__).resolve().parent / 'HK3Space'), HK3_IMGNAME)
    return c if os.path.isfile(c) else None

def HK3_load_image():
    # 讀成 (H,W,3) uint8 的 RGB 陣列；讀過一次就快取
    if HK3_IMG['arr'] is not None and HK3_IMG['path'] and os.path.isfile(HK3_IMG['path']):
        return HK3_IMG['arr'], HK3_IMG['path']
    from PIL import Image
    p = HK3_find_image()
    if p is None:
        return None, None
    arr = np.array(Image.open(p).convert('RGB'))
    HK3_IMG['arr'] = arr
    HK3_IMG['path'] = p
    return arr, p

def HK3_report_block(R, img, ycc):
    # --- 範例區塊（Q=50）---
    r50 = R['dct'][50]
    Yb = HK3_to_blocks(HK3_pad(ycc[:, :, 0], 8, 8) - 128.0)
    by = min(7, Yb.shape[0] - 1)       # 眼睛附近的區塊（影像比較小時取最近的合法區塊）
    bx = min(21, Yb.shape[1] - 1)
    Bs = Yb[by, bx]
    D = HK3_C @ Bs @ HK3_C.T
    qt = r50['qt'][0]
    q = HK3_quantize(D, qt)
    zz = q.reshape(64)[HK3_ZZ]
    pairs = []
    run = 0
    for v in zz[1:]:
        if v == 0:
            run += 1
        else:
            pairs.append((run, int(v)))
            run = 0
    R['block'] = dict(by=by, bx=bx, B=Bs, D=D, q=q, table=qt, zz=zz, pairs=pairs, eob=(zz[-1] == 0),
                      dcdiff=int(r50['rles'][0]['dcdiff'][by * r50['rles'][0]['nbx'] + bx]), recon=HK3_C.T @ (q * qt) @ HK3_C)
    # --- Huffman 範例（Q=50 亮度）---
    dcf, acf, amp = HK3_symbol_freq(r50['rles'][:1])
    lens = HK3_huffman_lengths(acf)
    order = np.argsort(-acf)[:10]
    R['huff_top'] = [(int(s), int(acf[s]), int(lens[s])) for s in order if acf[s] > 0]
    R['huff_nsym'] = int((acf > 0).sum())
    R['huff_avg_len'] = float((acf * lens).sum() / acf.sum())


def HK3_report(img, progress=None):
    # 計算 Word 說明需要的所有數字（每次按 Doc3 都重新計算）。回傳字典 R
    t0 = time.time()
    def say(m):
        if progress:
            progress(m)
    H, W = img.shape[:2]
    R = {'img': img, 'H': H, 'W': W, 'raw': img.size}
    R['C'] = HK3_C
    R['orth_err'] = float(np.abs(HK3_C @ HK3_C.T - np.eye(8)).max())
    R['M'] = HK3_M
    R['Minv'] = HK3_MINV
    # --- 色彩空間 ---
    ycc = HK3_rgb2ycc(img.astype(np.float64))
    R['ycc'] = ycc
    R['ycc_roundtrip_err'] = float(np.abs(HK3_ycc2rgb(ycc) - img).max())
    cb2 = HK3_subsample(ycc[:, :, 1])
    cr2 = HK3_subsample(ycc[:, :, 2])
    R['cb_sub'] = cb2
    R['cr_sub'] = cr2
    # 只做子取樣（不做 DCT 量化）造成的誤差
    ycc_s = ycc.copy()
    ycc_s[:, :, 1] = HK3_upsample(cb2, (H, W))
    ycc_s[:, :, 2] = HK3_upsample(cr2, (H, W))
    rgb_s = np.clip(np.round(HK3_ycc2rgb(ycc_s)), 0, 255).astype(np.uint8)
    R['sub_only_recon'] = rgb_s
    R['sub_only_psnr'] = HK3_psnr(img, rgb_s)[1]
    R['sub_only_samples_ratio'] = (H * W + 2 * cb2.size) / float(3 * H * W)
    # --- DCT 能量集中 ---
    yb = HK3_dct_blocks(HK3_to_blocks(HK3_pad(ycc[:, :, 0], 8, 8) - 128.0))
    R['Dy'] = yb
    zzE = (yb.reshape(-1, 64)[:, HK3_ZZ] ** 2).sum(axis=0)
    R['energy_cum'] = np.cumsum(zzE) / zzE.sum()
    R['mean_abs_D'] = np.abs(yb).mean(axis=(0, 1))
    # --- DCT：掃描各種 Q ---
    R['sweep_Qs'] = [5, 10, 20, 30, 50, 70, 90]
    R['view_Qs'] = [10, 30, 50, 90]
    R['dct'] = {}
    R['dct444'] = {}
    R['pil'] = {}
    for Q in R['sweep_Qs']:
        say('DCT-JPEG  Q=%d' % Q)
        R['dct'][Q] = HK3_dct_codec(img, Q, '4:2:0')
        R['pil'][Q] = HK3_pil_jpeg(img, Q, '4:2:0')
    for Q in [10, 50, 90]:
        say('DCT-JPEG 4:4:4  Q=%d' % Q)
        R['dct444'][Q] = HK3_dct_codec(img, Q, '4:4:4')
        R['pil'][(Q, '4:4:4')] = HK3_pil_jpeg(img, Q, '4:4:4')
    HK3_report_block(R, img, ycc)
    # --- SVD ---
    say('SVD')
    sv = HK3_svd_prepare(img)
    R['svd_S'] = np.array([x[1] for x in sv])
    R['svd_ks'] = [1, 2, 5, 10, 20, 40, 80, 128, 256]
    R['view_ks'] = [5, 20, 80]
    R['svd'] = {k: HK3_svd_codec(img, sv, k) for k in R['svd_ks']}
    R['svd_match'] = {}
    for Q in R['sweep_Qs']:
        k = HK3_svd_k_for_bpp(R['dct'][Q]['bpp'], img.shape)
        R['svd_match'][Q] = HK3_svd_codec(img, sv, k)
    R['svd_full_err'] = float(np.abs(np.stack([(U * S) @ Vt for U, S, Vt in sv], axis=2) - img).max())
    R['time'] = time.time() - t0
    return R

####################################################################
### 共用：狀態列
####################################################################
# 這一頁會變的狀態都放在這個字典裡（就地修改，不用 global）：
#   say  ＝目前這次動作的 out.progress；Doc3 產生報告時用它回報做到哪
#   job  ＝目前畫面上的是哪一個（'case-1'／'case-2'／'case-3'），拖滑桿時重畫它；None＝沒有（提示、Sweep、mkNOTE）
#   pick ＝用滑鼠在圖上點選的區塊 dict(by, bx, slider=當時兩支區塊滑桿的值)；區塊滑桿一動就作廢，改回用滑桿
HK3_STATE = {'say': None, 'job': None, 'pick': None}

def HK3_status(text):
    # 原本是控制區最下面的狀態列；這裡交給頁面圖上面那一行
    if HK3_STATE['say'] is not None:
        HK3_STATE['say'](text)

def HK3_fmt_int(n):
    # 加千分位逗號
    return format(int(n), ',')

def HK3_fmt_round(n):
    return format(int(round(n)), ',')

def HK3_block_text(ax, M, cmap, signed=True, fmt='%d', fs=5.2):
    # 把 8x8 係數畫成熱圖並在每格寫上數字（顏色用 signed log，避免 DC 太大蓋掉其他係數）
    V = np.sign(M) * np.log1p(np.abs(M)) if signed else M
    m = max(float(np.abs(V).max()), 1e-9)
    ax.imshow(V, cmap=cmap, vmin=-m, vmax=m, interpolation='nearest')
    for i in range(8):
        for j in range(8):
            v = M[i, j]
            ax.text(j, i, fmt % v, ha='center', va='center', fontsize=fs,
                    color=('#999999' if abs(v) < 0.5 else 'black'))
    ax.set_xticks([])
    ax.set_yticks([])

####################################################################
### case-3：彩色影像壓縮（DCT-JPEG / SVD）
####################################################################
def HK3_draw_case3_svd(ax4, ax5, res, H, W, raw):
    svds = res['svds']
    n = svds[0][1].shape[0]
    cols = ['#d62728', '#2ca02c', '#1f77b4']
    for c in range(3):
        ax4.semilogy(np.arange(1, n + 1), svds[c][1], color=cols[c], lw=1.2, label='RGB'[c])
        e = np.cumsum(svds[c][1] ** 2) / np.sum(svds[c][1] ** 2)
        ax5.plot(np.arange(1, n + 1), e, color=cols[c], lw=1.2, label='RGB'[c])
    for a in (ax4, ax5):
        a.axvline(res['k'], color='k', ls='--', lw=0.9)
        a.tick_params(labelsize=6)
        a.legend(fontsize=6, loc='upper right')
    ax4.set_title('(4) singular values (log), k=%d' % res['k'], fontsize=7)
    ax5.set_title('(5) cumulative energy sum(s^2)', fontsize=7)
    ax5.set_ylim(0.5, 1.01)
    lines = ['case-3  SVD low-rank  k=%d' % res['k'],
             'image  %dx%d RGB  %s B' % (W, H, HK3_fmt_int(raw)),
             '',
             'numbers kept  %s' % HK3_fmt_int(res['numbers']),
             ' = 3 k (m+n+1)',
             'stored  %s bytes' % HK3_fmt_int(res['bytes']),
             '(U,V float16; s float32)',
             'ratio (count) %.2f : 1' % res['ratio_count'],
             'ratio (bytes) %.2f : 1' % res['ratio'],
             'bpp           %.3f' % res['bpp'],
             'PSNR          %.2f dB' % res['psnr'],
             'MSE           %.2f' % res['mse']]
    return lines


def HK3_draw_case3(fig, img, method, res, ref, by, bx, path=''):
    # res：自己的壓縮結果；ref：PIL JPEG 的對照（SVD 時為 None）
    fig.clf()
    H, W = img.shape[:2]
    gs = fig.add_gridspec(2, 3, left=0.02, right=0.99, top=0.95, bottom=0.03, wspace=0.14, hspace=0.20)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[0, 2])
    ax4 = fig.add_subplot(gs[1, 0])
    ax5 = fig.add_subplot(gs[1, 1])
    ax6 = fig.add_subplot(gs[1, 2])
    rec = res['recon']
    ax1.imshow(img)
    ax1.add_patch(Rectangle((bx * 8 - 0.5, by * 8 - 0.5), 8, 8, fill=False, ec='yellow', lw=1.3))
    ax1.set_title('(1) original  (click = pick block)', fontsize=7)
    ax2.imshow(rec)
    if method.startswith('DCT'):
        ax2.set_title('(2) DCT-JPEG %s  Q=%d' % (res['chroma'], res['Q']), fontsize=7)
    else:
        ax2.set_title('(2) SVD  k=%d' % res['k'], fontsize=7)
    err, gain = HK3_error_map(img, rec)
    ax3.imshow(err, cmap='gray', vmin=0, vmax=255)
    ax3.set_title('(3) |orig - recon|  x%.0f' % gain, fontsize=7)
    for a in (ax1, ax2, ax3):
        a.set_xticks([])
        a.set_yticks([])
    raw = img.size
    if method.startswith('DCT'):
        D = res['D0'][by, bx]
        q = res['Q0'][by, bx]
        HK3_block_text(ax4, D, 'RdBu_r', True, '%.0f')
        ax4.set_title('(4) block (%d,%d) DCT coeffs, before quant.' % (by, bx), fontsize=7)
        HK3_block_text(ax5, q.astype(float), 'RdBu_r', True, '%d')
        ax5.set_title('(5) after quantization  (%d / 64 non-zero)' % int((q != 0).sum()), fontsize=7)
        lines = ['case-3  DCT-JPEG  %s  Q=%d' % (res['chroma'], res['Q']),
                 'image  %dx%d RGB  %s B' % (W, H, HK3_fmt_int(raw)),
                 '',
                 'compressed  %s bytes' % HK3_fmt_int(res['bytes']),
                 'ratio       %.2f : 1' % res['ratio'],
                 'bpp         %.3f' % res['bpp'],
                 'PSNR        %.2f dB' % res['psnr'],
                 'MSE         %.2f' % res['mse'],
                 'zero coeff  %.1f %%' % (100 * res['zero_frac']),
                 '(RLE+zlib   %s bytes)' % HK3_fmt_int(res['bytes_zlib'])]
        if ref is not None:
            lines += ['', 'PIL JPEG (libjpeg, same Q):',
                      'bytes  %s' % HK3_fmt_int(ref['bytes']),
                      'ratio  %.2f : 1' % ref['ratio'],
                      'bpp    %.3f' % ref['bpp'],
                      'PSNR   %.2f dB' % ref['psnr'],
                      'ours/PIL size = %.3f' % (res['bytes'] / float(ref['bytes']))]
    else:
        lines = HK3_draw_case3_svd(ax4, ax5, res, H, W, raw)
    ax6.axis('off')
    ax6.text(0.0, 1.0, chr(10).join(lines), family='monospace', fontsize=6.6, va='top', ha='left', transform=ax6.transAxes)
    ax6.set_title('(6) numbers', fontsize=7)
    return lines

####################################################################
### 品質掃描 Sweep：Q = 5,10,20,30,50,70,90，畫率失真曲線
####################################################################
def HK3_draw_sweep(fig, rows, chroma):
    fig.clf()
    gs = fig.add_gridspec(2, 1, height_ratios=[1.35, 1], left=0.09, right=0.97, top=0.93, bottom=0.03, hspace=0.30)
    ax = fig.add_subplot(gs[0])
    axt = fig.add_subplot(gs[1])
    rows = rows
    if rows:
        bpp = [r[1]['bpp'] for r in rows]
        ax.plot(bpp, [r[1]['psnr'] for r in rows], 'o-', color='#1f77b4', lw=1.6, label='own DCT-JPEG (%s)' % chroma)
        ax.plot([r[2]['bpp'] for r in rows], [r[2]['psnr'] for r in rows], 's--', color='#d62728', lw=1.2, ms=4, label='PIL JPEG (libjpeg)')
        ax.plot([r[3]['bpp'] for r in rows], [r[3]['psnr'] for r in rows], '^-', color='#2ca02c', lw=1.4, label='SVD (k matched to same bpp)')
        for r in rows:
            ax.annotate('Q=%d' % r[0], (r[1]['bpp'], r[1]['psnr']), textcoords='offset points', xytext=(4, -10), fontsize=6)
        ax.legend(fontsize=7, loc='lower right')
    ax.set_xlabel('bits per pixel (bpp)', fontsize=8)
    ax.set_ylabel('PSNR (dB)', fontsize=8)
    ax.set_title('Rate-distortion: PSNR vs bpp   (Q = 5, 10, 20, 30, 50, 70, 90)', fontsize=9)
    ax.tick_params(labelsize=7)
    ax.grid(True, alpha=0.3)
    axt.axis('off')
    head = ' Q    bytes   ratio    bpp   PSNR | PIL bytes   bpp   PSNR | SVD k    bpp   PSNR'
    lines = [head, '-' * len(head)]
    for Q, r, p, s in rows:
        lines.append('%3d %8d %6.2f %6.3f %6.2f | %8d %6.3f %6.2f | %5d %6.3f %6.2f'
                     % (Q, r['bytes'], r['ratio'], r['bpp'], r['psnr'], p['bytes'], p['bpp'], p['psnr'], s['k'], s['bpp'], s['psnr']))
    axt.text(0.0, 1.0, chr(10).join(lines), family='monospace', fontsize=7.2, va='top', ha='left', transform=axt.transAxes)

####################################################################
### case-1：灰階 DCT 單通道示範（資料全部在記憶體，不寫檔）
####################################################################
def HK3_case1_image():
    # 模板的合成測試圖 (x*2+y*3) % 255，原本用 plt.imsave 寫成 test_input.png，現在直接用陣列
    x = np.arange(256)[:, None]
    y = np.arange(256)[None, :]
    return ((x * 2 + y * 3) % 255).astype(np.uint8)

def HK3_draw_case1(fig, Q):
    fig.clf()
    g = HK3_case1_image()
    r = HK3_dct_codec(g, Q)
    gs = fig.add_gridspec(2, 2, left=0.04, right=0.98, top=0.93, bottom=0.04, wspace=0.12, hspace=0.20)
    a1 = fig.add_subplot(gs[0, 0])
    a2 = fig.add_subplot(gs[0, 1])
    a3 = fig.add_subplot(gs[1, 0])
    a4 = fig.add_subplot(gs[1, 1])
    a1.imshow(g, cmap='gray', vmin=0, vmax=255)
    a1.set_title('original 256x256 gray (in memory)', fontsize=7)
    a2.imshow(r['recon'], cmap='gray', vmin=0, vmax=255)
    a2.set_title('DCT compressed  Q=%d' % Q, fontsize=7)
    HK3_block_text(a3, r['qt'][0], 'viridis', False, '%d', 5.5)
    a3.set_title('luminance quantization table at Q=%d' % Q, fontsize=7)
    for a in (a1, a2):
        a.set_xticks([])
        a.set_yticks([])
    a4.axis('off')
    lines = ['case-1  gray DCT demo',
             'raw         %s bytes' % HK3_fmt_int(r['raw']),
             'compressed  %s bytes' % HK3_fmt_int(r['bytes']),
             'ratio       %.2f : 1' % r['ratio'],
             'bpp         %.3f' % r['bpp'],
             'PSNR        %.2f dB' % r['psnr'],
             'zero coeff  %.1f %%' % (100 * r['zero_frac']),
             '',
             'template reported only the',
             '"% of zeros"; here bytes and',
             'ratio come from real Huffman',
             'coded size.']
    a4.text(0.0, 1.0, chr(10).join(lines), family='monospace', fontsize=7, va='top', ha='left', transform=a4.transAxes)
    return r

####################################################################
### case-2：影像基礎（RGB、灰階、裁切、Y/Cb/Cr 通道）
####################################################################
def HK3_rgb2gray(rgb):
    # 模板的灰階公式（與 Y 通道的 0.299/0.587/0.114 相同）
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    return 0.2989 * r + 0.5870 * g + 0.1140 * b

def HK3_draw_case2(fig, img, by, bx):
    fig.clf()
    H, W = img.shape[:2]
    gray = HK3_rgb2gray(img.astype(np.float64))
    n = min(128, H, W)
    y0 = int(min(by * 8, H - n))
    x0 = int(min(bx * 8, W - n))
    crop = gray[y0:y0 + n, x0:x0 + n]          # 模板的 image3 = image2[0:129,0:129] 與註解的 128 不一致，這裡取 128x128
    ycc = HK3_rgb2ycc(img.astype(np.float64))
    gs = fig.add_gridspec(2, 3, left=0.02, right=0.99, top=0.94, bottom=0.03, wspace=0.06, hspace=0.18)
    axs = [fig.add_subplot(gs[i // 3, i % 3]) for i in range(6)]
    axs[0].imshow(img)
    axs[0].add_patch(Rectangle((x0 - 0.5, y0 - 0.5), n, n, fill=False, ec='yellow', lw=1.3))
    axs[0].set_title('RGB color %dx%dx3 uint8' % (W, H), fontsize=7)
    axs[1].imshow(gray, cmap='gray', vmin=0, vmax=255)
    axs[1].set_title('gray = 0.2989 R + 0.5870 G + 0.1140 B', fontsize=7)
    axs[2].imshow(crop, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
    axs[2].set_title('%dx%d crop at (row %d, col %d): pixels' % (n, n, y0, x0), fontsize=7)
    names = ['Y (luma)', 'Cb (blue-difference)', 'Cr (red-difference)']
    for i in range(3):
        axs[3 + i].imshow(ycc[:, :, i], cmap='gray', vmin=0, vmax=255)
        axs[3 + i].set_title(names[i], fontsize=7)
    for a in axs:
        a.set_xticks([])
        a.set_yticks([])
