"""科學計算 作業 3：影像壓縮（JPEG 式 DCT 壓縮與 SVD 低秩近似）。

「互動頁面」類型的作業檔：只寫 Python，畫面由外殼（作業類型/互動頁面/shell.py）負責。
壓縮核心、畫圖、Word 報告（Doc3）的程式照原本交出去的 HK3.txt；原本 tkinter 的畫面換成下面的 CONTROLS、ACTIONS。"""
import importlib.util
import sys
from pathlib import Path

HK3_PARTS = ('hk3_core', 'hk3_docbase', 'hk3_doc_a', 'hk3_doc_b', 'hk3_doc_c', 'hk3_doc_d')


def HK3_load_parts():
    # 外殼用 spec_from_file_location 只載入這一個檔，作業資料夾不在 sys.path 上；
    # 同資料夾的 hk3_*.py 在這裡依序自己載入（底層的先載；每次載入 HK3.py 都重新載一份，狀態不會和上一次共用）
    folder = Path(__file__).resolve().parent
    for name in HK3_PARTS:
        spec = importlib.util.spec_from_file_location(name, folder / (name + '.py'))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)


HK3_load_parts()

import time

from hk3_core import (
    HK3_IMGNAME,
    HK3_STATE,
    HK3_dct_codec,
    HK3_draw_case1,
    HK3_draw_case2,
    HK3_draw_case3,
    HK3_draw_sweep,
    HK3_fmt_int,
    HK3_load_image,
    HK3_pil_jpeg,
    HK3_report,
    HK3_status,
    HK3_svd_codec,
    HK3_svd_k_for_bpp,
    HK3_svd_prepare,
)
from hk3_doc_d import HK3_build_doc

HK3_NOTE = """<title>
作業三：影像壓縮 —— JPEG 式 DCT 壓縮與 SVD 低秩近似
</title>

<content>
題目：利用給定的影像 HK3C.png（512 x 512 RGB，原始 786,432 bytes）實作影像壓縮。
評量：影像壓縮 30%、GUI 改進 30%、說明整個流程 40%。
完整說明請按 Doc3 Word：每次按都會重新計算，產生 HK3.docx（11 個章節、圖、表）並打開。本文字說明是精簡版，下面的數字是實測值。

【零、助教評分操作（全部用滑鼠）】
1. 主視窗按 HK3。預設 case-3，方法 DCT-JPEG，色度 4:2:0，Q=50。
2. 按「RUN 執行」：
   - 上排：原圖（黃框是選到的 8x8 區塊）、壓縮後重建圖、誤差圖。
   - 下排：該區塊的 DCT 係數（量化前、量化後）與數字資訊（Q、bytes、壓縮比、bpp、PSNR、PIL 對照）。
3. 拖動 Q 滑桿：約 0.15 秒後自動重算重畫。「區塊」滑桿或直接用滑鼠點原圖可換區塊。
4. 方法改 SVD、再拖動 k 滑桿：看低秩近似；色度改 4:4:4 看差異。
5. 按「品質掃描 Sweep」：Q=5、10、20、30、50、70、90 各跑一次，畫 PSNR 對 bpp 的率失真曲線（自己的 DCT、PIL JPEG、SVD 三條線）和表格。
6. 按「Doc3 Word」：產生並打開 Word 說明（評分用的完整說明）。
7. case-1（灰階 DCT 示範）、case-2（影像基礎：RGB、灰階、裁切、Y/Cb/Cr）各按一次 RUN。
8. mkNOTE 是本頁，SAVE 存說明，Edit-HK3 開編輯器，Space 列出 HK3Space 裡的檔案。

【一、整個流程（每一步都只用 numpy 自己寫，沒有用 scipy）】
1. 讀入 RGB 影像（uint8）。
2. 色彩轉換：RGB 乘上 3x3 矩陣得到 YCbCr（BT.601：Y = 0.299 R + 0.587 G + 0.114 B）；反變換用反矩陣。
3. 色度子取樣（4:2:0）：Cb、Cr 每 2x2 取平均，樣本數只剩 50%。
4. 每個通道減 128，切成 8x8 區塊（不是 8 的倍數就補邊），做 DCT：D = C B C^T。C 是正交 DCT 矩陣，實測 max|C C^T − I| = 6.7e-16。
5. 量化：q = round(D / T)。T 是標準 JPEG 亮度/色度量化表依品質 Q 縮放（與 libjpeg 對 Q=1~100 完全一致）。這是主要的失真來源。
6. Zigzag 排序、DC 差值、(零的個數, 非零值) 游程編碼 RLE，區塊尾用 EOB。
7. 熵編碼：用 Huffman 碼長算出真正的位元數 → 壓縮後 bytes（含檔頭估計），另外也算 RLE 符號直接 zlib 壓縮的 bytes 對照。
8. 解壓縮：由 RLE 符號還原係數 → 反量化 → IDCT（C^T D C）→ 加回 128 → 色度上取樣 → YCbCr 轉 RGB → clip 到 0~255。
9. 品質指標：MSE、PSNR = 10 log10(255^2 / MSE)；壓縮比 = 原始 bytes / 壓縮後 bytes；bpp = 8 x bytes / 像素數。
10. 對照：PIL（libjpeg）以相同 Q 做真正的 JPEG（存在記憶體）；另外做 SVD 低秩近似，每通道保留前 k 個奇異值，存 k(m+n+1) 個數。

【二、實測結果（HK3C.png，4:2:0）】
    Q     bytes   壓縮比    bpp    PSNR | PIL bytes  PIL PSNR | 與 PIL 大小比
    5     6,011  130.83   0.183   19.76 |    6,074    19.83   |   0.990
   10    12,613   62.35   0.385   21.25 |   12,721    21.30   |   0.992
   20    23,461   33.52   0.716   22.43 |   23,594    22.47   |   0.994
   30    32,771   24.00   1.000   23.09 |   32,997    23.12   |   0.993
   50    48,304   16.28   1.474   23.94 |   48,623    23.96   |   0.993
   70    69,655   11.29   2.126   24.98 |   70,140    25.00   |   0.993
   90   133,885    5.87   4.086   27.67 |  134,911    27.62   |   0.992
同一個 Q 下，自己的實作與 PIL 的檔案大小只差不到 1%、PSNR 差不到 0.1 dB（Q=100 例外，libjpeg 用整數 DCT），表示每個步驟都是對的。
HK3C.png 只有 110 種顏色、毛髮的高頻細節很多，所以 PSNR 只有 20~30 dB 是正常的。
Q=50：4:2:0 是 48,304 bytes（PSNR 23.94 dB）、4:4:4 是 63,097 bytes（PSNR 25.00 dB）。

SVD（RGB 各通道獨立，U、V 用 float16、奇異值用 float32 儲存）：
     k   儲存的數值個數   壓縮比(位元組)    bpp    PSNR
     5         15,375        25.55     0.939    18.60
    20         61,500         6.39     3.757    20.53
    80        246,000         1.60    15.029    24.30
在相同位元率下 SVD 比 DCT 低 4.0~7.0 dB：SVD 的基底要隨影像儲存、是全域的，不像 DCT 的基底固定、而且集中能量後能被量化與熵編碼。

【三、正確性驗證】
- C C^T = I；DCT 與雙重和公式一致；RLE 編碼再解碼可還原每個係數（實測完全相同）。
- 量化表與 libjpeg 對 Q=1~100 逐一相同；與 PIL 的 bytes、PSNR 比較見上表。
- k = 全部奇異值時 SVD 重建誤差 = 1.4e-11（約 0）。
- Q=100 時 PSNR 很高；Q 越小 bytes 越少、PSNR 越低（見表）。

【四、GUI 改進與模板修正】
- 介面拆成上方控制區（4 排）與下方繪圖區；RUN、品質掃描、mkNOTE 只清繪圖區；連按 RUN 先停掉舊的計算。
- 新增：品質掃描按鈕；方法（DCT-JPEG / SVD）與色度（4:2:0 / 4:4:4）下拉選單；Q、k、區塊列、區塊行滑桿（即時更新）；點圖選區塊；狀態列；圖放滿繪圖區並附工具列。
- 修正模板問題：
  1. HK3HOMEDIR 只有單獨執行才有 → 補預設值，主程式與單獨執行都能用。
  2. 找不到 HK3C.png 會當掉 → 依序找 HK3Space、HK3HOMEDIR、上層資料夾，最後跳出檔案選擇視窗。
  3. docx、PIL 沒有自動安裝 → 加上 try/except 自動 pip install；scipy 不再需要（DCT 自己用 numpy 寫）。
  4. cmdDoc3 的 exec 命名空間 → 改成獨立命名空間並加錯誤處理；Doc3 存檔前建立資料夾、開檔路徑用 subprocess（不怕中文與空白）。
  5. SAVE 沒有跳脫反斜線與雙引號 → 沿用作業二的修正版，連存兩次檔案內容相同。
  6. case-1 會寫 test_input.png → 改用記憶體陣列。
  7. 標題 Homework2 → Homework3；case-2 讀不存在的 input01.jpg → 讀 HK3C.png，裁切 128x128（原本 129 與註解不符）。
  8. Doc2 找不到 PDF 沒反應 → 跳提示；Doc1、Doc4 不再寫死 Google Chrome。
  9. cmdHK3_SpaceB 資料夾不存在會崩潰、del 變數名打錯 → 修正並跳提示。
  10. 「壓縮率」原本只算量化後 0 的比例 → 改成真實的 bytes、壓縮比、bpp。

【五、程式架構】
- 壓縮核心：HK3_rgb2ycc、HK3_dct_matrix、HK3_dct_blocks、HK3_qtable、HK3_quantize、HK3_zigzag_order、HK3_rle、HK3_rle_decode、HK3_symbol_freq、HK3_huffman_lengths、HK3_dct_codec、HK3_pil_jpeg、HK3_svd_prepare、HK3_svd_codec、HK3_psnr。
- 畫面：HK3_Case3（互動）、HK3_Sweep（after() 分批）、HK3_RUN_CASE1、HK3_RUN_CASE2、HK3_embed、HK3_status。
- 說明：cmdHK3_NOTE、cmdDoc3（產生 Word）、cmdHK3_SAVEB、cmdHK3_SpaceB、cmdEditHK3、HK3()。
</content>
"""


####################################################################
### 畫面（外殼照這裡畫）
####################################################################
NAME = "HK3 影像壓縮"
DOC = {"doc1": "https://understandinglinearalgebra.org/sec-jpeg.html",
       "doc4": "https://www.youtube.com/watch?v=Aq7YgjbVrPg"}
REFS = [   # 「參考資料」分頁；上排同 id 的按鈕滑鼠停著也會顯示
    dict(id="doc1", kind="網頁", title="Understanding Linear Algebra §3.3 Image compression（David Austin）", url=DOC["doc1"],
         note="用線性代數講影像壓縮：RGB 與 YCbCr、基底轉換、離散餘弦轉換（DCT），以及 JPEG 的 8×8 區塊與量化。"),
    dict(id="doc2", kind="PDF", title="講義 An_Introduction_to_Image_Compression-204.pdf", file="An_Introduction_to_Image_Compression-204.pdf",
         note="老師的影像壓縮講義。iPLoT 版沒有附這個檔；把它放進 HK3Space 之後，這顆按鈕就能打開。"),
    dict(id="doc3", kind="報告", title="Word 說明 HK3.docx", file="HK3.docx",
         note="作業的完整說明（含每一步的圖與表）。按了會重新計算並產生 Word 檔，再用 Word 打開。"),
    dict(id="doc4", kind="影片", title="The Discrete Cosine Transform（YouTube）", url=DOC["doc4"],
         note="講離散餘弦轉換（DCT）的影片，對應 case-3 的 DCT-JPEG 方法。"),
]
# 原本第二排的 case、方法、色度選單（放上排）與第三排的四支滑桿（放左欄）；區塊滑桿的範圍是 HK3C.png（512x512）的 64x64 個區塊
CONTROLS = [
    dict(id="case", kind="select", label="case", value="case-3", auto=False,
         options=[("case-1", "case-1 灰階 DCT 示範"), ("case-2", "case-2 影像基礎"), ("case-3", "case-3 本次作業")]),
    dict(id="method", kind="select", label="方法", value="DCT-JPEG",
         options=[("DCT-JPEG", "DCT-JPEG"), ("SVD", "SVD")]),
    dict(id="chroma", kind="select", label="色度", value="4:2:0",
         options=[("4:2:0", "4:2:0"), ("4:4:4", "4:4:4")]),
    dict(id="Q", kind="slider", label="Q 品質 (1~100)", value="50", min=1, max=100, step=1),
    dict(id="k", kind="slider", label="k 奇異值個數 (1~256)", value="20", min=1, max=256, step=1),
    dict(id="by", kind="slider", label="區塊 列 Block row", value="7", min=0, max=63, step=1),
    dict(id="bx", kind="slider", label="區塊 行 Block col", value="21", min=0, max=63, step=1),
]
# 上排沿用原本的名稱和順序（Edit-HK3、SAVE 是改作業檔本身用的，這裡是給人看的成品，沒有放）
ACTIONS = [
    dict(id="doc1", label="Doc1 教材", tip="Doc1 教材：JPEG 的教學文章"),
    dict(id="doc2", label="Doc2 PDF", tip="Doc2 PDF：講義"),
    dict(id="doc3", label="產生 Word 報告", tip="重新計算並產生完整的 Word 說明"),
    dict(id="doc4", label="Doc4 影片", tip="Doc4 影片"),
    dict(id="mknote", label="作業說明", tip="精簡文字版說明"),
    dict(id="space", label="開啟存檔資料夾", tip="列出 HK3Space 裡的檔案"),
    dict(id="run", label="▶ 執行", main=True, tip="執行目前選的 case"),
    dict(id="sweep", label="畫率失真曲線", tip="Q=5~90 各跑一次，畫率失真曲線"),
]
TOP = ["mknote", "space", "doc3", "run", "sweep", "case", "method", "chroma"]   # 教材、講義、影片只放在「參考資料」分頁
ON_CHANGE = "view"   # 拖滑桿、改方法或色度就重算重畫（跟原本一樣）
ON_CLICK = "click"   # 在圖上點一下：case-3 點原圖／重建圖／誤差圖選 8x8 區塊（跟原本一樣）
HINT = ('預設 case-3：按「▶ 執行」壓縮 HK3C.png；拖動滑桿即時更新；「畫率失真曲線」比較不同品質；「產生 Word 報告」產生完整說明\n\n'
        '影像壓縮：JPEG 式 DCT 壓縮與 SVD 低秩近似（影像 HK3C.png）\n\n'
        '1. case 選 case-3，方法選 DCT-JPEG 或 SVD，色度選 4:2:0 或 4:4:4\n'
        '2. 按「▶ 執行」；拖動 Q / k 滑桿即時看壓縮結果；\n'
        '   「區塊」滑桿或直接用滑鼠點原圖，選一個 8x8 區塊看 DCT 係數量化前後\n'
        '3. 「畫率失真曲線」：Q=5~90 各跑一次，畫 PSNR vs bpp 率失真曲線\n'
        '4. 「產生 Word 報告」：重新計算並產生完整的 Word 說明（評分用）；\n'
        '   「作業說明」是精簡文字版\n\n'
        'case-1：灰階 DCT 示範；case-2：影像基礎（RGB、灰階、Y/Cb/Cr 通道）\n'
        '教材、講義與影片在「參考資料」分頁')
NOTE = """【操作】
1. 上排選 case，按「▶ 執行」。預設 case-3，方法 DCT-JPEG，色度 4:2:0，Q=50。
2. case-3：上排是原圖（黃框是選到的 8x8 區塊）、壓縮後重建圖、誤差圖；
   下排是該區塊的 DCT 係數（量化前、量化後）與數字。圖下面的字是同一批數字，比較好讀。
3. 左邊拖 Q、k、區塊列、區塊行，或改上排的方法（DCT-JPEG / SVD）、色度（4:2:0 / 4:4:4），放開就重算重畫。
   也可以直接用滑鼠在原圖（或重建圖、誤差圖）上點一下選區塊；連點兩下是把圖放大。
   點選的區塊會馬上重畫，但左邊「區塊」兩支滑桿不會跟著動（頁面的滑桿不能由程式改）；之後一拖區塊滑桿就改回用滑桿的值。
4. 畫率失真曲線：Q=5、10、20、30、50、70、90 各跑一次，畫 PSNR 對 bpp 的率失真曲線和表格。
5. 產生 Word 報告：重新計算並產生 HK3Space/HK3.docx（11 章），用 Word 打開，約需 20 秒，圖上面那一行會說做到哪。
6. case-1（灰階 DCT 示範，可拖 Q）、case-2（影像基礎，可拖區塊滑桿移動裁切框）各按一次「▶ 執行」。
7. 作業說明是精簡文字說明；開啟存檔資料夾：列出 HK3Space 裡的檔，按檔名打開；教材、講義與影片在「參考資料」分頁。

【做法】
RGB 轉 YCbCr、色度子取樣、8x8 DCT、量化、zigzag + RLE、用 Huffman 碼長算位元組數；
解碼後算 PSNR，並和 PIL（libjpeg）同一個 Q 的 JPEG、以及 SVD 低秩近似比較。壓縮核心只用 numpy。
"""

HK3_CACHE = {'dct': {}, 'pil': {}, 'svds': None, 'svd': {}}   # 原本 HK3_Case3 自己留的結果，拖回同一個設定不必重算


def HK3_need_image(out):
    img, path = HK3_load_image()
    if img is None:
        out.text('找不到影像 HK3Space/HK3C.png（請把 HK3C.png 放回這份作業的 HK3Space 資料夾）。')
    return img, path


def HK3_cached(name, limit, key, make):
    # HK3_CACHE[name] 最多留 limit 筆，滿了先丟最舊的
    cache = HK3_CACHE[name]
    if key not in cache:
        if len(cache) >= limit:
            cache.pop(next(iter(cache)))
        cache[key] = make()
    return cache[key]


def HK3_dct_result(img, Q, chroma):
    return HK3_cached('dct', 8, (Q, chroma), lambda: HK3_dct_codec(img, Q, chroma))


def HK3_pil_result(img, Q, chroma):
    return HK3_cached('pil', 8, (Q, chroma), lambda: HK3_pil_jpeg(img, Q, chroma))


def HK3_svd_result(img, k, out):
    if HK3_CACHE['svds'] is None:
        out.progress('SVD：第一次需要對 R、G、B 三個通道做奇異值分解 ...')
        HK3_CACHE['svds'] = HK3_svd_prepare(img)
    cache = HK3_CACHE['svd']
    if k not in cache:
        if len(cache) >= 12:
            cache.pop(next(iter(cache)))
        r = HK3_svd_codec(img, HK3_CACHE['svds'], k)
        r['svds'] = HK3_CACHE['svds']
        cache[k] = r
    return cache[k]


def HK3_block(v):
    # 區塊列、行：點圖選過、而且之後區塊滑桿沒動過，就用點選的；否則用滑桿的
    if HK3_STATE['pick'] is not None and HK3_STATE['pick']['slider'] == (v["by"], v["bx"]):
        return HK3_STATE['pick']['by'], HK3_STATE['pick']['bx']
    HK3_STATE['pick'] = None
    return int(v["by"]), int(v["bx"])


def HK3_block_lines(M, fmt):
    return [' '.join(fmt % x for x in row) for row in M]


def HK3_show_case3(v, out):
    img, path = HK3_need_image(out)
    if img is None:
        return
    t0 = time.time()
    H, W = img.shape[:2]
    nby = (H + 7) // 8
    nbx = (W + 7) // 8
    method = v["method"]
    chroma = v["chroma"]
    Q = int(v["Q"])
    k = int(v["k"])
    by, bx = HK3_block(v)
    by = min(by, nby - 1)
    bx = min(bx, nbx - 1)
    if method.startswith('DCT'):
        res = HK3_dct_result(img, Q, chroma)
        ref = HK3_pil_result(img, Q, chroma)
    else:
        res = HK3_svd_result(img, k, out)
        ref = None
    lines = HK3_draw_case3(out.figure(figsize=(8, 5.6), dpi=120, layout=None), img, method, res, ref, by, bx, path)
    name = 'HK3Space/' + HK3_IMGNAME
    if method.startswith('DCT'):
        out.text('DCT-JPEG %s Q=%d：%s bytes，壓縮比 %.2f:1，%.3f bpp，PSNR %.2f dB（PIL %s bytes、%.2f dB）｜%.2f 秒｜影像 %s'
                 % (chroma, Q, HK3_fmt_int(res['bytes']), res['ratio'], res['bpp'], res['psnr'],
                    HK3_fmt_int(ref['bytes']), ref['psnr'], time.time() - t0, name))
    else:
        out.text('SVD k=%d：存 %s 個數（%s bytes），壓縮比 %.2f:1，%.3f bpp，PSNR %.2f dB｜%.2f 秒｜影像 %s'
                 % (k, HK3_fmt_int(res['numbers']), HK3_fmt_int(res['bytes']), res['ratio'], res['bpp'],
                    res['psnr'], time.time() - t0, name))
    # 圖裡 (6) 的數字、(4)(5) 的區塊係數再用字列一次（頁面的圖比原本的視窗小）
    out.text(chr(10).join(lines))
    if method.startswith('DCT'):
        D = res['D0'][by, bx]
        q = res['Q0'][by, bx]
        out.text(chr(10).join(['(4) block (%d,%d) DCT coeffs, before quant.' % (by, bx)] + HK3_block_lines(D, '%6.0f')
                              + ['', '(5) after quantization  (%d / 64 non-zero)' % int((q != 0).sum())]
                              + HK3_block_lines(q, '%6d')))


def HK3_show_case1(v, out):
    Q = int(v["Q"])
    r = HK3_draw_case1(out.figure(figsize=(8, 5.6), dpi=120, layout=None), Q)
    out.text('case-1 灰階 DCT 示範 Q=%d：%s bytes，壓縮比 %.2f:1，PSNR %.2f dB（拖動 Q 滑桿即時更新）'
             % (Q, HK3_fmt_int(r['bytes']), r['ratio'], r['psnr']))


def HK3_show_case2(v, out):
    img, path = HK3_need_image(out)
    if img is None:
        return
    by, bx = HK3_block(v)
    HK3_draw_case2(out.figure(figsize=(8, 5.6), dpi=120, layout=None), img, by, bx)
    H, W = img.shape[:2]
    out.text('case-2 影像基礎：%dx%d RGB，%s bytes；黃框是 128x128 裁切位置，可用「區塊」滑桿移動｜影像 %s'
             % (W, H, HK3_fmt_int(img.size), 'HK3Space/' + HK3_IMGNAME))


def run(v, out):
    HK3_STATE['job'] = v["case"]
    out.side(True)
    view(v, out)


def view(v, out):
    # 滑桿或選單改變：畫面上有 case 在跑就重算重畫（Sweep、mkNOTE 的畫面不理會，跟原本一樣）
    if HK3_STATE['job'] == 'case-1':
        HK3_show_case1(v, out)
    elif HK3_STATE['job'] == 'case-2':
        HK3_show_case2(v, out)
    elif HK3_STATE['job'] == 'case-3':
        HK3_show_case3(v, out)
    else:
        out.keep()


def click(v, out):
    # 點原圖/重建圖/誤差圖：選 8x8 區塊（原本的 HK3_Case3.on_click；換算照原檔）
    c = out.click
    if HK3_STATE['job'] != 'case-3' or c is None or c['fig'] != 0 or c['ax'] is None or c['ax'] > 2:
        out.keep()
        return
    img, path = HK3_load_image()
    if img is None:
        out.keep()
        return
    H, W = img.shape[:2]
    nby = (H + 7) // 8
    nbx = (W + 7) // 8
    bx = int(c['x'] // 8)
    by = int(c['y'] // 8)
    if 0 <= by < nby and 0 <= bx < nbx:
        HK3_STATE['pick'] = dict(by=by, bx=bx, slider=(v["by"], v["bx"]))
        HK3_show_case3(v, out)
    else:
        out.keep()


def sweep(v, out):
    HK3_STATE['job'] = None
    out.side(True)
    img, path = HK3_need_image(out)
    if img is None:
        return
    chroma = v["chroma"]
    Qs = [5, 10, 20, 30, 50, 70, 90]
    rows = []
    t0 = time.time()
    out.progress('品質掃描：先對 R、G、B 做 SVD ...')
    if HK3_CACHE['svds'] is None:
        HK3_CACHE['svds'] = HK3_svd_prepare(img)
    svds = HK3_CACHE['svds']
    for step, Q in enumerate(Qs):
        out.progress('品質掃描：Q=%d（%d / %d） ...' % (Q, step + 1, len(Qs)))
        r = HK3_dct_codec(img, Q, chroma)
        p = HK3_pil_jpeg(img, Q, chroma)
        k = HK3_svd_k_for_bpp(r['bpp'], img.shape)
        s = HK3_svd_codec(img, svds, k)
        rows.append((Q, r, p, s))
    HK3_draw_sweep(out.figure(figsize=(8, 5.6), dpi=120, layout=None), rows, chroma)
    dp = max(abs(r['psnr'] - p['psnr']) for Q, r, p, s in rows)
    ds = [r['psnr'] - s['psnr'] for Q, r, p, s in rows]
    out.text('品質掃描完成（%.1f 秒）：自己的 DCT 與 PIL JPEG 的 PSNR 最多差 %.2f dB；同一位元率下 SVD 比 DCT 低 %.1f~%.1f dB｜影像 %s'
             % (time.time() - t0, dp, min(ds), max(ds), 'HK3Space/' + HK3_IMGNAME))
    # 圖下半的表格再用字列一次
    head = ' Q    bytes   ratio    bpp   PSNR | PIL bytes   bpp   PSNR | SVD k    bpp   PSNR'
    lines = [head, '-' * len(head)]
    for Q, r, p, s in rows:
        lines.append('%3d %8d %6.2f %6.3f %6.2f | %8d %6.3f %6.2f | %5d %6.3f %6.2f'
                     % (Q, r['bytes'], r['ratio'], r['bpp'], r['psnr'], p['bytes'], p['bpp'], p['psnr'], s['k'], s['bpp'], s['psnr']))
    out.text(chr(10).join(lines))


def doc1(v, out):
    HK3_browse('doc1', out)


def doc4(v, out):
    HK3_browse('doc4', out)


def HK3_browse(name, out):
    out.browse(DOC[name])
    out.status('已交給瀏覽器打開 ' + DOC[name])
    out.keep()


def doc2(v, out):
    # 講義 PDF 不存在時原本跳提示視窗，這裡在圖上面說一句
    filePDF = out.space / 'An_Introduction_to_Image_Compression-204.pdf'
    if filePDF.exists():
        out.open(filePDF)
        out.status('已交給電腦打開 ' + filePDF.name)
    else:
        out.status('找不到講義 HK3Space/An_Introduction_to_Image_Compression-204.pdf（本作業只繳交 HK3.txt，沒有附 PDF）。'
                   '完整說明請按 Doc3（Word 說明）或 mkNOTE。')
    out.keep()


def doc3(v, out):
    # 原本的主流程：載入影像 -> 重新計算所有數字 -> 組成 Word -> 存檔並開啟
    HK3_STATE['say'] = out.progress
    try:
        HK3_status('Doc3：正在重新計算壓縮結果並產生 Word 說明 HK3.docx ...')
        HK3_status('Doc3：載入影像 ...')
        HK3_img, HK3_imgpath = HK3_load_image()
        if HK3_img is None:
            out.status('Doc3 失敗：找不到影像 HK3Space/HK3C.png')
            out.keep()
            return
        HK3_R = HK3_report(HK3_img, progress=lambda m: HK3_status('Doc3：計算 ' + m))
        HK3_R['path'] = HK3_imgpath
        HK3_doc = HK3_build_doc(HK3_R)
        # 存檔位置：HK3Space/HK3.docx
        filenameDOCX = out.space / 'HK3.docx'
        HK3_doc.save(str(filenameDOCX))
    finally:
        HK3_STATE['say'] = None
    out.open(filenameDOCX)
    out.status('Doc3：已產生並開啟 HK3Space/HK3.docx')
    out.keep()


def space(v, out):
    HK3_STATE['job'] = None
    files = sorted(f.name for f in out.space.iterdir() if f.is_file() and not f.name.startswith('.'))
    out.side(False)
    if not files:
        out.text('HK3Space 資料夾是空的。')
        return
    out.text('HK3Space 裡的檔案，按檔名打開：')
    out.files(files)


def mknote(v, out):
    HK3_STATE['job'] = None
    out.side(False)
    out.text(HK3_NOTE.rstrip() + chr(10) + chr(10)
             + '（原本這段文字後面接著 Word 說明的程式，按 Doc3 時取出來執行；程式現在在作業檔 HK3.py 的後半。）')
