"""HK3 Word 說明（Doc3）第 7~8 章。"""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from hk3_docbase import HK3_BUL, HK3_EQ, HK3_FIG, HK3_H, HK3_P, HK3_TBL
from hk3_core import (
    HK3_C,
    HK3_ZZ,
    HK3_dct_blocks,
    HK3_dct_codec,
    HK3_error_map,
    HK3_from_blocks,
    HK3_header_bytes,
    HK3_idct_blocks,
    HK3_pad,
    HK3_psnr,
    HK3_rgb2ycc,
    HK3_rle_decode,
    HK3_to_blocks,
    HK3_ycc2rgb,
)

####################################################################
### 第 7 章 解壓縮流程與 PSNR、第 8 章 實際結果
####################################################################

def HK3_sec07_box(ax, pos, texts, fc, dashed=False):
    x, y, w, h = pos
    t1, t2, t3 = texts
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.0,rounding_size=0.12', fc=fc,
                                ec='#444444', lw=1.0, ls=('--' if dashed else '-')))
    ax.text(x + w / 2, y + h * 0.77, t1, ha='center', va='center', fontsize=8.5, fontweight='bold')
    ax.text(x + w / 2, y + h * 0.48, t2, ha='center', va='center', fontsize=8)
    ax.text(x + w / 2, y + h * 0.20, t3, ha='center', va='center', fontsize=7, color='#444444')

def HK3_sec07_flow(doc, R):
    H, W = R['H'], R['W']
    fig = Figure(figsize=(7.4, 3.3))
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.0)
    ax.axis('off')
    GRN, ORG, GRY = '#d3ebd3', '#fddcb0', '#e8e8e8'
    bw, bh, gap = 2.1, 1.05, 0.5
    xs = [0.05 + i * (bw + gap) for i in range(4)]
    y1, y2 = 3.35, 1.65
    row1 = [('0 Huffman decode', 'bits -> symbols', 'lossless (only counted here)', GRY, True),
            ('1 RLE decode', 'pairs -> 64 coefficients', 'DC: running sum of diffs', GRN, False),
            ('2 Dequantize', "D' = q * T", 'rounding error is lost', ORG, False),
            ('3 IDCT', "B' = C^T D' C", '%d x %d blocks of 8x8' % (H // 8, W // 8), GRN, False)]
    row2 = [('4 Level shift', "Y' = B' + 128", 'undo the -128 shift', GRN, False),
            ('5 Upsample Cb, Cr', 'copy each sample to 2x2', 'a guess, not exact', ORG, False),
            ('6 YCbCr -> RGB', 'inverse 3x3 matrix', 'exact inverse', GRN, False),
            ('7 Round + clip', 'uint8 in 0..255', '%d x %d x 3 image' % (H, W), ORG, False)]
    for i, (a, b2, c, fc, dsh) in enumerate(row1):
        HK3_sec07_box(ax, (xs[i], y1, bw, bh), (a, b2, c), fc, dsh)
    for i, (a, b2, c, fc, dsh) in enumerate(row2):
        HK3_sec07_box(ax, (xs[i], y2, bw, bh), (a, b2, c), fc, dsh)
    ap = dict(arrowstyle='-|>', lw=1.3, color='#333333', shrinkA=0, shrinkB=0)
    for i in range(3):
        ax.annotate('', xy=(xs[i + 1], y1 + bh / 2), xytext=(xs[i] + bw, y1 + bh / 2), arrowprops=ap)
        ax.annotate('', xy=(xs[i + 1], y2 + bh / 2), xytext=(xs[i] + bw, y2 + bh / 2), arrowprops=ap)
    ym = (y1 + y2 + bh) / 2.0
    xa, xb = xs[3] + bw / 2, xs[0] + bw / 2
    ax.plot([xa, xa], [y1, ym], color='#333333', lw=1.3)
    ax.plot([xa, xb], [ym, ym], color='#333333', lw=1.3)
    ax.annotate('', xy=(xb, y2 + bh), xytext=(xb, ym), arrowprops=ap)
    ax.text(0.05, 4.75, 'Decoder: compressed file  ->  image (the original image is never used)', fontsize=9,
            fontweight='bold', va='center')
    # 圖例
    items = [(GRN, 'exact inverse operation', '-'), (ORG, 'approximate / information already lost', '-'),
             (GRY, 'skipped in this program', '--')]
    xx = 0.05
    for fc, lab, ls in items:
        ax.add_patch(Rectangle((xx, 0.55), 0.35, 0.28, fc=fc, ec='#444444', lw=1.0, ls=ls))
        ax.text(xx + 0.45, 0.69, lab, fontsize=7.5, va='center')
        xx += 3.35 if ls == '-' and fc == GRN else 4.0
    HK3_FIG(doc, fig, width=6.0, caption='圖 7-1：解碼端流程（順序與編碼端相反）。綠色是有精確反運算的步驟，橘色是只能近似還原的步驟，虛線灰色是本作業程式略過的步驟。')

def HK3_sec07_cells(ax, M, fmt, cmap, lim, title, transform=None, fs=6.5):
    vmin, vmax = lim
    vals = M if transform is None else transform(M)
    im = ax.imshow(vals, cmap=cmap, vmin=vmin, vmax=vmax, interpolation='nearest')
    for i in range(8):
        for j in range(8):
            rgba = im.cmap(im.norm(vals[i, j]))
            lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
            ax.text(j, i, fmt(M[i, j]), ha='center', va='center', fontsize=fs, color=('white' if lum < 0.5 else 'black'))
    ax.set_xticks(range(8))
    ax.set_yticks(range(8))
    ax.tick_params(labelsize=6, length=2, pad=1)
    ax.set_title(title, fontsize=8)

def HK3_sec07_i0(v):
    return '%d' % int(round(float(v)))

def HK3_sec07_f1(v):
    v = float(v)
    return '%.1f' % (0.0 if abs(v) < 0.05 else v)

def HK3_sec07_term(coef, name):
    sign = '+' if coef >= 0 else '-'
    return '%s %.3f (C_{%s} - 128)' % (sign, abs(coef), name)

def HK3_sec07_block(R):
    # 範例區塊的整個解碼過程（只做 8x8 的小計算）
    b = R['block']
    T = b['table']
    q = b['q'].astype(float)
    Dh = q * T
    Bh = b['recon']
    d = {}
    d['Dh'], d['Bh'] = Dh, Bh
    d['err_c'] = Dh - b['D']
    d['err_p'] = Bh - b['B']
    d['sse_c'] = float((d['err_c'] ** 2).sum())
    d['sse_p'] = float((d['err_p'] ** 2).sum())
    d['ratio_max'] = float(np.abs(d['err_c'] / T).max())
    d['mse'] = d['sse_p'] / 64.0
    d['psnr'] = 10.0 * np.log10(255.0 ** 2 / d['mse']) if d['mse'] > 1e-12 else 99.0
    d['maxerr'] = float(np.abs(d['err_p']).max())
    d['maxpos'] = tuple(int(t) for t in np.unravel_index(np.abs(d['err_p']).argmax(), (8, 8)))
    d['recon_dev'] = float(np.abs(Bh - HK3_C.T @ Dh @ HK3_C).max())
    d['idct_exact'] = float(np.abs(HK3_C.T @ (HK3_C @ b['B'] @ HK3_C.T) @ HK3_C - b['B']).max())
    # 由 (run, value) 還原 zigzag，再還原 8x8
    zz2 = np.zeros(64, dtype=np.int64)
    q0all = R['dct'][50]['Q0']
    flat = int(b['by']) * int(q0all.shape[1]) + int(b['bx'])
    prev_dc = 0 if flat == 0 else int(q0all.reshape(-1, 8, 8)[flat - 1][0, 0])
    zz2[0] = prev_dc + int(b['dcdiff'])          # DC = 前一個區塊的 DC + 差值
    pos = 0
    for run, val in b['pairs']:
        pos += run + 1
        zz2[pos] = val
    inv = np.zeros(64, dtype=np.int64)
    inv[HK3_ZZ] = zz2
    d['rle_ok'] = bool((inv.reshape(8, 8) == b['q']).all())
    r50 = R['dct'][50]
    d['all_ok'] = bool(np.array_equal(HK3_rle_decode(r50['rles'][0]), r50['Q0']))
    d['nblocks'] = int(r50['rles'][0]['nb'])
    return d

def HK3_sec07_block_figs(doc, R, d):
    b = R['block']
    q = b['q'].astype(float)
    sq = lambda a: np.sign(a) * np.sqrt(np.abs(a))
    fig = Figure(figsize=(7.2, 2.6))
    axs = [fig.add_subplot(1, 3, i + 1) for i in range(3)]
    fig.subplots_adjust(left=0.035, right=0.995, wspace=0.26, top=0.86, bottom=0.07)
    la = float(np.sqrt(np.abs(q).max()))
    lb = float(np.sqrt(np.abs(d['Dh']).max()))
    HK3_sec07_cells(axs[0], q, HK3_sec07_i0, 'RdBu_r', (-la, la), 'q : integers after RLE decode', transform=sq)
    HK3_sec07_cells(axs[1], d['Dh'], HK3_sec07_i0, 'RdBu_r', (-lb, lb), "D' = q * T : dequantized", transform=sq)
    le = float(np.abs(d['err_c']).max())
    HK3_sec07_cells(axs[2], d['err_c'], HK3_sec07_f1, 'RdBu_r', (-le, le), "D' - D : coefficient error")
    HK3_FIG(doc, fig, width=6.0, caption='圖 7-2：範例區塊在係數域的解碼。左：RLE 解碼後的整數 q；中：反量化後的 D^ = q 乘 T；右：D^ 減去原本的 D，也就是量化造成的係數誤差（高頻的原值全部被丟掉，誤差就是它們自己）。格內數字是真實值；左、中兩張的顏色為了看清小數值，用「正負號乘平方根」壓縮過。')
    fig = Figure(figsize=(7.2, 2.6))
    axs = [fig.add_subplot(1, 3, i + 1) for i in range(3)]
    fig.subplots_adjust(left=0.035, right=0.995, wspace=0.26, top=0.86, bottom=0.07)
    HK3_sec07_cells(axs[0], b['B'] + 128.0, HK3_sec07_i0, 'gray', (0, 255), 'original block B + 128')
    HK3_sec07_cells(axs[1], d['Bh'] + 128.0, HK3_sec07_i0, 'gray', (0, 255), "decoded block B' + 128")
    le = float(np.abs(d['err_p']).max())
    HK3_sec07_cells(axs[2], d['err_p'], HK3_sec07_f1, 'RdBu_r', (-le, le), "B' - B : pixel error")
    HK3_FIG(doc, fig, width=6.0, caption='圖 7-3：範例區塊在像素域的結果。左：原區塊（亮度，已加回 128）；中：IDCT 並加回 128 的解碼區塊；右：像素誤差 B^ 減 B。')

def HK3_sec07_psnr_curve(doc, R):
    fig = Figure(figsize=(7.0, 3.3))
    ax = fig.add_subplot(1, 1, 1)
    mse = np.logspace(np.log10(4.0), np.log10(1500.0), 200)
    ax.plot(mse, 10.0 * np.log10(255.0 ** 2 / mse), color='#555555', lw=1.6, label='PSNR = 10 log10(255^2 / MSE)')
    ax.set_xscale('log')
    for db in (20, 30, 40):
        ax.axhline(db, color='#bbbbbb', lw=0.9, ls=':')
        ax.text(1450, db + 0.5, '%d dB' % db, fontsize=7, color='#777777', ha='right')
    Qs = R['sweep_Qs']
    xs = [R['dct'][Q]['mse'] for Q in Qs]
    ys = [R['dct'][Q]['psnr'] for Q in Qs]
    ax.plot(xs, ys, 'o', color='#1f77b4', ms=5, label='measured, own DCT-JPEG (4:2:0)')
    for i, Q in enumerate(Qs):
        ax.annotate('Q=%d' % Q, (xs[i], ys[i]), textcoords='offset points', xytext=(0, 7 if i % 2 == 0 else -13),
                    ha='center', fontsize=7, color='#1f4e79')
    ax.set_xlabel('MSE (log scale)', fontsize=8)
    ax.set_ylabel('PSNR (dB)', fontsize=8)
    ax.set_ylim(14, 46)
    ax.tick_params(labelsize=7)
    ax.grid(True, which='major', color='#eeeeee')
    ax.legend(fontsize=7, loc='lower left', frameon=False)
    sec = ax.secondary_xaxis('top', functions=(np.sqrt, np.square))
    sec.set_xlabel('RMSE (gray levels)', fontsize=8)
    sec.set_xticks([2, 4, 8, 16, 32])
    sec.set_xticklabels(['2', '4', '8', '16', '32'])
    sec.tick_params(labelsize=7)
    HK3_FIG(doc, fig, width=5.8, caption='圖 7-4：PSNR 與 MSE 的關係（對數座標）與本作業 7 個 Q 的實測點。MSE 乘 10 就是 PSNR 少 10 dB；RMSE 減半就是 PSNR 多約 6 dB。')

def HK3_sec07_noise_demo(doc, R):
    img = R['img']
    y0, x0, n = 160, 150, 128
    crop = img[y0:y0 + n, x0:x0 + n]
    rng = np.random.default_rng(3)
    z = rng.standard_normal(crop.shape)
    fig = Figure(figsize=(7.2, 2.2))
    axs = [fig.add_subplot(1, 4, i + 1) for i in range(4)]
    fig.subplots_adjust(left=0.01, right=0.99, wspace=0.05, top=0.80, bottom=0.01)
    axs[0].imshow(crop, interpolation='nearest')
    axs[0].set_title('original crop', fontsize=8)
    for ax, db in zip(axs[1:], (40, 30, 20)):
        sigma = 255.0 / (10.0 ** (db / 20.0))
        noisy = np.clip(np.round(crop.astype(np.float64) + sigma * z), 0, 255).astype(np.uint8)
        _, ps = HK3_psnr(crop, noisy)
        ax.imshow(noisy, interpolation='nearest')
        ax.set_title('white noise, %.1f dB' % ps, fontsize=8)
    for ax in axs:
        ax.axis('off')
    HK3_FIG(doc, fig, width=6.0, caption='圖 7-5：「PSNR 幾 dB 長什麼樣子」的示範。在原圖局部（128x128）加上高斯白雜訊，使 PSNR 約為 40、30、20 dB。注意：JPEG 的失真是邊緣模糊與區塊，不是白雜訊，所以這只能當作 dB 數字的尺度感，不能直接當作 JPEG 的畫質。')

def HK3_sec07_step1(doc, R, state):
    HK3_H(doc, '7. 解壓縮流程與 PSNR', 1)
    H, W, raw = R['H'], R['W'], R['raw']
    r50 = R['dct'][50]
    d = HK3_sec07_block(R)
    b = R['block']
    HK3_P(doc, '壓縮只完成了一半：檔案必須能還原成影像才有意義。**解壓縮**（decoding）就是把第 3 至第 6 章的每一步「倒著走一遍」。好消息是 RLE、IDCT、色彩矩陣都有精確的反運算；壞消息是量化與色度子取樣已經把資訊丟掉了，解碼端只能「猜」回來，所以重建圖不會和原圖一模一樣。')
    HK3_P(doc, '這一章先說明解碼的每個步驟，再解釋為什麼解碼端完全不需要原圖，最後定義衡量成果的四個數字：**MSE、PSNR、壓縮比、bpp**。完整的實測結果放在第 8 章。')

    HK3_H(doc, '7.1 解碼流程總覽', 2)
    HK3_P(doc, '一句話：**解碼 = 編碼倒著走，但「量化」與「子取樣」這兩步沒有反運算**。下圖把八個方塊串起來（步驟 0 是真正的 JPEG 檔才有的步驟，下面會說明本作業為什麼略過）。')
    HK3_sec07_flow(doc, R)

    HK3_H(doc, '7.2 每一步在做什麼', 2)
    h2, w2 = R['cb_sub'].shape
    HK3_BUL(doc, '**步驟 0：Huffman 解碼（本作業略過）。**真正的 JPEG 檔裡，資料是一串 Huffman 位元流，解碼器先查表把位元還原成符號。本作業的程式只「計算」Huffman 編碼後的位元數（用來估計 bytes），並沒有真的寫出位元流，所以解碼直接從 RLE 符號開始。Huffman 編碼是無損的，不會改變重建結果，因此不影響 PSNR。')
    HK3_BUL(doc, '**步驟 1：RLE 解碼。**把每個區塊的 (run, value) 符號還原成 64 個 zigzag 係數：DC 用「前一個區塊的 DC 加上差值」（程式裡是累加 np.cumsum）；AC 依序用 run 算出每個非零係數的位置，沒填到的位置都是 0（EOB 之後全是 0）；最後依 zigzag 的逆順序排回 8x8。這一步 **完全無損**，7.4 節會用範例區塊驗證。')
    HK3_BUL(doc, '**步驟 2：反量化。**把整數 q 乘回量化表 T，得到 D^ = q 乘 T（D^ 讀作 D-hat，表示解碼端算出來的估計值，原來的 D 已經不存在了）。這 **不是** 量化的反運算：量化時 round 掉的小數部分（最多半格 T/2）永遠回不來，解碼端只能假設原係數就落在格子正中央。這是 JPEG 刻意設計的主要資訊損失（見第 5 章）。')
    HK3_BUL(doc, f'**步驟 3：反 DCT（IDCT）。**對每個 8x8 區塊計算 B^ = C^T D^ C。因為 C 是正交矩陣，C^T 就是 C 的反矩陣，所以若沒有量化，這一步能把像素完全還原：我們實測 C^T (C B C^T) C 與 B 的最大差只有 {d["idct_exact"]:.1e}（純粹是浮點數誤差）。')
    HK3_BUL(doc, '**步驟 4：加回 128。**JPEG 規定做 DCT 之前先把像素減 128，讓值以 0 為中心（範圍 −128 到 127）；解碼時要加回去。')
    HK3_BUL(doc, f'**步驟 5：色度上取樣。**4:2:0 時 Cb、Cr 只有 H/2 x W/2 個樣本（這張圖是 {h2} x {w2}）。我們用最簡單的 nearest 做法：把每個樣本複製成 2x2。這是「猜」：每 2x2 像素的平均色度，被當成這四個像素各自的色度。libjpeg 預設改用較平滑的「三角濾波」內插（fancy upsampling），8.4 節會看到這個差異對 PSNR 的影響。4:4:4 時這一步直接略過。')
    HK3_BUL(doc, '**步驟 6：YCbCr 轉回 RGB。**乘上第 3 章那個 3x3 矩陣的反矩陣（程式裡是 np.linalg.inv 算出的），展開後就是下面三式。')
    m = R['Minv']
    t_r = HK3_sec07_term(m[0, 2], 'r')
    t_gb = HK3_sec07_term(m[1, 1], 'b')
    t_gr = HK3_sec07_term(m[1, 2], 'r')
    t_b = HK3_sec07_term(m[2, 1], 'b')
    HK3_EQ(doc, ['$R = Y ' + t_r + '$', '$G = Y ' + t_gb + ' ' + t_gr + '$', '$B = Y ' + t_b + '$'], fontsize=15, width=4.6, dy=0.5)
    HK3_BUL(doc, '**步驟 7：四捨五入並 clip。**重建值是浮點數，可能略低於 0 或高於 255（例如 −3.2、259.7），必須先 round 再 clip 到 0~255 才能放回 uint8；不 clip 直接轉型會溢位出錯，亮點可能變成暗點。')
    HK3_P(doc, '把步驟 2~4 寫成算式，就是：')
    HK3_EQ(doc, ['$@hat{D}_{u,v} = q_{u,v} @times T_{u,v}$', '$@hat{B} = C^{T} @hat{D} C$', '$@hat{Y} = @hat{B} + 128$'], fontsize=16, width=3.6, dy=0.5)

    HK3_H(doc, '7.3 為什麼解碼端不需要原圖', 2)
    HK3_P(doc, '解碼器是一個「只吃檔案」的函數：影像 = Decode(檔案)。檔案裡已經有解碼需要的全部資訊；如果解碼還得拿原圖來參考，那所謂的壓縮就只是把原圖藏在別處而已。一個 JPEG 檔包含的東西如下表。')
    hdr = HK3_header_bytes(3, r50['nsym'])
    pay = int(np.ceil(r50['bits_payload'] / 8.0))
    HK3_TBL(doc, ['檔案裡的部分', '內容', '解碼端拿來做什麼'], [
        ['檔頭（SOF、SOS 等）', f'影像寬高（{W} x {H}）、通道數、取樣方式（4:2:0 或 4:4:4）', '決定要還原幾個區塊、色度要不要上取樣'],
        ['DQT 量化表', '亮度、色度各 64 個數（由 Q 縮放出來）', '步驟 2 的 T；Q 本身不用存，表就是答案'],
        ['DHT Huffman 表', f'DC、AC 各一組（亮度、色度），Q=50 時共 {sum(r50["nsym"])} 個符號', '步驟 0 把位元流切成符號'],
        ['熵編碼資料', 'DC 差值、AC 的 (run, size) 符號與振幅位元、ZRL、EOB', '步驟 0、1 還原每個區塊的整數 q'],
        ['不在檔案裡', '原圖；DCT 矩陣 C（由公式決定）；YCbCr 矩陣（JFIF 規定）', '雙方事先約好，不需要傳']],
        widths=[1.35, 2.65, 2.0], size=8.5, caption='表 7-1：JPEG 檔的內容與解碼端的用途')
    Qs_ = R['sweep_Qs']
    hshare0 = HK3_header_bytes(3, R['dct'][Qs_[0]]['nsym']) * 100.0 / R['dct'][Qs_[0]]['bytes']
    hshare50 = hdr * 100.0 / r50['bytes']
    HK3_P(doc, f'以 Q=50 為例，我們估計的 {r50["bytes"]:,} bytes 中，檔頭約 {hdr:,} bytes、熵編碼資料約 {pay:,} bytes（兩者相加正好是 {hdr + pay:,}）。檔頭是固定成本，檔案越小占比越高：Q={Qs_[0]} 時檔頭約占 {hshare0:.1f}%，Q=50 只占 {hshare50:.1f}%。')
    HK3_P(doc, '原圖只在「評量」時才登場：PSNR 要拿重建圖和原圖逐像素比較，解碼器自己並不知道誤差有多大。另一方面，同一個檔案在不同的解碼器上會得到 **幾乎** 相同的影像，但不保證逐位元相同：標準允許 IDCT 的精度與色度上取樣方式略有差異，第 8 章與 PIL 的比較就看得到這個現象。')

    HK3_H(doc, '7.4 範例區塊：從符號一路還原到像素', 2)
    npairs = len(b['pairs'])
    first = ', '.join('(%d, %d)' % (r_, v_) for r_, v_ in b['pairs'][:8])
    rle_txt = '完全相同' if d['rle_ok'] else '不一致（請檢查程式）'
    eob_txt = '，最後以 EOB 結束' if b['eob'] else '（最後一個係數本身就非零，所以不需要 EOB）'
    all_txt = '全部吻合' if d['all_ok'] else '有不吻合的區塊（請檢查程式）'
    HK3_P(doc, f'第 4~6 章用同一個區塊走過編碼（亮度，第 {b["by"]} 列、第 {b["bx"]} 行的區塊，Q=50）；現在把它的符號送進解碼器。它的符號串是：DC 差值 {b["dcdiff"]}，接著 {npairs} 組 (run, value)，開頭是 {first}, ...{eob_txt}。依步驟 1 還原出的 8x8 整數矩陣與當初量化出來的 q **{rle_txt}**；對整張圖 Q=50 的 {d["nblocks"]:,} 個亮度區塊做同樣的比對，結果 **{all_txt}**。也就是說，RLE 這一段確實是無損的，所有失真都發生在量化（以及子取樣）。')
    HK3_sec07_block_figs(doc, R, d)
    HK3_P(doc, f'**係數域**：每個係數的重建誤差都不超過量化步距的一半（實測最大 |D^ − D| / T = {d["ratio_max"]:.2f}），這正是「四捨五入」的性質。原本小於半格的高頻係數（右下角）量化成 0，重建後整個消失，誤差就是它們自己。')
    HK3_P(doc, f'**像素域**：重建值與原值的最大差是 {d["maxerr"]:.1f}（位置：區塊內第 {d["maxpos"][0]} 列、第 {d["maxpos"][1]} 行，都從 0 算起，與圖 7-3 的座標相同），整個區塊的 MSE = {d["mse"]:.1f}；若把這個區塊單獨當成一張圖，亮度的 PSNR 是 {d["psnr"]:.1f} dB。誤差的形狀由「被丟掉或被粗量化的基底影像」決定（第 4 章的 64 張基底），不是隨意的雜訊。')
    state.update(H=H, W=W, d=d, r50=r50)
    state.update(raw=raw)


def HK3_sec07_step2(doc, R, state):
    H, W, d, r50 = state['H'], state['W'], state['d'], state['r50']
    raw = state['raw']
    HK3_P(doc, f'**Parseval 的實例**：因為 C 是正交矩陣，像素域的誤差能量等於係數域的誤差能量。實測左邊 Σ(B^ − B)² = {d["sse_p"]:.3f}，右邊 Σ(D^ − D)² = {d["sse_c"]:.3f}，相差 {abs(d["sse_p"] - d["sse_c"]):.1e}。所以「在係數域丟掉多少能量，像素域就多出多少誤差能量」，這也是為什麼量化可以直接在係數域設計。')
    HK3_EQ(doc, ['$@sum_{i,j} (@hat{B}_{ij} - B_{ij})^{2} = @sum_{u,v} (@hat{D}_{uv} - D_{uv})^{2}$'], fontsize=16, width=4.6, dy=0.55)

    HK3_H(doc, '7.5 MSE 與 PSNR', 2)
    HK3_P(doc, '要說「壓縮得好不好」，必須把「畫質掉多少」變成一個數字。最常用的是 **MSE**（平均平方誤差）與由它換算出的 **PSNR**（峰值訊噪比）。直覺：MSE 是「平均每個數值差多少的平方」，RMSE = sqrt(MSE) 則是同單位（灰階）的典型誤差；PSNR 再把它放進對數尺度（單位 dB），數字越大越好，無損時 MSE = 0、PSNR 為無限大。')
    HK3_EQ(doc, ['$MSE = @frac{1}{N} @sum_{k=1}^{N} (I_{k} - @hat{I}_{k})^{2}, @quad N = 3HW$',
                 '$PSNR = 10 @log_{10} @frac{255^{2}}{MSE} = 20 @log_{10} @frac{255}{@sqrt{MSE}}$'], fontsize=16, width=5.0, dy=0.75)
    six = 20.0 * np.log10(2.0)
    HK3_P(doc, f'這裡 I 是原圖、I^ 是解碼出來的 uint8 重建圖，N = 3HW 是三個通道（R、G、B）所有像素值的總數，全部一起平均；255 是 8-bit 影像的最大值（peak）。**dB 的直覺**：因為 20 log10(2) = {six:.2f}，所以 RMSE 每減半，PSNR 就增加約 {six:.1f} dB；MSE 每除以 10，PSNR 增加 10 dB。')
    mse50, ps50 = r50['mse'], r50['psnr']
    HK3_P(doc, f'拿 Q=50 驗算：MSE = {mse50:.1f}，RMSE = {np.sqrt(mse50):.2f} 個灰階，PSNR = 10 log10(255² / {mse50:.1f}) = {10.0 * np.log10(255.0 ** 2 / mse50):.2f} dB，與程式輸出的 {ps50:.2f} dB 一致。也就是說，Q=50 的重建圖，每個數值（R、G、B）的典型誤差（RMSE）約 {np.sqrt(mse50):.0f} 個灰階，在 0~255 的範圍上約 {np.sqrt(mse50) / 255.0 * 100:.0f}%。')
    HK3_sec07_psnr_curve(doc, R)
    HK3_sec07_noise_demo(doc, R)
    bands = [('40 dB 以上', 40, 1e9, '肉眼幾乎分辨不出與原圖的差別'),
             ('30 ~ 40 dB', 30, 40, '品質良好，仔細比對才看得出失真'),
             ('20 ~ 30 dB', 20, 30, '失真可察覺：邊緣變糊、出現區塊，高壓縮的照片常落在這裡；好不好看要看內容'),
             ('20 dB 以下', -1e9, 20, '失真明顯，細節大量消失')]
    rows = []
    for name, lo, hi, desc in bands:
        qs = [Q for Q in R['sweep_Qs'] if lo <= R['dct'][Q]['psnr'] < hi]
        rows.append([name, desc, ', '.join('Q=%d' % Q for Q in qs) if qs else '（無）'])
    HK3_TBL(doc, ['PSNR 範圍', '常見的印象（經驗法則）', '本作業掃描中落在此區間的 Q'], rows, widths=[1.1, 3.3, 1.6], size=8.5,
            caption='表 7-2：PSNR 的經驗對照。這是壓縮文獻中對自然照片的常見說法，會隨影像內容改變，並不是定律')
    lo_p = min(R['dct'][Q]['psnr'] for Q in R['sweep_Qs'])
    hi_p = max(R['dct'][Q]['psnr'] for Q in R['sweep_Qs'])
    if hi_p < 30.0:
        vd = '全部低於 30 dB，按經驗法則屬於偏低的區間'
    elif lo_p >= 30.0:
        vd = '全部在 30 dB 以上，按經驗法則屬於不錯的區間'
    else:
        vd = '橫跨經驗法則中好壞不同的區間'
    HK3_P(doc, f'本作業的 7 個 Q 落在 {lo_p:.1f} ~ {hi_p:.1f} dB，{vd}。**但 PSNR 數字小不一定表示畫面難看**：例如 Q=90 的 PSNR 是 {R["dct"][90]["psnr"]:.1f} dB，縮圖看起來卻幾乎與原圖相同（圖 8-1）。使用 PSNR 時要記得它的限制：')
    HK3_BUL(doc, '它對每個像素一視同仁，不管人眼看不看得見；一樣的 MSE，誤差集中在邊緣或散在平坦區，觀感可能差很多。')
    HK3_BUL(doc, '不同影像的 PSNR 不能直接比較。HK3C.png 是只有少數顏色、毛髮高頻很多的色塊化影像，同樣的 Q 的 PSNR 很可能比一般照片低（原因見 8.8 節；本作業沒有測其他影像）。')
    HK3_BUL(doc, '本作業沒有計算 SSIM 等更貼近視覺的指標；PSNR 配合並排的圖與誤差圖一起看，才不會被單一數字誤導。')

    HK3_H(doc, '7.6 壓縮比與 bpp', 2)
    HK3_P(doc, '**壓縮比**（compression ratio, CR）回答「檔案縮小了幾倍」；**bpp**（bits per pixel）回答「平均每個像素用了幾個位元」。兩者描述同一件事，但 bpp 不受影像大小影響，也可以直接把 DCT、SVD、PIL 放在同一條橫軸上比（第 8 章的率失真圖）。')
    HK3_EQ(doc, ['$CR = @frac{3 H W}{N_{bytes}}$', '$bpp = @frac{8 N_{bytes}}{H W} = @frac{24}{CR}$'], fontsize=16, width=3.4, dy=0.7)
    nb = r50['bytes']
    bpp50 = r50['bpp']
    HK3_TBL(doc, ['量', '定義', f'本圖 Q=50 的數值'], [
        ['原始大小', 'H x W x 3 bytes（每個通道每像素 1 byte）', f'{H} x {W} x 3 = {raw:,} bytes（24 bpp）'],
        ['壓縮後大小', 'ceil(Huffman 位元數 / 8) + 檔頭估計', f'{nb:,} bytes'],
        ['壓縮比 CR', '原始 bytes / 壓縮後 bytes', f'{raw:,} / {nb:,} = {r50["ratio"]:.2f}'],
        ['位元率 bpp', '8 x 壓縮後 bytes / (H x W)', f'{bpp50:.3f} bit/像素（驗算 24 / CR = {24.0 / r50["ratio"]:.3f}）'],
        ['MSE / RMSE', '見 7.5 節', f'{mse50:.1f} / {np.sqrt(mse50):.2f}'],
        ['PSNR', '10 log10(255² / MSE)', f'{ps50:.2f} dB']],
        widths=[1.15, 2.6, 2.25], size=8.5, caption='表 7-3：四個指標的定義與 Q=50 的實測值')
    bz = r50['bytes_zlib']
    rel = max(abs(R['dct'][Q]['bytes'] / float(R['pil'][Q]['bytes']) - 1.0) for Q in R['sweep_Qs']) * 100.0
    HK3_P(doc, f'**bytes 是怎麼來的**：本作業沒有真的寫出 .jpg 檔，而是由 Huffman 最佳碼長「算出」位元數再加上檔頭估計（第 6 章）。為了確認這個估計可信，我們同時請 PIL 真的存成 JPEG 並量位元組數：7 個 Q 中，兩者最大的相對差只有 {rel:.2f}%（完整數字見 8.3 節）。作為對照，若把同樣的 RLE 符號直接交給 zlib 壓縮，Q=50 要 {bz:,} bytes，比 Huffman 多 {(bz / float(nb) - 1.0) * 100:.0f}%。')

    HK3_H(doc, '7.7 失真從哪裡來', 2)
    sub_share90 = HK3_psnr(R['img'], R['sub_only_recon'])[0] * 100.0 / R['dct'][90]['mse']
    sub_word = '它反而成為主要來源' if sub_share90 > 50.0 else '它的占比會越來越大'
    HK3_P(doc, '重建圖與原圖的差距來自四個地方，大小差很多：')
    HK3_BUL(doc, '**量化（Q 小到中等時的主要來源）**：round 掉的部分，以及被量成 0 的高頻係數。這是 JPEG 刻意設計的有損步驟，Q 越小越粗。')
    state.update(mse50=mse50, sub_share90=sub_share90, sub_word=sub_word)


def HK3_sec07_step3(doc, R, state):
    d, mse50, sub_share90, sub_word = state['d'], state['mse50'], state['sub_share90'], state['sub_word']
    HK3_BUL(doc, f'**色度子取樣**：只做 4:2:0 子取樣、完全不做 DCT，PSNR 就已經只有 {R["sub_only_psnr"]:.2f} dB（第 3 章）。這張圖的顏色邊界非常多，所以子取樣的代價比一般照片大；Q 很高、量化誤差變小時，{sub_word}（Q=90 時已占總 MSE 的 {sub_share90:.0f}%，8.6 節）。')
    HK3_BUL(doc, f'**uint8 四捨五入**：每個通道最多差 0.5，若誤差均勻分佈，MSE = 1/12 = {1.0 / 12.0:.3f}，只有 Q=50 的 MSE（{mse50:.1f}）的 1/{mse50 * 12.0:,.0f}，可以忽略。')
    HK3_BUL(doc, f'**浮點數運算**：整個編碼加解碼用 float64，IDCT 來回的誤差約 {d["idct_exact"]:.0e}，完全可以忽略。')
    HK3_P(doc, '前兩項各占多少，會在 8.6 節用實測的 4:2:0 與 4:4:4 結果拆開來看。')

    HK3_H(doc, '7.8 本章小結', 2)
    HK3_BUL(doc, '解碼 = 編碼倒著走：RLE 解碼 → 反量化 → IDCT → +128 → 色度上取樣 → YCbCr 轉 RGB → round/clip。')
    HK3_BUL(doc, '反量化與上取樣只能近似，資訊在編碼端就已經丟了；其他步驟都有精確的反運算。解碼端只需要檔案，不需要原圖。')
    HK3_BUL(doc, 'MSE/PSNR 衡量重建圖與原圖的差距，壓縮比與 bpp 衡量檔案大小；畫質與大小互相取捨，下一章用實測數字畫出這條取捨曲線。')


def HK3_docsec_07(doc, R):
    state = {}
    HK3_sec07_step1(doc, R, state)
    HK3_sec07_step2(doc, R, state)
    HK3_sec07_step3(doc, R, state)

####################################################################
### 第 8 章：實際結果
####################################################################

HK3_SEC08_C1 = '#1f77b4'
HK3_SEC08_C2 = '#d62728'
HK3_SEC08_C3 = '#2ca02c'
HK3_SEC08_C4 = '#ff7f0e'

def HK3_sec08_fancy_up(ch, shape):
    # libjpeg 的「三角濾波」(fancy upsampling) 概念：新像素 = (9 近 + 3 + 3 + 1 遠) / 16
    h, w = ch.shape
    p = np.pad(ch, 1, mode='edge')
    out = np.zeros((2 * h, 2 * w))
    for dy in (0, 1):
        for dx in (0, 1):
            ny = -1 if dy == 0 else 1
            nx = -1 if dx == 0 else 1
            a = p[1:1 + h, 1:1 + w]
            v = p[1 + ny:1 + ny + h, 1:1 + w]
            hh = p[1:1 + h, 1 + nx:1 + nx + w]
            dd = p[1 + ny:1 + ny + h, 1 + nx:1 + nx + w]
            out[dy::2, dx::2] = (9.0 * a + 3.0 * v + 3.0 * hh + dd) / 16.0
    return out[:shape[0], :shape[1]]

def HK3_sec08_decode_fancy(R, Q):
    # 與 HK3_dct_codec 的解碼端完全相同，只有色度上取樣改成三角濾波
    r = R['dct'][Q]
    H, W = R['H'], R['W']
    out = []
    for i, rl in enumerate(r['rles']):
        p = HK3_from_blocks(HK3_idct_blocks(HK3_rle_decode(rl) * r['qt'][i])) + 128.0
        if i > 0:
            p = HK3_sec08_fancy_up(p[:(H + 1) // 2, :(W + 1) // 2], (H, W))
        out.append(p[:H, :W])
    return np.clip(np.round(HK3_ycc2rgb(np.stack(out, axis=2))), 0, 255).astype(np.uint8)

def HK3_sec08_blur(img):
    a = img.astype(np.float64)
    H, W = a.shape[:2]
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge')
    out = sum(p[dy:dy + H, dx:dx + W] for dy in range(3) for dx in range(3)) / 9.0
    return np.clip(np.round(out), 0, 255).astype(np.uint8)

def HK3_sec08_ac_share(Dy):
    # 亮度 AC 能量中，zigzag 前 9 個 AC 係數占的比例
    e = (Dy.reshape(-1, 64)[:, HK3_ZZ] ** 2).sum(axis=0)
    return float(e[1:10].sum() / e[1:].sum())

def HK3_sec08_crop_psnr(a, b, y, x, n):
    return HK3_psnr(a[y:y + n, x:x + n], b[y:y + n, x:x + n])[1]

def HK3_sec08_interp(R, bpp):
    # 4:2:0 曲線（7 個 Q）在給定 bpp 處的 PSNR；用 log(bpp) 線性內插，超出掃描範圍就回傳 None
    Qs = R['sweep_Qs']
    xs = np.log([R['dct'][Q]['bpp'] for Q in Qs])
    ys = [R['dct'][Q]['psnr'] for Q in Qs]
    t = float(np.log(bpp))
    if t < xs[0] or t > xs[-1]:
        return None
    return float(np.interp(t, xs, ys))

def HK3_sec08_bytes_txt(n):
    return f'{int(n):,}'

def HK3_sec08_fig_compare(doc, R):
    img = R['img']
    nl = chr(10)
    fig = Figure(figsize=(7.2, 3.85))
    gs = fig.add_gridspec(2, 3, width_ratios=[2, 1, 1], wspace=0.04, hspace=0.34, left=0.005, right=0.995, top=0.90, bottom=0.01)
    ax0 = fig.add_subplot(gs[:, 0])
    ax0.imshow(img, interpolation='nearest')
    ax0.set_title('Original' + nl + '%s bytes (24 bpp)' % HK3_sec08_bytes_txt(R['raw']), fontsize=8.5)
    ax0.axis('off')
    for i, Q in enumerate(R['view_Qs']):
        d = R['dct'][Q]
        ax = fig.add_subplot(gs[i // 2, 1 + i % 2])
        ax.imshow(d['recon'], interpolation='nearest')
        ax.set_title('Q=%d,  PSNR %.2f dB' % (Q, d['psnr']) + nl + '%s B, %.1f:1' % (HK3_sec08_bytes_txt(d['bytes']), d['ratio']), fontsize=8)
        ax.axis('off')
    cap = '圖 8-1：左：原圖；右：Q=10、30、50、90 的重建圖（4:2:0）。每張圖上方標出 PSNR、位元組數與壓縮比。'
    HK3_FIG(doc, fig, width=6.0, caption=cap, dpi=140)

def HK3_sec08_fig_errors(doc, R, gain):
    img = R['img']
    nl = chr(10)
    fig = Figure(figsize=(7.2, 2.3))
    axs = [fig.add_subplot(1, 4, i + 1) for i in range(4)]
    fig.subplots_adjust(left=0.005, right=0.925, wspace=0.04, top=0.84, bottom=0.01)
    im = None
    for ax, Q in zip(axs, R['view_Qs']):
        em, _ = HK3_error_map(img, R['dct'][Q]['recon'], gain)
        im = ax.imshow(em, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
        mean_e = float(np.abs(img.astype(np.float64) - R['dct'][Q]['recon'].astype(np.float64)).mean())
        ax.set_title('Q=%d' % Q + nl + 'mean |error| = %.1f' % mean_e, fontsize=8)
        ax.axis('off')
    cax = fig.add_axes([0.94, 0.08, 0.014, 0.66])
    cb = fig.colorbar(im, cax=cax)
    te = np.arange(0.0, 255.0 / gain + 1e-9, 10.0)
    cb.set_ticks(list(te * gain))
    cb.set_ticklabels(['%d' % t for t in te])
    cb.ax.tick_params(labelsize=6.5, length=2)
    cb.set_label('|error| (gray levels)', fontsize=7)
    cap = f'圖 8-2：誤差圖 |原圖 − 重建圖|（R、G、B 取平均），四張圖都乘上同一個倍率 {gain:.1f}，所以可以直接比較亮度；越亮表示誤差越大，右側色條標示對應的實際誤差（灰階）。'
    HK3_FIG(doc, fig, width=6.0, caption=cap, dpi=140)

def HK3_sec08_table_main(doc, R):
    rows = []
    for Q in R['sweep_Qs']:
        d, p = R['dct'][Q], R['pil'][Q]
        rows.append([Q, HK3_sec08_bytes_txt(d['bytes']), '%.1f' % d['ratio'], '%.3f' % d['bpp'], '%.2f' % d['psnr'],
                     HK3_sec08_bytes_txt(p['bytes']), '%.2f' % p['psnr'],
                     '%+.2f' % ((d['bytes'] / float(p['bytes']) - 1.0) * 100.0), '%+.3f' % (d['psnr'] - p['psnr'])])
    HK3_TBL(doc, ['Q', 'bytes', '壓縮比', 'bpp', 'PSNR (dB)', 'PIL bytes', 'PIL PSNR (dB)', 'bytes 差 (%)', 'PSNR 差 (dB)'], rows,
            widths=[0.4, 0.75, 0.62, 0.6, 0.7, 0.75, 0.82, 0.68, 0.68], size=8.5,
            caption='表 8-1：本作業的 DCT-JPEG（4:2:0，亮度色度各自的量化表）與 PIL 在 7 個 Q 的實測。差 = 我們 − PIL，負值表示我們比 PIL 小或低。')

def HK3_sec08_table_fancy(doc, R):
    rows = []
    stats = []
    for Q in R['view_Qs']:
        d, p = R['dct'][Q], R['pil'][Q]
        rec = HK3_sec08_decode_fancy(R, Q)
        ps = HK3_psnr(R['img'], rec)[1]
        cross_n = HK3_psnr(d['recon'], p['recon'])[1]
        cross_f = HK3_psnr(rec, p['recon'])[1]
        rows.append([Q, '%.3f' % d['psnr'], '%.3f' % ps, '%.3f' % p['psnr'], '%+.3f' % (ps - p['psnr']), '%+.3f' % (ps - d['psnr']),
                     '%.1f / %.1f' % (cross_n, cross_f)])
        stats.append((Q, d['psnr'] - p['psnr'], ps - p['psnr'], ps - d['psnr'], cross_n, cross_f))
    HK3_TBL(doc, ['Q', '我們 (nearest) PSNR', '我們 (三角濾波) PSNR', 'PIL PSNR', '三角濾波 − PIL', '三角濾波 − nearest', '與 PIL 重建圖互比的 PSNR (nearest / 三角)'], rows,
            widths=[0.4, 0.9, 0.95, 0.75, 0.8, 0.8, 1.4], size=8,
            caption='表 8-2：把解碼端的色度上取樣從 nearest 換成三角濾波（libjpeg 的 fancy upsampling）之後，與 PIL 的差距（單位 dB）。')
    return stats

def HK3_sec08_fig_rd(doc, R):
    from matplotlib.ticker import NullLocator
    Qs = R['sweep_Qs']
    b1 = [R['dct'][Q]['bpp'] for Q in Qs]
    p1 = [R['dct'][Q]['psnr'] for Q in Qs]
    b2 = [R['pil'][Q]['bpp'] for Q in Qs]
    p2 = [R['pil'][Q]['psnr'] for Q in Qs]
    sv = [R['svd_match'][Q] for Q in Qs]
    b3 = [s['bpp'] for s in sv]
    p3 = [s['psnr'] for s in sv]
    fig = Figure(figsize=(7.0, 4.3))
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(b3, p3, '-^', color=HK3_SEC08_C3, ms=5, lw=1.6, label='SVD (k chosen to match the DCT bit rate)')
    ax.plot(b1, p1, '-o', color=HK3_SEC08_C1, ms=5, lw=1.8, label='Own DCT-JPEG (4:2:0)')
    ax.plot(b2, p2, linestyle='none', marker='s', mfc='none', mec=HK3_SEC08_C2, ms=9, mew=1.3, label='PIL (libjpeg) JPEG, 4:2:0')
    for i, Q in enumerate(Qs):
        ax.annotate('Q=%d' % Q, (b1[i], p1[i]), textcoords='offset points', xytext=(0, 9), ha='center', fontsize=7, color='#1f4e79')
        ax.annotate('k=%d' % sv[i]['k'], (b3[i], p3[i]), textcoords='offset points', xytext=(0, -13), ha='center', fontsize=7, color='#1e6b1e')
    j = Qs.index(50) if 50 in Qs else len(Qs) // 2
    ax.annotate('', xy=(b1[j], p1[j] - 0.15), xytext=(b1[j], p3[j] + 0.15), arrowprops=dict(arrowstyle='<->', color='#333333', lw=1.0))
    ax.text(b1[j] * 1.04, (p1[j] + p3[j]) / 2.0, 'gap %.1f dB' % (p1[j] - p3[j]), fontsize=7.5, va='center')
    ax.set_xscale('log')
    tk = [0.2, 0.3, 0.5, 1, 2, 3, 4]
    ax.set_xticks(tk)
    ax.set_xticklabels([str(t) for t in tk])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlabel('Bit rate (bits per pixel, log scale)', fontsize=8.5)
    ax.set_ylabel('PSNR (dB)', fontsize=8.5)
    ax.set_ylim(min(p3) - 2.0, max(p1) + 2.0)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, color='#e8e8e8')
    ax.legend(fontsize=8, loc='lower right', frameon=True, framealpha=0.9)
    HK3_FIG(doc, fig, width=5.9, caption='圖 8-3：率失真曲線（PSNR 對 bpp）。藍線：自己的 DCT-JPEG；紅色空心方塊：PIL 的真 JPEG（幾乎和藍線重疊）；綠線：SVD，k 取成與 DCT 相同的位元率。越靠左上角越好。')

def HK3_sec08_fig_chroma(doc, R):
    from matplotlib.ticker import NullLocator
    Q3 = [10, 50, 90]
    Qs = R['sweep_Qs']
    mse_sub = HK3_psnr(R['img'], R['sub_only_recon'])[0]
    fig = Figure(figsize=(7.2, 3.4))
    ax1 = fig.add_subplot(1, 2, 1)
    ax2 = fig.add_subplot(1, 2, 2)
    fig.subplots_adjust(left=0.075, right=0.99, wspace=0.27, bottom=0.16, top=0.93)
    ax1.plot([R['dct'][Q]['bpp'] for Q in Qs], [R['dct'][Q]['psnr'] for Q in Qs], '-o', color=HK3_SEC08_C1, ms=4, lw=1.5, label='own 4:2:0')
    ax1.plot([R['dct444'][Q]['bpp'] for Q in Q3], [R['dct444'][Q]['psnr'] for Q in Q3], '-D', color=HK3_SEC08_C4, ms=5, lw=1.5, label='own 4:4:4')
    ax1.plot([R['pil'][(Q, '4:4:4')]['bpp'] for Q in Q3], [R['pil'][(Q, '4:4:4')]['psnr'] for Q in Q3], linestyle='none', marker='s',
             mfc='none', mec=HK3_SEC08_C2, ms=8, mew=1.2, label='PIL 4:4:4')
    for Q in Q3:
        ax1.annotate('Q=%d' % Q, (R['dct444'][Q]['bpp'], R['dct444'][Q]['psnr']), textcoords='offset points', xytext=(5, -11), fontsize=7, color='#b35a00')
    ax1.axhline(R['sub_only_psnr'], color='#777777', ls='--', lw=1.0)
    ax1.text(0.2, R['sub_only_psnr'] + 0.35, 'subsampling only (no DCT): %.1f dB' % R['sub_only_psnr'], fontsize=7, color='#555555')
    ax1.set_xscale('log')
    tk = [0.2, 0.5, 1, 2, 4, 6]
    ax1.set_xticks(tk)
    ax1.set_xticklabels([str(t) for t in tk])
    ax1.xaxis.set_minor_locator(NullLocator())
    ax1.set_xlabel('Bit rate (bpp, log scale)', fontsize=8)
    ax1.set_ylabel('PSNR (dB)', fontsize=8)
    ax1.tick_params(labelsize=7)
    ax1.grid(True, color='#e8e8e8')
    ax1.legend(fontsize=7, loc='lower right')
    ax1.set_title('(a) rate-distortion', fontsize=8.5)
    for i, Q in enumerate(Q3):
        m444, m420 = R['dct444'][Q]['mse'], R['dct'][Q]['mse']
        ax2.bar(i - 0.21, m444, 0.38, color=HK3_SEC08_C4, label=('4:4:4 measured' if i == 0 else None))
        ax2.bar(i + 0.21, m444, 0.38, color=HK3_SEC08_C4, alpha=0.5, label=('4:2:0 = quantization part' if i == 0 else None))
        ax2.bar(i + 0.21, mse_sub, 0.38, bottom=m444, color='#999999', label=('+ subsampling-only part' if i == 0 else None))
        ax2.plot([i + 0.21 - 0.19, i + 0.21 + 0.19], [m420, m420], color='black', lw=2.0, label=('4:2:0 measured' if i == 0 else None))
        ax2.text(i - 0.21, m444 + 8, '%.0f' % m444, ha='center', fontsize=7)
        ax2.text(i + 0.21, max(m420, m444 + mse_sub) + 8, '%.0f' % m420, ha='center', fontsize=7)
    ax2.set_xticks(range(len(Q3)))
    ax2.set_xticklabels(['Q=%d' % Q for Q in Q3], fontsize=8)
    ax2.set_ylabel('MSE (lower is better)', fontsize=8)
    ax2.tick_params(labelsize=7)
    ax2.set_ylim(0, max(R['dct'][Q]['mse'] for Q in Q3) * 1.38)
    ax2.legend(fontsize=6.5, loc='upper right', frameon=False)
    ax2.set_title('(b) where the 4:2:0 error comes from', fontsize=8.5)
    HK3_FIG(doc, fig, width=6.0, caption='圖 8-4：(a) 4:2:0 與 4:4:4 的率失真；虛線是「只做子取樣、不做 DCT」的 PSNR。(b) 把 4:2:0 的 MSE 拆成「量化（等於 4:4:4 的 MSE）」加上「只做子取樣的 MSE」，黑線是實測的 4:2:0 MSE，與兩者相加很接近。', dpi=140)

def HK3_sec08_table_chroma(doc, R):
    rows = []
    for Q in [10, 50, 90]:
        a, b = R['dct'][Q], R['dct444'][Q]
        g = HK3_sec08_interp(R, b['bpp'])
        gtxt = ('%+.2f' % (b['psnr'] - g)) if g is not None else '超出掃描範圍'
        rows.append([Q, HK3_sec08_bytes_txt(a['bytes']), '%.2f' % a['psnr'], HK3_sec08_bytes_txt(b['bytes']), '%.2f' % b['psnr'],
                     '%+.1f' % ((b['bytes'] / float(a['bytes']) - 1.0) * 100.0), '%+.2f' % (b['psnr'] - a['psnr']), gtxt])
    HK3_TBL(doc, ['Q', '4:2:0 bytes', '4:2:0 PSNR', '4:4:4 bytes', '4:4:4 PSNR', 'bytes 增加 (%)', 'PSNR 增加 (dB)', '同 bpp 比 4:2:0 曲線 (dB)'], rows,
            widths=[0.4, 0.8, 0.75, 0.8, 0.75, 0.8, 0.8, 0.9], size=8,
            caption='表 8-3：4:2:0 與 4:4:4（同一個 Q）。最後一欄：4:4:4 的點相對於 4:2:0 曲線（用 log bpp 線性內插）在相同 bpp 處的 PSNR 差；Q=90 的 bpp 超出 4:2:0 掃描範圍，不外插。')

def HK3_sec08_fig_zoom(doc, R, y0, x0, n):
    img = R['img']
    nl = chr(10)
    Qs = [10, 50, 90]
    crop = img[y0:y0 + n, x0:x0 + n]
    recs = [R['dct'][Q]['recon'][y0:y0 + n, x0:x0 + n] for Q in Qs]
    _, g = HK3_error_map(crop, recs[0])
    fig = Figure(figsize=(7.2, 3.9))
    axs = [[fig.add_subplot(2, 4, r * 4 + c + 1) for c in range(4)] for r in range(2)]
    fig.subplots_adjust(left=0.005, right=0.995, wspace=0.04, hspace=0.24, top=0.90, bottom=0.01)
    axs[0][0].imshow(crop, interpolation='nearest')
    axs[0][0].set_title('Original' + nl + '64x64 crop', fontsize=8)
    axs[1][0].imshow(crop, interpolation='nearest')
    axs[1][0].set_title('Original + 8x8 grid', fontsize=8)
    for t in range(8, n, 8):
        axs[1][0].axvline(t - 0.5, color='#00c8ff', lw=0.6, alpha=0.7, snap=False)
        axs[1][0].axhline(t - 0.5, color='#00c8ff', lw=0.6, alpha=0.7, snap=False)
    for c, Q in enumerate(Qs):
        ps = HK3_psnr(crop, recs[c])[1]
        axs[0][c + 1].imshow(recs[c], interpolation='nearest')
        axs[0][c + 1].set_title('Q=%d' % Q + nl + 'local PSNR %.1f dB' % ps, fontsize=8)
        em, _ = HK3_error_map(crop, recs[c], g)
        axs[1][c + 1].imshow(em, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
        axs[1][c + 1].set_title('error x%.1f' % g, fontsize=8)
        for t in range(8, n, 8):
            axs[1][c + 1].axvline(t - 0.5, color='#00c8ff', lw=0.6, alpha=0.6, snap=False)
            axs[1][c + 1].axhline(t - 0.5, color='#00c8ff', lw=0.6, alpha=0.6, snap=False)
    for r in range(2):
        for c in range(4):
            axs[r][c].axis('off')
    cap = f'圖 8-5：眼睛附近 {n}x{n} 的放大（原圖第 {y0} 列、第 {x0} 行起，像素以最近鄰放大）。上排：原圖與 Q=10、50、90 的重建；下排：對應的誤差圖（同一倍率），淡藍色格線是 8x8 區塊邊界。'
    HK3_FIG(doc, fig, width=6.0, caption=cap, dpi=140)

def HK3_sec08_regions(R):
    return [('A', 'eye', 32, 144), ('B', 'cheek', 160, 136), ('C', 'nose', 208, 216), ('D', 'fur', 128, 8)]

def HK3_sec08_fig_regions(doc, R, n):
    img = R['img']
    regs = HK3_sec08_regions(R)
    Qs = [10, 50, 90]
    shades = ['#c6dbef', '#6baed6', '#08519c']
    fig = Figure(figsize=(7.2, 3.1))
    ax0 = fig.add_axes([0.01, 0.03, 0.34, 0.9])
    ax1 = fig.add_axes([0.43, 0.14, 0.56, 0.74])
    ax0.imshow(img, interpolation='nearest')
    for lab, name, y, x in regs:
        ax0.add_patch(Rectangle((x - 0.5, y - 0.5), n, n, fill=False, ec='#ffe600', lw=1.6))
        ax0.text(x + 3, y + 3, lab, color='black', fontsize=8, fontweight='bold', va='top', ha='left',
                 bbox=dict(boxstyle='square,pad=0.15', fc='#ffe600', ec='none'))
    ax0.axis('off')
    ax0.set_title('regions (64x64)', fontsize=8)
    labels = [lab + ' ' + name for lab, name, _, _ in regs] + ['whole image']
    allv = []
    for qi, Q in enumerate(Qs):
        rec = R['dct'][Q]['recon']
        vals = [HK3_sec08_crop_psnr(img, rec, y, x, n) for _, _, y, x in regs] + [R['dct'][Q]['psnr']]
        allv += vals
        xs = np.arange(len(vals)) + (qi - 1) * 0.26
        ax1.bar(xs, vals, 0.25, color=shades[qi], label='Q=%d' % Q)
        for xv, v in zip(xs, vals):
            ax1.text(xv, v + 0.25, '%.1f' % v, ha='center', fontsize=6.5)
    ax1.set_xticks(np.arange(len(labels)))
    ax1.set_xticklabels(labels, fontsize=7.5)
    ax1.set_ylabel('PSNR (dB)', fontsize=8)
    ax1.set_ylim(float(np.floor(min(allv))) - 2.0, float(np.ceil(max(allv))) + 4.0)
    ax1.tick_params(labelsize=7)
    ax1.grid(True, axis='y', color='#e8e8e8')
    ax1.set_axisbelow(True)
    ax1.legend(fontsize=7.5, loc='upper left', ncol=3, frameon=False)
    ax1.set_title('local PSNR of the decoded image (4:2:0)', fontsize=8.5)
    HK3_FIG(doc, fig, width=6.0, caption='圖 8-6：左：四個 64x64 的區域（眼睛、臉頰、鼻子、毛髮）；右：各區域與整張圖在 Q=10、50、90 的局部 PSNR（局部 PSNR 是只用該區域的像素算的 MSE）。', dpi=140)

def HK3_sec08_step1(doc, R, state):
    HK3_H(doc, '8. 實際結果', 1)
    img = R['img']
    H, W, raw = R['H'], R['W'], R['raw']
    Qs = R['sweep_Qs']
    D, P = R['dct'], R['pil']
    ncol = len(np.unique(img.reshape(-1, 3).astype(np.int64) @ np.array([65536, 256, 1])))
    q0, q1 = Qs[0], Qs[-1]
    gaps = [D[Q]['psnr'] - R['svd_match'][Q]['psnr'] for Q in Qs]
    plo, phi = min(D[Q]['psnr'] for Q in Qs), max(D[Q]['psnr'] for Q in Qs)
    HK3_P(doc, f'前面七章把流水線一步一步拆開；這一章把它真的跑在 HK3C.png（{W} x {H} 彩色，只有 {ncol} 種顏色，原始 {raw:,} bytes）上，看實際能壓多小、畫質掉多少。所有數字都是執行本程式時當場算出來的，比較對象有三組：**自己寫的 DCT-JPEG**（只用 numpy）、**PIL（libjpeg）存出的真正 JPEG**（對照組），以及 **同位元率的 SVD**（原理見第 9 章）。')
    HK3_P(doc, '先給結論，後面各節再逐一檢驗：')
    HK3_BUL(doc, f'我們的實作與 PIL 在同一個 Q 下的大小與畫質幾乎一樣（8.3、8.4 節），證明整條流程是對的。')
    HK3_BUL(doc, f'Q 從 {q0} 到 {q1}，壓縮比從 {D[q0]["ratio"]:.0f}:1 降到 {D[q1]["ratio"]:.1f}:1，PSNR 從 {D[q0]["psnr"]:.1f} dB 升到 {D[q1]["psnr"]:.1f} dB（8.3 節）。')
    HK3_BUL(doc, f'這張圖的 PSNR 只落在 {plo:.1f} ~ {phi:.1f} dB，主要是影像本身的特性（顏色邊界多、高頻多），不是程式出錯（8.8 節有對照實驗）。')
    HK3_BUL(doc, f'同樣的位元率下，SVD 比 DCT 低 {min(gaps):.1f} ~ {max(gaps):.1f} dB（8.5 節；原因在第 9 章）。')

    HK3_H(doc, '8.1 原圖與重建圖並排', 2)
    HK3_P(doc, '先用眼睛看。下圖把原圖和 Q=10、30、50、90 的重建圖放在一起，每張圖上方標出 PSNR、位元組數與壓縮比。')
    HK3_sec08_fig_compare(doc, R)
    HK3_P(doc, f'縮小後的第一印象：**Q=90 與原圖幾乎分不出差別**；Q=50 的整體構圖與顏色都在，但毛髮的細紋被抹平；Q=10 時色塊已經明顯，眼睛、鼻子一帶出現一塊一塊的顏色。這時檔案從 {raw:,} bytes 降到 {D[10]["bytes"]:,} bytes（小了 {D[10]["ratio"]:.0f} 倍），代價是 PSNR 只剩 {D[10]["psnr"]:.1f} dB。細節見 8.7 節的放大圖。')

    HK3_H(doc, '8.2 誤差圖：失真長在哪裡', 2)
    gains = [HK3_error_map(img, D[Q]['recon'])[1] for Q in R['view_Qs']]
    gain = float(min(gains))
    HK3_P(doc, f'PSNR 只是一個數字。把 |原圖 − 重建圖|（R、G、B 取平均）乘上放大倍率畫出來，就能看見誤差在哪裡。為了公平比較，四張圖用 **同一個** 倍率 {gain:.1f}（取四個 Q 各自的自動倍率中最小的，這樣誤差最大的 Q=10 也不會大量飽和）；越亮表示誤差越大。')
    HK3_sec08_fig_errors(doc, R, gain)
    me = {}
    for Q in R['view_Qs']:
        me[Q] = float(np.abs(img.astype(np.float64) - D[Q]['recon'].astype(np.float64)).mean())
    vq = R['view_Qs']
    HK3_P(doc, f'三個觀察：（1）誤差幾乎都長在 **顏色邊界與高頻紋理** 上：毛髮、眼睛輪廓、鼻孔與鬍鬚；臉頰上藍色的大色塊內部（量化後只剩 DC 與少數低頻係數就夠表達）誤差很小，在圖上是暗的。（2）Q 越大整張圖越暗：平均絕對誤差從 Q={vq[0]} 的 {me[vq[0]]:.1f} 降到 Q={vq[-1]} 的 {me[vq[-1]]:.1f} 個灰階。（3）即使在 Q={vq[-1]}，毛髮區仍然是亮點最多的地方，這些高頻細節要花很多位元才保得住（第 5 章：量化表右下角的步距比左上角大得多）。')

    HK3_H(doc, '8.3 完整結果表', 2)
    HK3_P(doc, '下表是 7 個 Q 的完整實測。「bytes 差」是 (我們 − PIL) / PIL，「PSNR 差」是 我們 − PIL；PIL 是用 PIL 的 JPEG 存檔（optimize=True，與我們相同的 4:2:0 與標準量化表）。')
    HK3_sec08_table_main(doc, R)
    rel = [(D[Q]['bytes'] / float(P[Q]['bytes']) - 1.0) * 100.0 for Q in Qs]
    dps = [D[Q]['psnr'] - P[Q]['psnr'] for Q in Qs]
    nsmall = sum(1 for v in rel if v < 0)
    def sl(Qa, Qb):
        return (D[Qb]['psnr'] - D[Qa]['psnr']) / np.log2(D[Qb]['bytes'] / float(D[Qa]['bytes']))
    s_first, s_last = sl(Qs[0], Qs[1]), sl(Qs[-2], Qs[-1])
    HK3_P(doc, f'**怎麼讀這張表**：位元組數隨 Q 單調上升，從 Q={q0} 的 {D[q0]["bytes"]:,} 到 Q={q1} 的 {D[q1]["bytes"]:,}（乘上 {D[q1]["bytes"] / float(D[q0]["bytes"]):.0f} 倍），PSNR 隨之上升 {D[q1]["psnr"] - D[q0]["psnr"]:.1f} dB。Q=50 是常見的折衷點：壓縮比 {D[50]["ratio"]:.1f}:1、{D[50]["bpp"]:.2f} bpp、PSNR {D[50]["psnr"]:.1f} dB。Q={q0} 雖然壓到 {D[q0]["ratio"]:.0f}:1，PSNR 卻不到 {np.ceil(D[q0]["psnr"]):.0f} dB，畫面已經嚴重失真。')
    steeper = s_last > s_first
    trend_txt = '越往高畫質走，每多花一倍位元組換到的 dB 反而越多' if steeper else '越往高畫質走，每多花一倍位元組換到的 dB 越少（報酬遞減）'
    HK3_P(doc, f'**把位元組數乘 2 能換到多少 dB？**這是衡量「再多花位元值不值得」的好指標：Q={Qs[0]}→{Qs[1]} 每乘 2 約換到 {s_first:.1f} dB；Q={Qs[-2]}→{Qs[-1]} 每乘 2 約換到 {s_last:.1f} dB。也就是說在這張圖上，整體趨勢是{trend_txt}（這是量測到的趨勢，本作業沒有進一步分析原因）。')

    HK3_H(doc, '8.4 為什麼和 PIL 這麼接近，差在哪裡', 2)
    smaller_txt = ('全部 %d 個 Q 都' % len(Qs)) if nsmall == len(Qs) else ('%d 個 Q 中有 %d 個' % (len(Qs), nsmall))
    HK3_P(doc, f'表 8-1 最右兩欄顯示：我們的 bytes 與 PIL 相差 {min(rel):+.2f}% ~ {max(rel):+.2f}%（{smaller_txt}比 PIL 小），PSNR 相差 {min(dps):+.3f} ~ {max(dps):+.3f} dB。這是預期的，因為兩者做的是 **同一件事**：BT.601 色彩矩陣、4:2:0 子取樣（2x2 平均）、8x8 DCT、同一組標準量化表與同一個 Q 縮放公式（已對 Q=1~100 驗證與 libjpeg 一致）、zigzag + RLE、最佳 Huffman。決定位元組數與失真的主要因素（量化表與係數統計）完全相同，結果當然接近。剩下的小差異來自實作細節，逐項看：')
    HK3_BUL(doc, f'**bytes**：我們的 bytes 是由理想 Huffman 碼長「算出來」的估計，沒有真的產生位元流；真正的 JPEG 檔還有 byte stuffing（資料裡每個 0xFF 後面要補一個 0x00）、碼長上限 16 位元、檔尾對齊等細節，我們沒有逐項模擬。我們{smaller_txt}比 PIL 小，與「估計漏算了一些真實開銷」的方向一致，但我們沒有逐項驗證這個解釋，只把它當作可能原因。')
    HK3_BUL(doc, '**PSNR**：這一項我們做了實驗。libjpeg 解碼時預設用「三角濾波」做色度上取樣（新像素 = 最近的樣本 9/16 + 水平與垂直相鄰的樣本各 3/16 + 對角樣本 1/16），而我們用最簡單的複製成 2x2（nearest）。把我們的解碼端改成三角濾波、其他步驟完全不動，結果如下表。')
    stats = HK3_sec08_table_fancy(doc, R)
    dev_n = max(abs(t[1]) for t in stats)
    dev_f = max(abs(t[2]) for t in stats)
    shrink = dev_f < dev_n
    better = all(t[5] > t[4] for t in stats)
    state.update(D=D, P=P, Q=Q, Qs=Qs)
    state.update(better=better, dev_f=dev_f, dev_n=dev_n, dps=dps)
    state.update(gaps=gaps, img=img, ncol=ncol, q0=q0)
    state.update(q1=q1, rel=rel, shrink=shrink, stats=stats)
    state.update(steeper=steeper)


def HK3_sec08_step2(doc, R, state):
    D, P, Q, Qs = state['D'], state['P'], state['Q'], state['Qs']
    better, dev_f, dev_n, gaps = state['better'], state['dev_f'], state['dev_n'], state['gaps']
    img, q0, q1, shrink = state['img'], state['q0'], state['q1'], state['shrink']
    stats, steeper = state['stats'], state['steeper']
    if shrink and dev_f < dev_n / 3.0:
        concl = '這支持「PSNR 的剩餘差異主要來自 **色度上取樣的方式**，而不是 DCT、量化或 Huffman」的說法。'
    else:
        concl = '差距沒有明顯縮小，所以色度上取樣不是唯一的原因，其餘來源本作業沒有逐項拆解。'
    cross_txt = '兩張重建圖互相比較的 PSNR 也提高了（最右欄）。' if better else '兩張重建圖互相比較的 PSNR（最右欄）沒有一致地提高。'
    HK3_P(doc, f'換成三角濾波之後，我們與 PIL 的 PSNR 差距從最大 {dev_n:.3f} dB {"縮小" if shrink else "變成"}到最大 {dev_f:.3f} dB，{cross_txt}{concl}')
    if stats[0][3] > 0 > stats[-1][3]:
        why = f'三角濾波在 Q={stats[0][0]} 比 nearest 好 {stats[0][3]:+.3f} dB，但在 Q={stats[-1][0]} 變成 {stats[-1][3]:+.3f} dB。一個合理的解釋是：色度被量得很粗時，平滑能幫忙；色度很準時，平滑反而把這張圖原本銳利的顏色邊界抹掉（我們沒有進一步驗證）。'
    else:
        why = f'三角濾波比 nearest 的 PSNR 在 Q={stats[0][0]} 是 {stats[0][3]:+.3f} dB，在 Q={stats[-1][0]} 是 {stats[-1][3]:+.3f} dB。'
    HK3_P(doc, f'另一個現象（倒數第二欄）：{why}因為兩種做法的 PSNR 差最大只有 {max(abs(t[3]) for t in stats):.3f} dB，本章其餘的比較沿用程式預設的 nearest，說明起來也最簡單。')

    HK3_H(doc, '8.5 率失真曲線：DCT、PIL 與 SVD', 2)
    HK3_P(doc, '壓縮的本質是在「位元率」與「失真」之間取捨。把每個 Q 當成一個工作點，橫軸是 bpp（越右越大、越不省空間），縱軸是 PSNR（越高越好），連起來就是 **率失真曲線**。曲線越靠左上角代表「用更少位元換到更好畫質」。下圖同時畫出三組：自己的 DCT、PIL 的 JPEG，以及 SVD（k 取成與 DCT 相同的位元率，所以三組在橫軸上是對齊的）。')
    HK3_sec08_fig_rd(doc, R)
    svs = [R['svd_match'][Q] for Q in Qs]
    jq = Qs.index(50)
    qbeat = next((Q for Q in Qs if D[Q]['psnr'] >= svs[-1]['psnr']), Qs[-1])
    HK3_BUL(doc, f'**DCT 與 PIL 幾乎重疊**（紅框落在藍點上），再次說明我們的流程與 libjpeg 等價。')
    shape_txt = '在對數橫軸上曲線向上彎，越往右越陡，與 8.3 節「每乘 2 換到的 dB 越來越多」是同一件事。' if steeper else '在對數橫軸上曲線越往右越平緩，與 8.3 節的報酬遞減是同一件事。'
    low_txt = '整段都比 DCT 低' if all(g > 0 for g in gaps) else '在多數位元率都比 DCT 低'
    gap_txt = '擴大' if gaps[-1] > gaps[0] else '縮小'
    HK3_BUL(doc, f'**DCT 曲線的形狀**：位元率從 {D[q0]["bpp"]:.2f} 增加到 {D[q1]["bpp"]:.2f} bpp（{D[q1]["bpp"] / D[q0]["bpp"]:.0f} 倍），PSNR 增加 {D[q1]["psnr"] - D[q0]["psnr"]:.1f} dB；{shape_txt}')
    HK3_BUL(doc, f'**SVD {low_txt}**，差距從低位元率的 {gaps[0]:.1f} dB {gap_txt}到高位元率的 {gaps[-1]:.1f} dB。例如 Q=50（{D[50]["bpp"]:.2f} bpp）：DCT {D[50]["psnr"]:.1f} dB，SVD（k={svs[jq]["k"]}）只有 {svs[jq]["psnr"]:.1f} dB，差 {gaps[jq]:.1f} dB。更直接的對比：SVD 用到 {svs[-1]["bpp"]:.2f} bpp（k={svs[-1]["k"]}）才 {svs[-1]["psnr"]:.1f} dB，DCT 只用 {D[qbeat]["bpp"]:.2f} bpp（Q={qbeat}）就有 {D[qbeat]["psnr"]:.1f} dB。原因（基底要存、是全域的、沒有量化與熵編碼）留到第 9 章。')
    HK3_BUL(doc, 'SVD 的比較只在「我們定義的儲存方式」下成立：U、V 用 float16、奇異值用 float32，沒有再做量化或熵編碼。若替 SVD 的 U、V 也做量化與熵編碼，差距可能會縮小，但本作業沒有試，所以不下結論。')

    HK3_H(doc, '8.6 色度子取樣：4:2:0 與 4:4:4', 2)
    h2c, w2c = R['cb_sub'].shape
    mse_sub = HK3_psnr(img, R['sub_only_recon'])[0]
    HK3_P(doc, f'**色度子取樣**把 Cb、Cr 的樣本數砍成 1/4（第 3 章），總樣本數變成原來的 {R["sub_only_samples_ratio"]:.0%}。4:4:4 的 Cb、Cr 用完整解析度做 DCT；4:2:0 的 Cb、Cr 只有 {h2c} x {w2c}。我們在 Q=10、50、90 各跑一次 4:4:4（以及 PIL 的 4:4:4 作對照）。左圖是率失真曲線；右圖把 4:2:0 的 MSE 拆成兩塊：**量化誤差**（等於 4:4:4 的 MSE，因為 4:4:4 沒有子取樣）加上 **只做子取樣的誤差**（第 3 章量過：PSNR {R["sub_only_psnr"]:.1f} dB，換算成 MSE = {mse_sub:.1f}）。')
    HK3_sec08_fig_chroma(doc, R)
    HK3_sec08_table_chroma(doc, R)
    c3 = [10, 50, 90]
    inc = {Q: (R['dct444'][Q]['bytes'] / float(D[Q]['bytes']) - 1.0) * 100.0 for Q in c3}
    dpq = {Q: R['dct444'][Q]['psnr'] - D[Q]['psnr'] for Q in c3}
    pil_dp = R['pil'][(90, '4:4:4')]['psnr'] - P[90]['psnr']
    tot = {Q: R['dct444'][Q]['mse'] + mse_sub for Q in c3}
    dev = max(abs(tot[Q] / D[Q]['mse'] - 1.0) for Q in c3) * 100.0
    sh = {Q: mse_sub / D[Q]['mse'] * 100.0 for Q in c3}
    g10 = HK3_sec08_interp(R, R['dct444'][10]['bpp'])
    g50 = HK3_sec08_interp(R, R['dct444'][50]['bpp'])
    grow_txt = 'Q 越高差距越大；' if dpq[10] < dpq[50] < dpq[90] else '三個 Q 的差距沒有單調變化；'
    HK3_P(doc, f'**同一個 Q 的比較**：4:4:4 比 4:2:0 多花 {inc[10]:.0f}%、{inc[50]:.0f}%、{inc[90]:.0f}% 的 bytes（Q=10、50、90），PSNR 多 {dpq[10]:.2f}、{dpq[50]:.2f}、{dpq[90]:.2f} dB。{grow_txt}PIL 也是同樣的趨勢（Q=90 時 PIL 的 4:4:4 比 4:2:0 多 {pil_dp:.2f} dB）。')
    uncorr = '可見這兩種誤差大致互不相關，MSE 可以近似地直接相加' if dev < 5.0 else '兩者的差距不算小，MSE 相加只是粗略的近似'
    shift_txt = '子取樣就從次要變成主導' if sh[10] < 50.0 < sh[90] else '子取樣的占比越來越高'
    HK3_P(doc, f'**右圖解釋了為什麼**：4:2:0 的誤差 = 量化誤差 + 子取樣誤差。兩者相加（Q=10、50、90 各是 {tot[10]:.0f}、{tot[50]:.0f}、{tot[90]:.0f}）與實測的 4:2:0 MSE（{D[10]["mse"]:.0f}、{D[50]["mse"]:.0f}、{D[90]["mse"]:.0f}）只差 {np.ceil(dev * 10) / 10:.1f}% 以內，{uncorr}。子取樣那一塊（MSE {mse_sub:.0f}）**不隨 Q 改變**；Q 越高量化誤差越小，{shift_txt}：它占 4:2:0 總 MSE 的比例在 Q=10 是 {sh[10]:.0f}%，到 Q=90 升為 {sh[90]:.0f}%。所以 4:2:0 的 PSNR 有一個天花板，大約就是「只做子取樣」的 {R["sub_only_psnr"]:.1f} dB（誤差相加是近似，所以只能說大約），Q 調得再高也很難超過它；4:4:4 沒有這個地板，Q=90 的 PSNR 是 {R["dct444"][90]["psnr"]:.1f} dB（但它的位元率也高得多，見下一段）。')
    if g10 is not None and g50 is not None:
        gmax = max(R['dct444'][10]['psnr'] - g10, R['dct444'][50]['psnr'] - g50)
        near_txt = '也就是說在低到中等位元率，4:4:4 多花的位元，效果和把 4:2:0 的 Q 調高差不多，兩者相去不遠' if gmax < 0.5 else '也就是說 4:4:4 多花的位元確實換到了較好的畫質'
        HK3_P(doc, f'**公平的比較是「同樣的位元率」**。表 8-3 最後一欄把 4:4:4 的點放到 4:2:0 曲線上比：在 Q=10 的位元率（{R["dct444"][10]["bpp"]:.2f} bpp）只高 {R["dct444"][10]["psnr"] - g10:.2f} dB，在 Q=50 的位元率（{R["dct444"][50]["bpp"]:.2f} bpp）高 {R["dct444"][50]["psnr"] - g50:.2f} dB。{near_txt}；Q=90 的 4:4:4（{R["dct444"][90]["bpp"]:.2f} bpp）已超出 4:2:0 掃描的範圍（最大 {D[q1]["bpp"]:.2f} bpp），所以不外插，也不能說它在同位元率下贏了多少。能確定的只有：4:2:0 的 MSE 有一個由子取樣決定的下限，4:4:4 沒有，位元率再往上，這個下限才會成為 4:2:0 的主要限制。')
    HK3_P(doc, '**但要誠實地補一句**：PSNR 把色度誤差與亮度誤差一視同仁，人眼卻對色度的解析度遠不如對亮度敏感，所以一般自然照片上 4:2:0 看起來常常幾乎和 4:4:4 一樣。這張圖有飽和的紅鼻、藍臉頰與大量色塊交界，色度細節特別多，4:2:0 的代價因此比較明顯（見下一節 Q=10 的顏色滲出）。本作業沒有做主觀觀看實驗，不宣稱哪一種「看起來比較好」。')

    HK3_H(doc, '8.7 放大看：眼睛附近 64x64 的區塊效應', 2)
    HK3_P(doc, 'JPEG 的區塊效應之所以出現，是因為每個 8x8 區塊被 **獨立** 量化：相鄰區塊各自丟掉不同的高頻，在邊界上就接不起來。色度更明顯：4:2:0 時，一個 8x8 的色度區塊涵蓋 16x16 個像素，所以顏色的「方塊」更大。整張圖縮小後很難看出這些，所以把眼睛附近 64x64（含虹膜、眼眶與周圍的毛髮）放大來看，上排是重建圖，下排是誤差圖。')
    HK3_sec08_fig_zoom(doc, R, 32, 144, 64)
    lp = {}
    for Q in (10, 50, 90):
        lp[Q] = HK3_sec08_crop_psnr(img, D[Q]['recon'], 32, 144, 64)
    state.update(Q=Q, lp=lp, sh=sh)


def HK3_sec08_step3(doc, R, state):
    D, Q, dps, gaps = state['D'], state['Q'], state['dps'], state['gaps']
    img, lp, ncol, rel = state['img'], state['lp'], state['ncol'], state['rel']
    sh, stats = state['sh'], state['stats']
    dd = {Q: lp[Q] - D[Q]['psnr'] for Q in lp}
    word = '低' if max(dd.values()) < 0 else '不同'
    HK3_BUL(doc, f'**Q=10（局部 PSNR {lp[10]:.1f} dB）**：8x8 的區塊邊界清楚可見，不少區塊只剩接近單一的顏色（只留下 DC 與一兩個低頻係數），虹膜上暗瞳孔與高光糊成一片；顏色也在較大的範圍內滲出（虹膜周圍出現偏紫與偏綠的色塊），這是 Cb、Cr 先被子取樣、再被粗量化的結果。誤差圖上，亮度一塊一塊地不同，而且與 8x8 區塊邊界（淡藍格線）對得很整齊。')
    HK3_BUL(doc, f'**Q=50（{lp[50]:.1f} dB）**：區塊邊界只有在平坦的毛髮區略能看出，眼睛的形狀與顏色都在，但虹膜外圈的細亮環與毛髮的銳利筆觸變得模糊；誤差集中在眼眶輪廓與下方的毛髮。')
    HK3_BUL(doc, f'**Q=90（{lp[90]:.1f} dB）**：肉眼幾乎看不出差別；誤差圖暗到只剩零星亮點，一塊一塊的圖樣大多消失。')
    HK3_P(doc, f'這個局部的 PSNR（{lp[10]:.1f}、{lp[50]:.1f}、{lp[90]:.1f} dB）與整張圖（{D[10]["psnr"]:.1f}、{D[50]["psnr"]:.1f}、{D[90]["psnr"]:.1f} dB）都在同一個範圍，眼睛附近{word}一點（差 {dd[10]:+.1f}、{dd[50]:+.1f}、{dd[90]:+.1f} dB），可能是因為這裡同時有高對比的邊緣（眼眶）和飽和的顏色（橘色虹膜）。**區塊效應是低 Q 的特徵**：Q 從 10 提高到 50，區塊邊界明顯變淡；提高到 90 就幾乎看不出來。')

    HK3_H(doc, '8.8 為什麼這張圖的 PSNR 只有 20 幾 dB', 2)
    HK3_P(doc, 'HK3C.png 的 PSNR 只有 20 幾 dB，會不會是程式有問題？不是：前面已經看到我們與 PIL 的 libjpeg 在同一個 Q 下幾乎一模一樣，所以是 **影像本身難壓**。下面用數字逐一檢驗三個原因。先看圖 8-6：把整張圖拆成四個區域，各自算局部 PSNR。')
    HK3_sec08_fig_regions(doc, R, 64)
    regs = HK3_sec08_regions(R)
    lp50 = {name: HK3_sec08_crop_psnr(img, D[50]['recon'], y, x, 64) for _, name, y, x in regs}
    dfx = np.abs(img.astype(np.float64)[:, 1:] - img.astype(np.float64)[:, :-1]).mean(axis=2)
    diff_frac = float((dfx > 0).mean())
    jump = float(dfx[dfx > 0].mean())
    ac0 = HK3_sec08_ac_share(R['Dy'])
    blur = HK3_sec08_blur(img)
    rb = HK3_dct_codec(blur, 50, '4:2:0')
    yb = HK3_rgb2ycc(blur.astype(np.float64))[:, :, 0]
    ac1 = HK3_sec08_ac_share(HK3_dct_blocks(HK3_to_blocks(HK3_pad(yb, 8, 8) - 128.0)))
    zh = {'eye': '眼睛', 'cheek': '臉頰', 'nose': '鼻子', 'fur': '毛髮'}
    kmin = min(lp50, key=lp50.get)
    kmax = max(lp50, key=lp50.get)
    HK3_BUL(doc, f'**原因一：高頻到處都有，不是某個角落拖低平均。**四個區域在 Q=50 的局部 PSNR 落在 {lp50[kmin]:.1f} ~ {lp50[kmax]:.1f} dB（整張圖 {D[50]["psnr"]:.1f} dB）：最高的是{zh[kmax]}（{lp50[kmax]:.1f} dB），最低的是{zh[kmin]}（{lp50[kmin]:.1f} dB）；連最好的區域也沒有超過 30 dB。' if lp50[kmax] < 30.0 else f'**原因一：各區域的差異。**四個區域在 Q=50 的局部 PSNR 落在 {lp50[kmin]:.1f} ~ {lp50[kmax]:.1f} dB（整張圖 {D[50]["psnr"]:.1f} dB）：最高的是{zh[kmax]}，最低的是{zh[kmin]}。')
    HK3_BUL(doc, f'**原因二：色塊化 = 到處都是銳利的階梯邊。**這張圖只有 {ncol} 種顏色，水平相鄰像素的顏色不同的占 {diff_frac:.0%}，而一旦不同，三個通道平均就跳 {jump:.0f} 個灰階，交界處近乎理想的階梯邊。階梯邊的 DCT 係數隨頻率只是緩慢地衰減（大致與 1/頻率 成正比），能量分散在很多個高頻係數裡，量化把它們砍掉就變成誤差。實測：亮度的 AC 能量中，zigzag 最前面的 9 個 AC 係數只占 {ac0:.0%}，其餘 54 個占 {1.0 - ac0:.0%}；能量集中的程度比模糊過的版本低（{ac0:.0%} 對 {ac1:.0%}，見下面的對照實驗）。')
    HK3_BUL(doc, f'**原因三：4:2:0 的天花板。**這張圖的顏色邊界太多，光是色度子取樣（不做 DCT）PSNR 就只有 {R["sub_only_psnr"]:.1f} dB，等於替 4:2:0 設下一個上限（8.6 節）。Q=50 還沒碰到這個上限，但子取樣已經占了總 MSE 的 {sh[50]:.0f}%。')
    good = rb['psnr'] > D[50]['psnr'] and rb['bytes'] < D[50]['bytes']
    res_txt = '**同樣的程式、同樣的 Q，只因為高頻少一些，PSNR 更高、檔案也更小。**' if good else '這個對照實驗沒有得到預期的結果，高頻多寡不是唯一的因素。'
    HK3_P(doc, f'**對照實驗**：為了確認「高頻太多」這個說法，我們把同一張圖先做 3x3 平均模糊（只去掉一部分高頻），再用同樣的 Q=50 壓縮：PSNR 從 {D[50]["psnr"]:.1f} dB 升到 {rb["psnr"]:.1f} dB，位元組數從 {D[50]["bytes"]:,} 降到 {rb["bytes"]:,}（少了 {(1.0 - rb["bytes"] / float(D[50]["bytes"])) * 100:.0f}%），亮度 AC 能量中最前面 9 個 AC 係數的占比也從 {ac0:.0%} 變成 {ac1:.0%}。{res_txt}（注意：模糊版本的 PSNR 是對「模糊後的圖」算的，因為壓縮器看到的輸入就是它。這個實驗只用來說明「高頻少的影像比較好壓、PSNR 也比較高」，不是說模糊後的圖畫質比較好。）')

    HK3_H(doc, '8.9 討論與誠實的限制', 2)
    relmax = max(abs(v) for v in rel)
    HK3_BUL(doc, f'**我們有「真的壓縮」嗎？**有，而且經過檢驗：解碼用的是 RLE 符號還原出的係數（不是偷用未量化的係數）；bytes 是由 Huffman 碼長算出的估計，與 PIL 真正的檔案相比，7 個 Q 中最大的相對差是 {relmax:.2f}%。限制：我們沒有真的寫出位元流，所以沒有驗證過自己的位元流能不能被其他程式讀取。')
    HK3_BUL(doc, '**只用了一張圖。**所有結論（PSNR 的範圍、4:2:0 的代價、SVD 的差距）都是針對 HK3C.png。換成平滑的自然照片，PSNR 會高很多、4:2:0 的代價也會小很多，這是合理的推論，但本作業沒有測第二張圖，不能當成實測結果。')
    HK3_BUL(doc, '**PSNR 不等於觀感。**它對每個像素一視同仁；8.7 節中，Q=50 放大看時毛髮細節已被抹平，縮圖時卻看不太出來。本作業沒有計算 SSIM 等指標，也沒有主觀測試，畫質的判斷靠並排圖、誤差圖與放大圖，PSNR 只是輔助。')
    HK3_BUL(doc, f'**Q 與位元率不是線性關係。**Q 從 50 到 90，bytes 乘上 {D[90]["bytes"] / float(D[50]["bytes"]):.1f} 倍；從 70 到 90 就乘上 {D[90]["bytes"] / float(D[70]["bytes"]):.2f} 倍。選 Q 要看 bpp 與 PSNR 兩條曲線，不能只憑 Q 的數字。')
    HK3_BUL(doc, '**SVD 的比較有前提。**只在我們定義的儲存方式（float16 的 U、V，無量化、無熵編碼）與這張圖上成立，見 8.5 節與第 9 章。')
    HK3_BUL(doc, f'**上取樣的選擇。**我們選了最簡單的 nearest；改成三角濾波更貼近 libjpeg，但 PSNR 差異最大只有 {max(abs(t[3]) for t in stats):.2f} dB（8.4 節），所以維持簡單的做法。')

    HK3_H(doc, '8.10 本章小結', 2)
    HK3_BUL(doc, f'**流程正確**：同一個 Q 下，我們的 DCT-JPEG 與 PIL（libjpeg）的位元組數相差不超過 {relmax:.1f}%、PSNR 相差不超過 {max(abs(v) for v in dps):.2f} dB；剩餘的 PSNR 差距主要與色度上取樣方式有關（8.4 節）。')
    HK3_BUL(doc, f'**量化是畫質與大小的旋鈕**：Q=10 壓到 {D[10]["ratio"]:.0f}:1（{D[10]["psnr"]:.1f} dB），Q=50 是 {D[50]["ratio"]:.1f}:1（{D[50]["psnr"]:.1f} dB），Q=90 是 {D[90]["ratio"]:.1f}:1（{D[90]["psnr"]:.1f} dB）；誤差集中在邊緣與毛髮，低 Q 會出現 8x8 與 16x16 的區塊。')
    HK3_BUL(doc, f'**影像特性主導 PSNR**：色塊化、高頻多的影像 PSNR 偏低，而且 4:2:0 在這張圖上有大約 {R["sub_only_psnr"]:.0f} dB 的天花板；4:4:4 沒有這個天花板（Q=90 達 {R["dct444"][90]["psnr"]:.1f} dB，但位元率超出 4:2:0 的掃描範圍，不能直接比）。')
    HK3_BUL(doc, f'**DCT 勝過同位元率的 SVD**：差 {min(gaps):.1f} ~ {max(gaps):.1f} dB，下一章解釋為什麼 JPEG 選擇 DCT。')


def HK3_docsec_08(doc, R):
    state = {}
    HK3_sec08_step1(doc, R, state)
    HK3_sec08_step2(doc, R, state)
    HK3_sec08_step3(doc, R, state)
