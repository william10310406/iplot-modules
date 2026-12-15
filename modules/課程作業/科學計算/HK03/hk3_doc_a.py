"""HK3 Word 說明（Doc3）第 1~3 章。"""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from hk3_docbase import HK3_BUL, HK3_EQ, HK3_FIG, HK3_H, HK3_P, HK3_TBL
from hk3_core import HK3_error_map, HK3_fmt_round, HK3_psnr, HK3_upsample, HK3_ycc2rgb

####################################################################
### 第 1 章：封面與助教評分操作
####################################################################
def HK3_sec01_layout_fig(R):
    # GUI 版面示意圖（文字全部用 ASCII，方塊的位置與主視窗相同）
    from matplotlib.patches import FancyBboxPatch, Circle
    fig = Figure(figsize=(7.4, 5.5))
    ax = fig.add_axes([0.005, 0.005, 0.99, 0.99])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 74)
    ax.axis('off')

    def box(x, y, w, h, fc, ec='#555555', lw=0.8, r=0.7):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=%.2f' % r, fc=fc, ec=ec, lw=lw))

    # 控制區與繪圖區的外框
    box(0.5, 41.0, 99, 32.5, '#EEF2F8', ec='#7A8AA6', lw=1.2, r=1.2)
    ax.text(2.0, 71.6, 'CONTROL AREA  (4 rows, never deleted by RUN / Sweep / mkNOTE)', fontsize=7.5, fontweight='bold', color='#33415C', va='center')
    box(0.5, 0.5, 99, 39.5, '#FAFAFA', ec='#7A8AA6', lw=1.2, r=1.2)
    ax.text(2.0, 38.3, 'PLOT AREA  (FigureCanvasTkAgg; only this part is cleared and redrawn)', fontsize=7.5, fontweight='bold', color='#33415C', va='center')
    ys = [65.6, 58.4, 51.2, 44.0]
    bh = 5.4
    for i, yc in enumerate(ys):
        ax.add_patch(Circle((3.4, yc), 1.5, fc='white', ec='#33415C', lw=1.0))
        ax.text(3.4, yc, str(i + 1), ha='center', va='center', fontsize=8, fontweight='bold', color='#33415C')
    # 第 1 排：文件與檔案
    row1 = [('Doc1', 'JPEG web', '#FFFFFF'), ('Doc2', 'PDF', '#FFFFFF'), ('Doc3', 'Word doc', '#FFE3A8'), ('Doc4', 'video', '#FFFFFF'),
            ('Edit-HK3', 'editor', '#FFFFFF'), ('mkNOTE', 'text note', '#FFFFFF'), ('SAVE', 'save note', '#FFFFFF'), ('Space', 'folder list', '#FFFFFF')]
    gap = 1.0
    bw = (97.5 - 6.5 - gap * 7) / 8.0
    x = 6.5
    for nm, sub, fc in row1:
        box(x, ys[0] - bh / 2, bw, bh, fc)
        ax.text(x + bw / 2, ys[0] + 0.9, nm, ha='center', va='center', fontsize=7.5, fontweight='bold')
        ax.text(x + bw / 2, ys[0] - 1.3, sub, ha='center', va='center', fontsize=6.3, color='#555555')
        x += bw + gap
    # 第 2 排：計算
    x = 6.5
    for nm, w, fc in [('RUN', 9, '#BFE3BF'), ('Sweep', 11, '#BFE3BF')]:
        box(x, ys[1] - bh / 2, w, bh, fc)
        ax.text(x + w / 2, ys[1], nm, ha='center', va='center', fontsize=8, fontweight='bold')
        x += w + 2.0
    for lab, w in [('case: case-3  v', 19), ('method: DCT-JPEG  v', 23), ('chroma: 4:2:0  v', 19)]:
        box(x, ys[1] - bh / 2, w, bh, '#FFFFFF')
        ax.text(x + w / 2, ys[1], lab, ha='center', va='center', fontsize=7.5)
        x += w + 2.0
    # 第 3 排：滑桿
    sl = [('Q  (1-100)', 50, 1, 100), ('k  (1-256)', 20, 1, 256),
          ('Block row (0-63)', R['block']['by'], 0, 63), ('Block col (0-63)', R['block']['bx'], 0, 63)]
    x = 6.5
    for lab, v, lo, hi in sl:
        ax.text(x, ys[2] + 1.5, lab, fontsize=7, va='center', ha='left')
        ax.text(x + 21.0, ys[2] + 1.5, 'default %d' % v, fontsize=6.5, va='center', ha='right', color='#B03030')
        ax.plot([x, x + 21.0], [ys[2] - 1.4, ys[2] - 1.4], color='#8890A0', lw=2.0, solid_capstyle='round')
        ax.add_patch(Circle((x + 21.0 * (v - lo) / float(hi - lo), ys[2] - 1.4), 1.0, fc='#33415C', ec='white', lw=0.6))
        x += 23.0
    # 第 4 排：狀態列
    box(6.5, ys[3] - bh / 2, 91.0, bh, '#FFFFFF')
    ax.text(8.0, ys[3], 'status:  Q / k  |  bytes  |  ratio  |  PSNR  |  time  |  image path  |  error message', fontsize=7.2, va='center', color='#333333')
    # 繪圖區 2x3
    titles = [('(1) Original', 'with 8x8 block frame'), ('(2) Reconstruction', 'title shows Q (or k)'),
              ('(3) Error |orig - recon|', 'amplified N times'),
              ('(4) DCT coefficients', 'before quantization  [SVD: singular values]'),
              ('(5) Quantized integers', 'zeros stand out  [SVD: cumulative energy]'),
              ('(6) Text info', 'bytes, ratio, bpp, PSNR, PIL  [SVD: k, numbers]')]
    pw, ph = 31.2, 14.6
    for i, (t1, t2) in enumerate(titles):
        r, c = divmod(i, 3)
        px = 2.0 + c * (pw + 1.0)
        py = 21.4 - r * (ph + 1.6)
        box(px, py, pw, ph, '#FFFFFF', ec='#999999')
        ax.text(px + pw / 2, py + ph * 0.62, t1, ha='center', va='center', fontsize=7.6, fontweight='bold')
        ax.text(px + pw / 2, py + ph * 0.34, t2, ha='center', va='center', fontsize=6.3, color='#555555')
    box(2.0, 1.3, 95.6, 3.4, '#E9E9E9', ec='#999999')
    ax.text(49.8, 3.0, 'NavigationToolbar2Tk:  home | back | forward | pan | zoom | save', ha='center', va='center', fontsize=7, color='#333333')
    return fig

def HK3_sec01_run_fig(R):
    # 預設設定（Q=50，4:2:0，區塊 7,21）按 RUN 後，繪圖區應該看到的畫面（以實測數字重畫）
    Q = 50
    d = R['dct'][Q]
    p = R['pil'][Q]
    blk = R['block']
    img = R['img']
    fig = Figure(figsize=(8.2, 5.5))
    axs = fig.subplots(2, 3)
    ax = axs[0, 0]
    ax.imshow(img)
    x0 = blk['bx'] * 8 - 0.5
    y0 = blk['by'] * 8 - 0.5
    ax.add_patch(Rectangle((x0, y0), 8, 8, ec='red', fc='none', lw=1.6))
    ax.annotate('block (%d,%d)' % (blk['by'], blk['bx']), xy=(x0 + 4, y0 + 8), xytext=(x0 - 30, y0 + 120), color='red', fontsize=7, bbox=dict(fc='white', ec='none', alpha=0.75, pad=1.0),
                arrowprops=dict(arrowstyle='->', color='red', lw=0.9))
    ax.set_title('(1) Original + block frame', fontsize=8)
    axs[0, 1].imshow(d['recon'])
    axs[0, 1].set_title('(2) Reconstruction  Q=%d' % Q, fontsize=8)
    em, gain = HK3_error_map(img, d['recon'])
    axs[0, 2].imshow(em, cmap='gray', vmin=0, vmax=255)
    axs[0, 2].set_title('(3) Error x%.0f' % gain, fontsize=8)
    for a in axs[0]:
        a.set_xticks([])
        a.set_yticks([])
    D = blk['D']
    q = blk['q']
    for a, M, ttl in [(axs[1, 0], D, '(4) DCT coeffs (before quant.)'), (axs[1, 1], q, '(5) Quantized integers')]:
        a.imshow(np.sign(M) * np.log1p(np.abs(M)), cmap='RdBu_r', vmin=-6, vmax=6)
        for i in range(8):
            for j in range(8):
                a.text(j, i, '%d' % int(round(M[i, j])), ha='center', va='center', fontsize=6.6,
                       color='black' if abs(M[i, j]) < 400 else 'white')
        a.set_xticks([])
        a.set_yticks([])
        a.set_title(ttl, fontsize=8)
    a = axs[1, 2]
    a.axis('off')
    lines = ['Q = %d   chroma 4:2:0' % Q,
             'size  = %s bytes' % HK3_fmt_round(d['bytes']),
             'ratio = %.2f : 1' % d['ratio'],
             'bpp   = %.3f' % d['bpp'],
             'PSNR  = %.2f dB' % d['psnr'],
             'MSE   = %.1f' % d['mse'],
             'non-zero coef = %.1f %%' % (100.0 * d['nnz'] / d['ncoef']),
             '--- PIL JPEG (same Q) ---',
             'size  = %s bytes' % HK3_fmt_round(p['bytes']),
             'ratio = %.2f : 1' % p['ratio'],
             'bpp   = %.3f' % p['bpp'],
             'PSNR  = %.2f dB' % p['psnr']]
    a.text(0.02, 0.98, (chr(10)).join(lines), transform=a.transAxes, va='top', ha='left', fontsize=7.6, family='monospace')
    a.set_title('(6) Text info', fontsize=8)
    fig.tight_layout()
    return fig

def HK3_sec01_step1(doc, R, state):
    import datetime
    H, W = R['H'], R['W']
    raw = R['raw']
    Q0 = 50
    d50 = R['dct'][Q0]
    p50 = R['pil'][Q0]
    kdef = 20 if 20 in R['svd'] else R['svd_ks'][len(R['svd_ks']) // 2]
    s20 = R['svd'][kdef]
    sm50 = R['svd_match'][Q0]
    blk = R['block']
    fm = HK3_fmt_round
    # ------------------------------------------------------------------ 封面
    doc.add_heading('影像壓縮專題：JPEG 式 DCT 壓縮與 SVD 低秩近似', 0)
    HK3_P(doc, '科學計算　作業三（HK3）說明文件', size=15, align='center')
    HK3_P(doc, '從 RGB 像素到 JPEG 位元流：色彩轉換、DCT、量化、熵編碼，以及與 SVD 低秩近似的比較',
          size=11, align='center', italic=True, color=(90, 90, 90))
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    HK3_TBL(doc, ['項目', '內容'], [
        ['作業題目', '影像壓縮：把一張彩色影像壓小，再還原，量測壓縮比與失真；並改進 GUI、寫出完整的流程說明'],
        ['壓縮對象', 'HK3C.png：%d x %d 像素、RGB 三通道、每通道 8 位元，原始大小 %s bytes' % (W, H, fm(raw))],
        ['兩種方法', '(1) JPEG 式 DCT 壓縮：RGB 轉 YCbCr、色度子取樣、8x8 DCT、量化、zigzag + RLE、Huffman；'
                     '(2) SVD 低秩近似（對 R、G、B 三個通道各做一次）'],
        ['對照與驗證', '與 PIL（libjpeg）在相同品質係數 Q 下的真實 JPEG 比較位元組數與 PSNR'],
        ['程式', '單一檔案 HK3.txt，壓縮核心只用 numpy（不需要 scipy），GUI 全部用滑鼠操作'],
        ['本文件的產生方式', '由 GUI 的 Doc3 按鈕即時重新計算後產生（%s）；本文所有壓縮結果都是這次執行的實測值，計算耗時 %.1f 秒'
                             % (stamp, R['time'])],
    ], widths=[1.4, 4.6], size=9)
    HK3_P(doc, '')
    HK3_P(doc, '**結果一覽**（完整表格與圖見第 8、9 章）', size=11)
    rows = []
    for Q in (10, 50, 90):
        d = R['dct'][Q]
        rows.append(['DCT-JPEG（自製）', 'Q=%d，4:2:0' % Q, fm(d['bytes']), '%.2f' % d['ratio'], '%.3f' % d['bpp'], '%.2f' % d['psnr']])
    rows.append(['PIL JPEG（libjpeg）', 'Q=%d，4:2:0' % Q0, fm(p50['bytes']), '%.2f' % p50['ratio'], '%.3f' % p50['bpp'], '%.2f' % p50['psnr']])
    rows.append(['SVD 低秩近似', 'k=%d' % s20['k'], fm(s20['bytes']), '%.2f' % s20['ratio'], '%.3f' % s20['bpp'], '%.2f' % s20['psnr']])
    rows.append(['SVD（同位元率）', 'k=%d（對齊 DCT Q=%d）' % (sm50['k'], Q0), fm(sm50['bytes']), '%.2f' % sm50['ratio'], '%.3f' % sm50['bpp'], '%.2f' % sm50['psnr']])
    HK3_TBL(doc, ['方法', '設定', 'bytes', '壓縮比 (x:1)', 'bpp', 'PSNR (dB)'], rows, widths=[1.45, 1.55, 0.85, 0.9, 0.6, 0.65], size=9,
            caption='表 1-1　結果一覽（原始 %s bytes = %d x %d x 3；bpp 是每像素平均用幾位元，原始為 24 bpp）' % (fm(raw), W, H))
    HK3_P(doc, '在幾乎相同的位元率下（DCT 為 %.3f bpp，SVD 為 %.3f bpp），DCT 的 PSNR 為 %.2f dB，SVD 只有 %.2f dB，**相差 %.1f dB**；'
               '自製 DCT 與 libjpeg 的位元組數只差 %.2f%%、PSNR 只差 %.3f dB，兩者非常接近。'
          % (d50['bpp'], sm50['bpp'], d50['psnr'], sm50['psnr'], d50['psnr'] - sm50['psnr'],
             100.0 * abs(d50['bytes'] - p50['bytes']) / p50['bytes'], abs(d50['psnr'] - p50['psnr'])))
    doc.add_page_break()
    state.update(Q0=Q0, blk=blk, d50=d50, fm=fm)
    state.update(kdef=kdef, p50=p50, s20=s20)


def HK3_sec01_step2(doc, R, state):
    Q0, blk, kdef = state['Q0'], state['blk'], state['kdef']
    # ------------------------------------------------------------------ 1. 助教評分操作
    HK3_H(doc, '1. 封面與助教評分操作', 1)
    HK3_P(doc, '這一章讓助教不必讀完全文，就能在 GUI 上用滑鼠找到三個評分項目的證據；其餘章節（第 2~9 章）是完整的原理說明。'
               '您現在看的這份 Word 檔，就是按下 GUI 上 「Doc3 Word」 即時產生的。')
    HK3_H(doc, '1.1 評分項目與本作業的對應', 2)
    HK3_TBL(doc, ['評分項目', '配分', '在 GUI 上看哪裡', '在本文件看哪裡'], [
        ['影像壓縮', '30%', '「RUN 執行」（case-3，方法 DCT-JPEG / SVD）、「品質掃描 Sweep」、Q 與 k 滑桿、色度下拉選單、第 (6) 格的 PIL 對照文字',
         '第 3~7 章（流程每一步的原理）、第 8 章（實測結果）、第 9 章（SVD）'],
        ['GUI 改進', '30%', '控制區／繪圖區拆分、新增的按鈕／下拉／滑桿、滑桿即時更新、點原圖選區塊、狀態列、繪圖工具列、修正的模板錯誤',
         '第 10 章（改了什麼、修了哪 15 個模板錯誤、程式架構）'],
        ['說明整個流程', '40%', '「Doc3 Word」（本文件，完整版）、「mkNOTE 說明」（繪圖區的精簡文字版）',
         '全文；建議依 1.5 節的閱讀導覽表閱讀'],
    ], widths=[1.0, 0.5, 2.6, 1.9], size=9, caption='表 1-2　三個評分項目的對應')

    HK3_H(doc, '1.2 GUI 長什麼樣子', 2)
    HK3_P(doc, '在主視窗按 「HK3」 後，視窗分成**上方控制區（4 排）**與**下方繪圖區**。「RUN」、「品質掃描」、「mkNOTE」 只會清掉繪圖區，控制區永遠都在，'
               '所以不必每次重新找按鈕。圖 1-1 是版面示意（黃色是產生本文件的按鈕，綠色是壓縮的兩個主要按鈕，紅字是預設值）。')
    HK3_FIG(doc, HK3_sec01_layout_fig(R), width=6.3, caption='圖 1-1　HK3 視窗版面示意：上方 4 排控制區 + 下方繪圖區（2x3 張圖 + 工具列）')
    HK3_TBL(doc, ['排', '控制項', '作用', '評分項目'], [
        ['1', '「Doc1 教材」', '用預設瀏覽器開啟 understandinglinearalgebra.org 的 JPEG 章節', '說明'],
        ['1', '「Doc2 PDF」', '開啟 HK3Space 裡的 PDF 教材；沒有檔案時跳出提示（不會沒反應）', '說明'],
        ['1', '「Doc3 Word」', '重新計算並產生 HK3.docx，然後打開它（評分用的完整說明）', '說明'],
        ['1', '「Doc4 影片」', '用預設瀏覽器開啟教學影片（YouTube）', '說明'],
        ['1', '「Edit-HK3」', '用內建編輯器開啟 HK3.txt', 'GUI'],
        ['1', '「mkNOTE 說明」', '在繪圖區顯示文字版（精簡）說明', '說明'],
        ['1', '「SAVE 存說明」', '把說明框的內容存回 HK3.txt', 'GUI'],
        ['1', '「Space 資料夾」', '列出 HK3Space 資料夾裡的檔案', 'GUI'],
        ['2', '「RUN 執行」', '依目前的 case、方法、色度設定壓縮一次，並在繪圖區畫出結果', '壓縮'],
        ['2', '「品質掃描 Sweep」', 'Q=%s 各跑一次（分批執行不卡畫面），畫 PSNR-bpp 曲線並列表' % ','.join(str(q) for q in R['sweep_Qs']), '壓縮'],
        ['2', 'case 下拉', 'case-1 灰階 DCT 單通道示範；case-2 影像基礎（彩色／灰階／裁切／Y Cb Cr 通道）；case-3 彩色影像壓縮（預設）', 'GUI'],
        ['2', '方法下拉', '「DCT-JPEG」（預設）或 「SVD」', '壓縮'],
        ['2', '色度子取樣下拉', '「4:2:0」（預設）或 「4:4:4」', '壓縮'],
        ['3', '「Q 品質 (1~100)」', '品質係數，預設 50；越大越清楚、檔案越大', '壓縮'],
        ['3', '「k 奇異值個數 (1~256)」', 'SVD 保留幾個奇異值，預設 %d' % kdef, '壓縮'],
        ['3', '「區塊 列」 / 「區塊 行」 (0~63)', '選要檢視的 8x8 亮度區塊，預設 (%d, %d)；也可直接用滑鼠點原圖' % (blk['by'], blk['bx']), 'GUI'],
        ['4', '狀態列', '顯示 Q 或 k、bytes、壓縮比、PSNR、計算時間、使用的影像檔路徑與錯誤訊息', 'GUI'],
    ], widths=[0.35, 1.7, 3.2, 0.75], size=8.5,
            caption='表 1-3　控制區每個控制項的作用與主要對應的評分項目（壓縮 = 影像壓縮 30%，GUI = GUI 改進 30%，說明 = 說明整個流程 40%）；滑桿拖動時約 0.15 秒後自動重算，不必再按 RUN')

    HK3_H(doc, '1.3 評分項目一：影像壓縮（30%）的滑鼠步驟', 2)
    s_lo = R['dct'][10]
    s_hi = R['dct'][90]
    d444 = R['dct444'][Q0]
    swQ = R['sweep_Qs']
    state.update(d444=d444, s_hi=s_hi, s_lo=s_lo, swQ=swQ)


def HK3_sec01_step3(doc, R, state):
    Q0, blk, d444, d50 = state['Q0'], state['blk'], state['d444'], state['d50']
    fm, kdef, p50, s20 = state['fm'], state['kdef'], state['p50'], state['s20']
    s_hi, s_lo, swQ = state['s_hi'], state['s_lo'], state['swQ']
    HK3_TBL(doc, ['步驟', '滑鼠操作', '預期看到的畫面與數字'], [
        ['1', '在主視窗按 「HK3」 按鈕',
         '出現 HK3 視窗。預設為 case-3、DCT-JPEG、4:2:0、Q=%d、k=%d、區塊 (%d,%d)' % (Q0, kdef, blk['by'], blk['bx'])],
        ['2', '按第 2 排的 「RUN 執行」',
         '繪圖區出現 2x3 張圖（見圖 1-2）。Q=%d：%s bytes、壓縮比 %.2f:1、%.3f bpp、PSNR %.2f dB' % (Q0, fm(d50['bytes']), d50['ratio'], d50['bpp'], d50['psnr'])],
        ['3', '看第 (6) 格文字的下半部（PIL 對照）',
         'PIL（libjpeg）同為 Q=%d：%s bytes、PSNR %.2f dB；與自製版的位元組數差 %.2f%%、PSNR 差 %.3f dB'
         % (Q0, fm(p50['bytes']), p50['psnr'], 100.0 * abs(d50['bytes'] - p50['bytes']) / p50['bytes'], abs(d50['psnr'] - p50['psnr']))],
        ['4', '在第 3 排把 「Q 品質」 滑桿拖到 10，放開；再拖到 90',
         '滑桿拖動時約 0.15 秒後自動重算重畫（不用按 RUN）。Q=10：%s bytes（%.1f:1）、%.2f dB；Q=90：%s bytes（%.1f:1）、%.2f dB。重建圖由模糊、有方塊變得清楚'
         % (fm(s_lo['bytes']), s_lo['ratio'], s_lo['psnr'], fm(s_hi['bytes']), s_hi['ratio'], s_hi['psnr'])],
        ['5', '把第 2 排的色度下拉從 「4:2:0」 改選 「4:4:4」（Q 設回 %d）' % Q0,
         '色度不再子取樣：%s bytes、PSNR %.2f dB（4:2:0 為 %s bytes、%.2f dB）。原理見第 3 章、比較見第 8 章'
         % (fm(d444['bytes']), d444['psnr'], fm(d50['bytes']), d50['psnr'])],
        ['6', '把方法下拉改選 「SVD」，拖動第 3 排的 「k」 滑桿',
         '第 (4) 格變成奇異值衰減曲線、(5) 變成累積能量比例（標出目前的 k）、(6) 顯示 k、儲存的數值個數、壓縮比、bpp、PSNR。'
         'k=%d：%s 個數值、壓縮比 %.2f:1、%.3f bpp、PSNR %.2f dB' % (s20['k'], fm(s20['numbers']), s20['ratio'], s20['bpp'], s20['psnr'])],
        ['7', '按第 2 排的 「品質掃描 Sweep」',
         '狀態列顯示掃描進度；完成後畫出 PSNR 對 bpp 的曲線（自製 DCT、PIL JPEG、SVD 同位元率三條）並列出表格。'
         'Q=%d 時 %.3f bpp、%.2f dB；Q=%d 時 %.3f bpp、%.2f dB（DCT 曲線兩端）'
         % (swQ[0], R['dct'][swQ[0]]['bpp'], R['dct'][swQ[0]]['psnr'], swQ[-1], R['dct'][swQ[-1]]['bpp'], R['dct'][swQ[-1]]['psnr'])],
    ], widths=[0.45, 2.2, 3.35], size=8.5, caption='表 1-4　影像壓縮（30%）：滑鼠操作與預期結果（數字是本次實測，GUI 上應該得到相同的值）')
    HK3_FIG(doc, HK3_sec01_run_fig(R), width=6.4,
            caption='圖 1-2　預設設定按 RUN 後繪圖區應有的畫面（依實測數字重畫）：(1) 原圖與區塊框 (2) 重建圖 (3) 放大的誤差圖 '
                    '(4) 所選區塊量化前的 DCT 係數 (5) 量化後的整數係數 (6) 文字資訊')

    HK3_H(doc, '1.4 評分項目二：GUI 改進（30%）的滑鼠步驟', 2)
    HK3_TBL(doc, ['步驟', '滑鼠操作', '預期看到的畫面（對應的改進）'], [
        ['1', '依序按 「RUN 執行」、「mkNOTE 說明」、「品質掃描 Sweep」',
         '只有下方繪圖區被換掉，上方 4 排控制區一直在（原模板會把整個畫面清掉）。連按 「RUN」：先停掉舊的計算再重新算（修正原模板）'],
        ['2', 'RUN 之後，用滑鼠在左上角的原圖上點任何位置（例如眼睛附近）',
         '(1) 的區塊框移到被點到的 8x8 區塊，(4)(5) 兩格換成該區塊的係數。預設區塊 (%d,%d) 是像素列 %d~%d、行 %d~%d'
         % (blk['by'], blk['bx'], blk['by'] * 8, blk['by'] * 8 + 7, blk['bx'] * 8, blk['bx'] * 8 + 7)],
        ['3', '拖動 「Q」、「k」、「區塊 列」、「區塊 行」 任一滑桿',
         '拖動時約 0.15 秒後自動重算重畫，不必再按 RUN；狀態列顯示 bytes、壓縮比、PSNR 與計算時間'],
        ['4', '看第 4 排狀態列；操作下方繪圖工具列的放大鏡、十字箭頭、磁碟圖示',
         '狀態列顯示目前的 Q/k、結果數字、影像檔路徑與錯誤訊息；工具列可縮放、平移、存圖（把誤差圖放大就能看清區塊邊界）'],
        ['5', '逐一試 case 下拉（case-1、case-2、case-3）與方法、色度下拉',
         'case-1 灰階 DCT 單通道示範；case-2 彩色／灰階／裁切／Y Cb Cr 通道。圖直接放滿繪圖區（原模板是 Canvas 套 Canvas，圖很小）；case-1 不再把 test_input.png 寫進資料夾'],
        ['6', '按 「Doc1」、「Doc4」；按 「Doc2 PDF」；按 「Space 資料夾」；按 「Edit-HK3」',
         '「Doc1」、「Doc4」 用預設瀏覽器開網頁（不再寫死 Chrome）；「Doc2」 沒有 PDF 時跳提示；「Space」 列出 HK3Space 的檔案，資料夾不存在時跳提示而不當機；「Edit-HK3」 開 HK3.txt'],
        ['7', '按 「mkNOTE 說明」，在說明框改幾個字（可含反斜線、雙引號），連按兩次 「SAVE 存說明」',
         '兩次存檔後 HK3.txt 內容完全相同，也不會因特殊字元損壞（修正原模板的存檔錯誤）'],
        ['8', '（選擇性）關閉程式，把 HK3C.png 暫時改名，重新按 「HK3」 再按 「RUN」',
         '依序找 HK3Space、HK3HOMEDIR、上層資料夾；都找不到就跳出選檔視窗，用滑鼠選檔，狀態列說明原因，程式不會當掉'],
    ], widths=[0.45, 2.25, 3.3], size=8.5, caption='表 1-5　GUI 改進（30%）：滑鼠操作與預期結果；十五項模板錯誤的完整清單見第 10 章')

    HK3_H(doc, '1.5 評分項目三：說明整個流程（40%）與閱讀導覽', 2)
    HK3_TBL(doc, ['步驟', '滑鼠操作', '預期看到的畫面'], [
        ['1', '按第 1 排的 「Doc3 Word」',
         '程式重新計算本文件所有的數字（本次約 %.1f 秒）並產生 HK3.docx，成功後狀態列更新並自動打開檔案，也就是本文件；失敗時會跳出訊息（不會當掉）' % R['time']],
        ['2', '在 Word 中依下表由第 2 章讀到第 9 章',
         '每章都是「先給直覺，再給公式，再給實測數字」；每個概念都有圖，數字都和 GUI 上的 RUN 結果一致'],
        ['3', '按 「mkNOTE 說明」',
         '繪圖區顯示同樣內容的精簡文字版，適合快速複習'],
    ], widths=[0.45, 2.0, 3.55], size=8.5, caption='表 1-6　說明整個流程（40%）：滑鼠操作與預期結果')


def HK3_sec01_step4(doc, state):
    blk = state['blk']
    HK3_TBL(doc, ['章', '主題', '讀完可以回答的問題'], [
        ['2', '什麼是數位影像', '影像在電腦裡長什麼樣子？為什麼壓縮得下去（四種冗餘）？有損與無損差在哪？'],
        ['3', '色彩空間：RGB 轉 YCbCr 與色度子取樣', '為什麼先轉成亮度與色差？3x3 矩陣怎麼乘、反矩陣怎麼還原？4:2:0 丟掉了什麼？'],
        ['4', '離散餘弦轉換 DCT', '為什麼切成 8x8 區塊？D = C B C^T 在算什麼？為什麼能量集中在左上角？'],
        ['5', '量化', '失真到底從哪一步來？品質係數 Q 如何縮放量化表？'],
        ['6', 'Zigzag、RLE 與熵編碼', '係數怎麼變成 0/1 位元？Huffman 碼為什麼省空間？bytes 怎麼算出來？'],
        ['7', '解壓縮流程與 PSNR', '解碼端要做哪些步驟？PSNR、壓縮比、bpp 的定義與意義？'],
        ['8', '實際結果', '各個 Q 的壓縮比與畫質？和 libjpeg 差多少？4:2:0 與 4:4:4 差多少？'],
        ['9', 'SVD 低秩近似', 'SVD 怎麼壓縮影像？為什麼同位元率下輸給 DCT？為什麼 JPEG 用 DCT？'],
        ['10', '流程總結、GUI 改進與程式架構', '整個流程一張圖看完；GUI 改了什麼；程式有哪些函數'],
        ['11', '參考資料', '教材、影片與標準文件'],
    ], widths=[0.4, 2.2, 3.4], size=8.5, caption='表 1-7　閱讀導覽')
    HK3_P(doc, '**閱讀小提示**：全文共用同一個範例區塊（列 %d、行 %d 的 8x8 亮度區塊）與同一張 HK3C.png，所以第 4~7 章的圖表可以前後對照；'
               '符號約定：B 是像素區塊、D 是 DCT 係數、q 是量化後的整數、T 是量化表、C 是 8x8 DCT 矩陣。' % (blk['by'], blk['bx']))


def HK3_docsec_01(doc, R):
    state = {}
    HK3_sec01_step1(doc, R, state)
    HK3_sec01_step2(doc, R, state)
    HK3_sec01_step3(doc, R, state)
    HK3_sec01_step4(doc, state)

####################################################################
### 第 2 章：什麼是數位影像
####################################################################
def HK3_sec02_size(n):
    # 位元組數 -> 好讀的單位（以 1024 為進位）
    n = float(n)
    if n < 1024.0 ** 2:
        return '%.0f KiB' % (n / 1024.0)
    if n < 1024.0 ** 3:
        return '%.1f MiB' % (n / 1024.0 ** 2)
    return '%.1f GiB' % (n / 1024.0 ** 3)

def HK3_sec02_entropy(a):
    # 整數陣列的經驗熵（位元/樣本）：只看符號出現機率時，平均每個樣本至少需要幾位元
    cnt = np.bincount(np.asarray(a).ravel().astype(np.int64))
    p = cnt[cnt > 0] / float(cnt.sum())
    return float(-(p * np.log2(p)).sum())

def HK3_sec02_pool(a):
    # 2x2 平均縮小（只用在小格子的顯示，畫起來比較快）：(H,W) 或 (H,W,3) -> 一半大小
    H2 = (a.shape[0] // 2) * 2
    W2 = (a.shape[1] // 2) * 2
    b = a[:H2, :W2].astype(np.float64)
    if b.ndim == 2:
        return b.reshape(H2 // 2, 2, W2 // 2, 2).mean(axis=(1, 3))
    return b.reshape(H2 // 2, 2, W2 // 2, 2, b.shape[2]).mean(axis=(1, 3))

def HK3_sec02_fig_sampling():
    fig = Figure(figsize=(8.0, 2.7))
    ax1, ax2, ax3 = fig.subplots(1, 3)
    x = np.linspace(0, 1, 400)
    f = lambda t: 0.5 + 0.32 * np.sin(2 * np.pi * 1.5 * t) + 0.12 * np.sin(2 * np.pi * 4.0 * t + 0.8)
    n = 16
    xs = (np.arange(n) + 0.5) / n
    ys = f(xs)
    ax1.plot(x, f(x), color='#888888', lw=1.3, label='continuous f(x)')
    ax1.vlines(xs, 0, ys, color='#2060C0', lw=0.8)
    ax1.plot(xs, ys, 'o', color='#2060C0', ms=3.5, label='%d samples' % n)
    ax1.set_title('(a) Sampling: measure at %d positions' % n, fontsize=8)
    ax1.set_xlabel('position x', fontsize=8)
    ax1.set_ylabel('brightness', fontsize=8)
    ax1.set_ylim(0, 1.3)
    ax1.legend(fontsize=6.5, loc='upper center', ncol=2)
    L = 8
    levels = np.arange(L) / (L - 1.0)
    yq = np.round(ys * (L - 1)) / (L - 1.0)
    for lv in levels:
        ax2.axhline(lv, color='#DDDDDD', lw=0.7, zorder=0)
    ax2.plot(x, f(x), color='#BBBBBB', lw=1.0, zorder=1)
    ax2.plot(xs, ys, 'o', mfc='white', mec='#2060C0', ms=4, label='measured value')
    ax2.plot(xs, yq, 's', color='#C03030', ms=3.5, label='rounded to %d levels' % L)
    ax2.vlines(xs, ys, yq, color='#C03030', lw=0.7)
    ax2.set_yticks(levels)
    ax2.set_yticklabels([str(i) for i in range(L)], fontsize=6.5)
    ax2.set_title('(b) Quantization: %d levels (3 bit)' % L, fontsize=8)
    ax2.set_xlabel('position x', fontsize=8)
    ax2.set_ylim(-0.05, 1.3)
    ax2.legend(fontsize=6.5, loc='upper center', ncol=2)
    v8 = np.round(ys * 255).astype(int)
    ax3.vlines(np.arange(n), 0, v8, color='#2060C0', lw=1.4)
    for i in range(n):
        ax3.text(i, v8[i] + 6, str(v8[i]), ha='center', va='bottom', fontsize=6.5, rotation=90)
    ax3.set_ylim(0, 310)
    ax3.set_title('(c) 8 bit: 256 levels, stored as integers', fontsize=8)
    ax3.set_xlabel('sample index i', fontsize=8)
    ax3.set_ylabel('stored integer I[i]', fontsize=8)
    for a in (ax1, ax2, ax3):
        a.tick_params(labelsize=7)
    fig.tight_layout()
    return fig

def HK3_sec02_fig_res(R):
    Y = np.clip(R['ycc'][:, :, 0], 0, 255)
    H, W = Y.shape
    fig = Figure(figsize=(8.0, 4.4))
    axs = fig.subplots(2, 4)
    for j, n in enumerate([16, 32, 64, 128]):
        # 把影像等分成 n x n 塊取平均（影像比 n 小時，邊界至少留 1 個像素，不會出錯）
        ys = np.linspace(0, H, n + 1).astype(int)
        xs = np.linspace(0, W, n + 1).astype(int)
        small = np.array([[Y[ys[i]:max(ys[i + 1], ys[i] + 1), xs[k]:max(xs[k + 1], xs[k] + 1)].mean()
                           for k in range(n)] for i in range(n)])
        axs[0, j].imshow(small, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
        axs[0, j].set_title('%d x %d pixels' % (n, n), fontsize=8)
    for j, b in enumerate([1, 2, 4, 8]):
        L = 2 ** b
        Yq = np.floor(Y / 256.0 * L) * (255.0 / (L - 1))
        axs[1, j].imshow(Yq, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
        axs[1, j].set_title('%d bit = %d levels' % (b, L), fontsize=8)
    for a in axs.ravel():
        a.set_xticks([])
        a.set_yticks([])
    fig.tight_layout()
    return fig

def HK3_sec02_fig_patch(R):
    blk = R['block']
    by, bx = blk['by'], blk['bx']
    img = R['img']
    r0, c0 = by * 8, bx * 8
    fig = Figure(figsize=(8.0, 2.9))
    ax1, ax2, ax3 = fig.subplots(1, 3, gridspec_kw=dict(width_ratios=[1, 1, 1.15]))
    ax1.imshow(img)
    ax1.add_patch(Rectangle((c0 - 0.5, r0 - 0.5), 8, 8, ec='red', fc='none', lw=1.6))
    ax1.annotate('8x8 patch', xy=(c0 + 4, r0 + 8), xytext=(c0 - 60, r0 + 110), color='red', fontsize=7,
                 bbox=dict(fc='white', ec='none', alpha=0.75, pad=1.0), arrowprops=dict(arrowstyle='->', color='red', lw=0.9))
    ax1.set_title('(a) whole image %d x %d' % (img.shape[1], img.shape[0]), fontsize=8)
    ax1.set_xticks([])
    ax1.set_yticks([])
    ax2.imshow(img[r0:r0 + 8, c0:c0 + 8], interpolation='nearest')
    ax2.set_title('(b) the 8x8 patch, enlarged', fontsize=8)
    ax2.set_xticks([])
    ax2.set_yticks([])
    P = img[r0:r0 + 8, c0:c0 + 8, 0]
    ax3.imshow(P, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
    for i in range(8):
        for j in range(8):
            ax3.text(j, i, str(int(P[i, j])), ha='center', va='center', fontsize=7.5, color='white' if P[i, j] < 128 else 'black')
    ax3.set_xticks(range(8))
    ax3.set_xticklabels([str(c0 + j) for j in range(8)], fontsize=6.5)
    ax3.set_yticks(range(8))
    ax3.set_yticklabels([str(r0 + i) for i in range(8)], fontsize=6.5)
    ax3.set_xlabel('column j', fontsize=7)
    ax3.set_ylabel('row i', fontsize=7)
    ax3.set_title('(c) R channel values I[i,j]', fontsize=8)
    fig.tight_layout()
    return fig

def HK3_sec02_regions(R):
    # 兩個固定位置的區域（紅鼻子、藍色臉頰），用比例表示，圖片大小改變也能用
    return [('nose', (0.70, 0.78, 0.36, 0.56), '#FFFF00'), ('cheek', (0.30, 0.50, 0.26, 0.34), '#FFFFFF')]

def HK3_sec02_fig_channels(R):
    img = R['img']
    H, W = img.shape[:2]
    Y = np.clip(R['ycc'][:, :, 0], 0, 255)
    fig = Figure(figsize=(8.0, 4.3))
    axs = fig.subplots(2, 4)
    ip = HK3_sec02_pool(img).astype(np.uint8)
    Yp = HK3_sec02_pool(Y)
    axs[0, 0].imshow(ip, extent=(0, W, H, 0))
    for nm, (a, b, c, d), col in HK3_sec02_regions(R):
        axs[0, 0].add_patch(Rectangle((int(c * W), int(a * H)), int(d * W) - int(c * W), int(b * H) - int(a * H), ec=col, fc='none', lw=1.3))
        axs[0, 0].text(int(c * W), int(a * H) - 4, nm, color=col, fontsize=6.5, va='bottom')
    axs[0, 0].set_title('RGB image (array H x W x 3)', fontsize=7.5)
    axs[1, 0].imshow(Yp, cmap='gray', vmin=0, vmax=255)
    axs[1, 0].set_title('gray image (array H x W)', fontsize=7.5)
    for c, nm in enumerate('RGB'):
        axs[0, c + 1].imshow(ip[:, :, c], cmap='gray', vmin=0, vmax=255)
        axs[0, c + 1].set_title('%s channel: numbers as gray' % nm, fontsize=7.5)
        t = np.zeros_like(ip)
        t[:, :, c] = ip[:, :, c]
        axs[1, c + 1].imshow(t)
        axs[1, c + 1].set_title('%s channel: shown in %s' % (nm, ['red', 'green', 'blue'][c]), fontsize=7.5)
    for a in axs.ravel():
        a.set_xticks([])
        a.set_yticks([])
    fig.tight_layout()
    return fig

def HK3_sec02_fig_corr(R, r_adj):
    img = R['img'].astype(np.float64)
    Y = R['ycc'][:, :, 0]
    H, W = Y.shape
    rng = np.random.default_rng(1)
    n = 4000
    ii = rng.integers(0, H, n)
    jj = rng.integers(0, W - 1, n)
    fig = Figure(figsize=(8.0, 3.3))
    ax1, ax2 = fig.subplots(1, 2)
    ax1.scatter(Y[ii, jj], Y[ii, jj + 1], s=3, alpha=0.3, color='#2060C0', linewidths=0)
    ax1.plot([0, 255], [0, 255], '--', color='#C03030', lw=0.9)
    ax1.set_xlabel('luminance of pixel (i, j)', fontsize=8)
    ax1.set_ylabel('luminance of its right neighbour (i, j+1)', fontsize=8)
    ax1.set_title('(a) neighbouring pixels  (r = %.2f)' % r_adj[0], fontsize=8.5)
    ax2.scatter(img[ii, jj, 1], img[ii, jj, 2], s=3, alpha=0.3, color='#208040', linewidths=0)
    ax2.plot([0, 255], [0, 255], '--', color='#C03030', lw=0.9)
    ax2.set_xlabel('G value of a pixel', fontsize=8)
    ax2.set_ylabel('B value of the same pixel', fontsize=8)
    ax2.set_title('(b) G vs B at the same pixel  (r = %.2f)' % r_adj[1], fontsize=8.5)
    for a in (ax1, ax2):
        a.set_xlim(0, 255)
        a.set_ylim(0, 255)
        a.set_aspect('equal')
        a.tick_params(labelsize=7)
    fig.tight_layout()
    return fig

def HK3_sec02_step1(doc, R, state):
    import zlib
    img = R['img']
    H, W = R['H'], R['W']
    raw = R['raw']
    fm = HK3_fmt_round
    blk = R['block']
    d50 = R['dct'][50]
    HK3_H(doc, '2. 什麼是數位影像', 1)
    HK3_P(doc, '要壓縮影像，先要知道影像是什麼、裡面哪些部分「多餘」。這一章先回答三個問題：**影像在電腦裡長什麼樣子？為什麼需要壓縮？為什麼壓縮得下去？**')

    # ---------------------------------------------------------------- 2.1
    HK3_H(doc, '2.1 取樣與量化：把連續的光變成整數', 2)
    HK3_P(doc, '真實世界的光線強度是位置的**連續函數** f(x, y)。電腦只能存有限個數字，所以相機要做兩件事：')
    HK3_BUL(doc, '**取樣（sampling）**：只在規則的方格點上量一次亮度。它決定影像有幾個像素，也就是空間解析度。')
    HK3_BUL(doc, '**量化（quantization）**：把量到的連續亮度四捨五入成有限個整數層級。它決定每個像素用幾位元，也就是亮度解析度。')
    HK3_EQ(doc, ['$I[i,j] = @mathrm{round}@left( (L-1) @cdot f(i@Delta, j@Delta) @right)$',
                 '$L = 2^{b}, @quad b = 8 @Rightarrow L = 256 @quad (@mathrm{0 = black,  255 = white})$'], fontsize=15, width=5.6, dy=0.5)
    HK3_P(doc, '其中 f 先正規化到 0~1，Δ 是取樣間隔，b 是每個樣本的位元數。**本作業的影像是 8 位元（b = 8）**：每個數值是 0~255 的整數。')
    HK3_FIG(doc, HK3_sec02_fig_sampling(), width=6.0,
            caption='圖 2-1　一維示意：(a) 取樣 (b) 量化成 8 個層級（3 位元）(c) 8 位元時儲存的整數。層級越多，四捨五入的誤差越小')
    HK3_P(doc, '取樣太粗與量化太粗各有各的失真樣子（圖 2-2）：取樣太粗，細節消失、出現馬賽克方塊；量化太粗，平滑的漸層變成一階一階的階梯（假輪廓）。'
               '之後 JPEG 的失真步驟也是「量化」，只是被量化的不是像素值，而是 DCT 係數（第 5 章）。')
    HK3_FIG(doc, HK3_sec02_fig_res(R), width=6.0, dpi=120,
            caption='圖 2-2　上排：降低取樣數（像素越少越粗糙）；下排：降低量化層級（位元越少越出現階梯）。用亮度（灰階）示範')

    # ---------------------------------------------------------------- 2.2
    HK3_H(doc, '2.2 像素、陣列與通道', 2)
    HK3_P(doc, '取樣與量化之後，影像就是一個**數字陣列**。灰階影像是 H x W 的矩陣 I，I[i, j] 是第 i 列、第 j 行的像素亮度（原點在左上角，i 向下、j 向右）。'
               '彩色影像在每個位置多存三個數 (R, G, B)，所以是 H x W x 3 的陣列。')
    HK3_TBL(doc, ['影像類型', '每像素位元', '陣列形狀', '可表示的亮度／顏色數'], [
        ['二值影像', '1', 'H x W', '2'],
        ['灰階影像', '8', 'H x W', '2^8 = %s' % fm(2 ** 8)],
        ['RGB 彩色影像（本作業）', '24', 'H x W x 3', '2^24 = %s' % fm(2 ** 24)],
    ], widths=[2.1, 1.1, 1.2, 1.6], size=9, caption='表 2-1　常見的影像類型')
    ncol = int(len(np.unique((img[:, :, 0].astype(np.int64) << 16) | (img[:, :, 1].astype(np.int64) << 8) | img[:, :, 2].astype(np.int64))))
    nch = [int(len(np.unique(img[:, :, c]))) for c in range(3)]
    ps = [R['dct'][Q]['psnr'] for Q in R['sweep_Qs']]
    HK3_P(doc, '**HK3C.png 的規格**（由程式從影像直接量出）：')
    HK3_BUL(doc, '尺寸：%d x %d = %s 個像素，3 個通道，每通道 8 位元（24 位元／像素）。' % (W, H, fm(H * W)))
    HK3_BUL(doc, '實際用到的顏色只有 **%d 種**（理論上限 %s 種）；R、G、B 通道各只用了 %d、%d、%d 個不同的值。' % (ncol, fm(2 ** 24), nch[0], nch[1], nch[2]))
    HK3_BUL(doc, '這是一張色塊化（顏色種類很少）的狒狒影像，但毛髮處相鄰像素的顏色會一下子跳到另一種顏色，**空間高頻成分很多**。'
                 '所以同樣的位元率下 PSNR 比一般照片低：本次 Q=%d~%d 的 PSNR 大約只有 %.0f~%.0f dB（第 8 章）。這是影像的特性，不是程式的問題。'
            % (min(R['sweep_Qs']), max(R['sweep_Qs']), min(ps), max(ps)))
    HK3_EQ(doc, ['$@mathrm{raw} = H @times W @times 3 = %d @times %d @times 3 = %s@, @mathrm{bytes}$'
                 % (H, W, format(raw, ',').replace(',', '{,}'))], fontsize=15, width=5.6, dy=0.5)
    HK3_P(doc, '圖 2-3 把影像上一個 8x8 小區塊放大：看起來是一塊顏色，其實就是 64 個整數。**這個區塊（第 %d 列區塊、第 %d 行區塊，像素列 %d~%d、行 %d~%d）會在第 4~7 章一路當範例**。'
          % (blk['by'], blk['bx'], blk['by'] * 8, blk['by'] * 8 + 7, blk['bx'] * 8, blk['bx'] * 8 + 7))
    HK3_FIG(doc, HK3_sec02_fig_patch(R), width=6.0,
            caption='圖 2-3　影像就是數字：(a) 整張圖與 8x8 區塊的位置 (b) 區塊放大 (c) 區塊 R 通道的 64 個整數（座標是原圖的列與行）')
    state.update(H=H, W=W, d50=d50, fm=fm)
    state.update(img=img, ncol=ncol, raw=raw, zlib=zlib)


def HK3_sec02_step2(doc, R, state):
    H, W, d50, fm = state['H'], state['W'], state['d50'], state['fm']
    img, raw = state['img'], state['raw']

    # ---------------------------------------------------------------- 2.3
    HK3_H(doc, '2.3 RGB 三個通道', 2)
    HK3_P(doc, '彩色影像可以看成**三張灰階影像疊在一起**：R 通道記錄每個像素有多紅，G 記錄有多綠，B 記錄有多藍。'
               '數值越大，該顏色的光越強；三種光相加就是我們看到的顏色（加法混色）。灰階影像只需要一張矩陣，所以資料量是彩色的三分之一。')
    HK3_FIG(doc, HK3_sec02_fig_channels(R), width=6.0, dpi=120,
            caption='圖 2-4　上排：原圖與 R、G、B 三張矩陣（把數值當亮度顯示）；下排：灰階版本與只保留單一通道顏色的樣子')
    rows = []
    topch = {}
    for nm, (a, b, c, d), col in HK3_sec02_regions(R):
        m = img[int(a * H):int(b * H), int(c * W):int(d * W)].reshape(-1, 3).mean(axis=0)
        topch[nm] = 'RGB'[int(np.argmax(m))]
        rows.append([{'nose': '紅鼻子（圖 2-4 的 nose 框）', 'cheek': '藍色臉頰（cheek 框）'}[nm], '%.0f' % m[0], '%.0f' % m[1], '%.0f' % m[2],
                     'RGB'[int(np.argmax(m))] + ' 通道最大'])
    HK3_TBL(doc, ['區域', '平均 R', '平均 G', '平均 B', '結果'], rows, widths=[2.3, 0.8, 0.8, 0.8, 1.3], size=9,
            caption='表 2-2　圖 2-4 兩個框內的平均像素值：鼻子框內平均值最大的是 %s 通道，臉頰框內是 %s 通道（對照圖 2-4 中該通道最亮的地方）' % (topch['nose'], topch['cheek']))

    # ---------------------------------------------------------------- 2.4
    HK3_H(doc, '2.4 為什麼需要壓縮', 2)
    HK3_P(doc, '沒有壓縮的影像很占空間。大小的算法就是「像素數 x 每像素的位元組數」，這張 %d x %d 的小圖已經要 **%s bytes（%s）**；'
               '解析度再大一點、再加上時間（影片），數字就會爆炸：' % (W, H, fm(raw), HK3_sec02_size(raw)))
    ph = 4000 * 3000 * 3
    fhd = 1920 * 1080 * 3
    HK3_TBL(doc, ['例子', '解析度', '原始大小（未壓縮 RGB）'], [
        ['本作業 HK3C.png', '%d x %d' % (W, H), '%s bytes（%s）' % (fm(raw), HK3_sec02_size(raw))],
        ['手機相片（1200 萬像素）', '4000 x 3000', '%s bytes（%s）' % (fm(ph), HK3_sec02_size(ph))],
        ['Full HD 影片一幀', '1920 x 1080', '%s bytes（%s）' % (fm(fhd), HK3_sec02_size(fhd))],
        ['Full HD 影片 30 幀／秒，一秒', '1920 x 1080 x 30', '%s bytes（%s）' % (fm(fhd * 30), HK3_sec02_size(fhd * 30))],
        ['Full HD 影片 30 幀／秒，一分鐘', '1920 x 1080 x 30 x 60', '%s bytes（%s）' % (fm(fhd * 30 * 60), HK3_sec02_size(fhd * 30 * 60))],
    ], widths=[2.4, 1.6, 2.0], size=9, caption='表 2-3　未壓縮影像的大小（只要 numpy 陣列大小乘上位元組數就能算出來）')
    HK3_P(doc, '衡量壓縮效果有兩個常用數字（第 7 章有更完整的定義）：')
    HK3_EQ(doc, ['$@mathrm{CR} = @frac{N_{@mathrm{raw}}}{N_{@mathrm{comp}}}, @qquad @mathrm{bpp} = @frac{8 @times N_{@mathrm{comp}}}{H @times W}$'],
           fontsize=15, width=5.0, dy=0.8)
    HK3_P(doc, '其中 N_raw 是原始位元組數，N_comp 是壓縮後的位元組數。壓縮比 CR 越大越省空間；bpp（bits per pixel）是每個像素平均用幾位元，未壓縮的 RGB 是 24 bpp。'
               '以後面第 8 章的結果預告：Q=50 時只要 **%s bytes**，壓縮比 **%.2f : 1**，只用 %.3f bpp（原本 24 bpp），代價是 PSNR %.2f dB。'
          % (fm(d50['bytes']), d50['ratio'], d50['bpp'], d50['psnr']))
    state.update(a=a, b=b, c=c)


def HK3_sec02_step3(doc, R, state):
    a, b, c, d50 = state['a'], state['b'], state['c'], state['d50']
    fm, img, ncol, raw = state['fm'], state['img'], state['ncol'], state['raw']
    zlib = state['zlib']

    # ---------------------------------------------------------------- 2.5
    HK3_H(doc, '2.5 無損壓縮與有損壓縮', 2)
    zc = zlib.compress(img.tobytes(), 9)
    z = len(zc)
    zok = '相同' if zlib.decompress(zc) == img.tobytes() else '不同'
    HK3_P(doc, '壓縮分成兩大類，差別在「解壓縮後和原圖是不是逐位元相同」：')
    HK3_TBL(doc, ['', '無損 lossless', '有損 lossy'], [
        ['解壓縮結果', '與原圖完全相同', '與原圖有誤差（失真）'],
        ['代表', 'PNG、GIF、ZIP', 'JPEG、MP3、影片編碼'],
        ['利用的冗餘', '統計規律與相關性（編碼冗餘、部分空間冗餘）', '再加上「看不出來」的部分（視覺冗餘），主動丟掉資訊'],
        ['壓縮比', '有上限（不能小於資料本身的資訊量）', '可以用畫質換壓縮比，Q 越小壓得越小'],
        ['本作業', '下面用 zlib 做無損基準', 'DCT-JPEG（第 3~8 章）與 SVD（第 9 章）'],
    ], widths=[1.1, 2.4, 2.5], size=9, caption='表 2-4　無損與有損')
    HK3_P(doc, '**一個實測對照**：把 HK3C.png 的原始位元組直接丟給 zlib（DEFLATE，與 PNG 使用同一種演算法，但沒有 PNG 的預測濾波）做無損壓縮，得到 %s bytes，壓縮比 %.2f : 1，'
               '解壓縮後與原圖逐位元%s。因為這張圖只有 %d 種顏色，無損壓縮本來就壓得動。'
               'JPEG 式壓縮在 Q=50 的壓縮比是 %.2f : 1，約為它的 %.1f 倍，**代價是丟掉資訊（PSNR %.2f dB）**。要壓得更小就必須丟資訊，這就是有損壓縮存在的理由。'
          % (fm(z), raw / float(z), zok, ncol, d50['ratio'], d50['ratio'] / (raw / float(z)), d50['psnr']))
    HK3_P(doc, '要注意，JPEG 整條流程裡真正「有損」的只有量化（以及色度子取樣、最後 round 成整數），其他步驟（色彩轉換、DCT、zigzag、RLE、Huffman）在數學上都是可逆的：'
               '第 3 章會量到色彩轉換單獨的來回誤差只有 %.1e 的等級（浮點誤差），第 4 章會量到 DCT 矩陣的正交誤差 %.1e。'
          % (R['ycc_roundtrip_err'], R['orth_err']))

    # ---------------------------------------------------------------- 2.6
    HK3_H(doc, '2.6 影像裡的冗餘：壓縮的根據', 2)
    HK3_P(doc, '壓縮的本質是**拿掉冗餘**，就像把「一一一一一一」寫成「六個一」。影像裡有四種冗餘，JPEG 的各個步驟主要是在對付其中一種（見表 2-5）：')
    f = img.astype(np.float64)
    Y = R['ycc'][:, :, 0]

    def corr(a, b):
        return float(np.corrcoef(np.asarray(a).ravel(), np.asarray(b).ravel())[0, 1])

    r_h = corr(Y[:, :-1], Y[:, 1:])
    r_v = corr(Y[:-1, :], Y[1:, :])
    r_rg = corr(f[:, :, 0], f[:, :, 1])
    r_gb = corr(f[:, :, 1], f[:, :, 2])
    r_rb = corr(f[:, :, 0], f[:, :, 2])
    ent = [HK3_sec02_entropy(img[:, :, c]) for c in range(3)]
    HK3_FIG(doc, HK3_sec02_fig_corr(R, (r_h, r_gb)), width=6.0,
            caption='圖 2-5　(a) 每個點是一對左右相鄰的像素（隨機抽 4000 對）；(b) 每個點是同一個像素的 G 與 B。點往對角線（紅虛線）聚集，表示知道一個就能猜另一個；點排成格狀是因為整張圖只有少數幾種顏色')
    HK3_BUL(doc, '**空間冗餘**：相鄰像素通常很像。若相鄰像素互相獨立，圖 2-5(a) 會是一團均勻的雲；實際上點沿著對角線聚集。'
                 '實測亮度的相鄰像素相關係數：水平 %.2f、垂直 %.2f。這就是 DCT 能把能量集中的原因（第 4 章）。' % (r_h, r_v))
    HK3_BUL(doc, '**色彩冗餘**：R、G、B 每個通道都夾帶了亮度資訊，所以通道之間有相關（圖 2-5(b)；相關係數 R-G %.2f、R-B %.2f、G-B %.2f；'
                 '一般自然照片的三通道相關通常更高）。把亮度與色彩拆開處理會更有效率（第 3 章）。' % (r_rg, r_rb, r_gb))
    HK3_BUL(doc, '**視覺冗餘**：人眼對亮度的細節很敏感，對色彩的細節與高頻的細微變化不敏感，所以可以放心把色度存得粗一點（第 3 章）、把高頻係數量化得更粗（第 5 章）。')
    HK3_BUL(doc, '**編碼冗餘**：像素值（或之後的係數）出現的機率不均勻，卻用固定長度的位元存。本影像 R、G、B 三個通道的經驗熵分別只有 %.2f、%.2f、%.2f 位元（固定長度是 8 位元），'
                 '用變動長度碼（常見的碼短、少見的碼長，第 6 章的 Huffman）就能省下來。' % (ent[0], ent[1], ent[2]))
    HK3_TBL(doc, ['冗餘', '直覺', '對策（JPEG 的步驟）', '章'], [
        ['色彩冗餘', '三個通道相關；亮度與色彩混在一起', 'RGB 轉 YCbCr', '3'],
        ['視覺冗餘（色度）', '人眼對色度的空間細節不敏感', '色度子取樣 4:2:0', '3'],
        ['空間冗餘', '相鄰像素很像', '8x8 區塊 DCT，能量集中到低頻', '4'],
        ['視覺冗餘（高頻）', '人眼對高頻、細微變化不敏感', '量化（高頻量得更粗）', '5'],
        ['編碼冗餘', '符號機率不均、尾巴一大串 0', 'Zigzag + RLE + Huffman', '6'],
    ], widths=[1.3, 2.1, 2.2, 0.4], size=9, caption='表 2-5　冗餘的種類與 JPEG 的對策：本報告第 3~6 章依這個順序展開')


def HK3_docsec_02(doc, R):
    state = {}
    HK3_sec02_step1(doc, R, state)
    HK3_sec02_step2(doc, R, state)
    HK3_sec02_step3(doc, R, state)

####################################################################
### 第 3 章：色彩空間轉換 RGB -> YCbCr 與色度子取樣
####################################################################
def HK3_sec03_brace(n):
    # 給 mathtext 用的千分位（逗號用大括號包起來才不會多出空白）
    return format(int(round(n)), ',').replace(',', '{,}')

def HK3_sec03_num(x):
    # 矩陣元素的顯示：接近 0 的寫成 0（反矩陣的兩個元素約 1e-6），其餘 4 位小數
    if abs(x) < 5e-5:
        return '0'
    return '%.4f' % x

def HK3_sec03_draw_mat(ax, x, yc, rows, cw, rh, fs=9.5):
    # 在座標（單位：英吋）上畫一個帶中括號的矩陣或向量，回傳右邊界 x
    nr = len(rows)
    nc = len(rows[0])
    wt = nc * cw
    h = nr * rh
    top = yc + h / 2.0
    bot = yc - h / 2.0
    e = 0.07
    ax.plot([x + e, x, x, x + e], [top, top, bot, bot], color='black', lw=1.1)
    ax.plot([x + wt - e, x + wt, x + wt, x + wt - e], [top, top, bot, bot], color='black', lw=1.1)
    for i, row in enumerate(rows):
        for j, t in enumerate(row):
            ax.text(x + (j + 0.5) * cw, top - (i + 0.5) * rh, t, ha='center', va='center', fontsize=fs)
    return x + wt

def HK3_sec03_fig_matrix(R):
    M = R['M']
    Mi = R['Minv']
    fig = Figure(figsize=(8.0, 3.9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 3.9)
    ax.axis('off')
    ax.text(0.1, 3.7, 'Encoder side:  RGB -> YCbCr', fontsize=9, fontweight='bold', color='#33415C', va='center')
    ax.text(0.1, 1.8, 'Decoder side:  YCbCr -> RGB  (inverse matrix)', fontsize=9, fontweight='bold', color='#33415C', va='center')
    ycc = [['$Y$'], ['$C_b$'], ['$C_r$']]
    rgb = [['$R$'], ['$G$'], ['$B$']]
    off = [['0'], ['128'], ['128']]
    rh = 0.4
    # 上排：正向
    yc = 2.95
    x = 0.15
    x = HK3_sec03_draw_mat(ax, x, yc, ycc, 0.5, rh) + 0.12
    ax.text(x + 0.08, yc, '=', fontsize=13, ha='center', va='center')
    x += 0.3
    x = HK3_sec03_draw_mat(ax, x, yc, [[HK3_sec03_num(M[i, j]) for j in range(3)] for i in range(3)], 0.85, rh) + 0.08
    x = HK3_sec03_draw_mat(ax, x, yc, rgb, 0.5, rh) + 0.1
    ax.text(x + 0.1, yc, '+', fontsize=13, ha='center', va='center')
    x += 0.3
    x = HK3_sec03_draw_mat(ax, x, yc, off, 0.55, rh)
    ax.text(x + 0.2, yc + 0.4, 'row 1: brightness', fontsize=7.5, color='#555555', va='center')
    ax.text(x + 0.2, yc, 'row 2: blue minus Y', fontsize=7.5, color='#555555', va='center')
    ax.text(x + 0.2, yc - 0.4, 'row 3: red minus Y', fontsize=7.5, color='#555555', va='center')
    # 下排：反向
    yc = 0.85
    x = 0.15
    x = HK3_sec03_draw_mat(ax, x, yc, rgb, 0.5, rh) + 0.12
    ax.text(x + 0.08, yc, '=', fontsize=13, ha='center', va='center')
    x += 0.3
    x = HK3_sec03_draw_mat(ax, x, yc, [[HK3_sec03_num(Mi[i, j]) for j in range(3)] for i in range(3)], 0.85, rh) + 0.1
    ax.text(x + 0.05, yc, '(', fontsize=22, ha='center', va='center')
    x += 0.15
    x = HK3_sec03_draw_mat(ax, x, yc, ycc, 0.5, rh) + 0.1
    ax.text(x + 0.1, yc, '-', fontsize=13, ha='center', va='center')
    x += 0.3
    x = HK3_sec03_draw_mat(ax, x, yc, off, 0.55, rh) + 0.05
    ax.text(x + 0.08, yc, ')', fontsize=22, ha='center', va='center')
    ax.text(x + 0.45, yc, '(matrix = inverse of M)', fontsize=7, color='#555555', va='center')
    return fig

def HK3_sec03_term(coefs, vals):
    # 把 c1*v1 + c2*v2 + c3*v3 寫成 mathtext 字串（係數用 %g 顯示，負號合併成減號）
    out = ''
    for i, (c, v) in enumerate(zip(coefs, vals)):
        t = '%g @times %d' % (abs(c), v)
        if i == 0:
            out += ('-' if c < 0 else '') + t
        else:
            out += (' - ' if c < 0 else ' + ') + t
    return out

def HK3_sec03_fig_channels(R):
    ycc = R['ycc']
    Y, Cb, Cr = ycc[:, :, 0], ycc[:, :, 1], ycc[:, :, 2]
    fig = Figure(figsize=(8.0, 5.4))
    axs = fig.subplots(2, 3)
    for a, ch, ttl in [(axs[0, 0], Y, 'Y  (luminance)'), (axs[0, 1], Cb, 'Cb  (blue difference)'), (axs[0, 2], Cr, 'Cr  (red difference)')]:
        a.imshow(np.clip(HK3_sec02_pool(ch), 0, 255), cmap='gray', vmin=0, vmax=255)
        a.set_title(ttl + ', gray scale 0-255', fontsize=7.5)
    axs[1, 0].imshow(HK3_sec02_pool(R['img']).astype(np.uint8))
    axs[1, 0].set_title('original RGB', fontsize=7.5)
    Cbp = HK3_sec02_pool(Cb)
    Crp = HK3_sec02_pool(Cr)
    flat = np.full_like(Cbp, 128.0)
    cbc = np.clip(np.round(HK3_ycc2rgb(np.stack([flat, Cbp, flat], axis=2))), 0, 255).astype(np.uint8)
    crc = np.clip(np.round(HK3_ycc2rgb(np.stack([flat, flat, Crp], axis=2))), 0, 255).astype(np.uint8)
    axs[1, 1].imshow(cbc)
    axs[1, 1].set_title('Cb shown as colour (Y=128, Cr=128)', fontsize=7.5)
    axs[1, 2].imshow(crc)
    axs[1, 2].set_title('Cr shown as colour (Y=128, Cb=128)', fontsize=7.5)
    for a in axs.ravel():
        a.set_xticks([])
        a.set_yticks([])
    fig.tight_layout()
    return fig

def HK3_sec03_fig_scheme(R):
    fig = Figure(figsize=(8.0, 2.1))
    axs = fig.subplots(1, 3)
    # 每個方案在 4x2 個像素裡的色度樣本位置（以像素為單位的座標，左上角 (0,0)）
    sch = [('4:4:4', [(j + 0.5, i + 0.5) for i in range(2) for j in range(4)]),
           ('4:2:2', [(x, i + 0.5) for i in range(2) for x in (1.0, 3.0)]),
           ('4:2:0', [(x, 1.0) for x in (1.0, 3.0)])]
    for ax, (nm, pos) in zip(axs, sch):
        for i in range(2):
            for j in range(4):
                ax.add_patch(Rectangle((j, i), 1, 1, fc='#F4F4F4', ec='#999999', lw=0.8))
                ax.plot(j + 0.5, i + 0.5, 'o', color='black', ms=4)
        for (x, y) in pos:
            ax.plot(x, y, 's', mfc='none', mec='#C03030', mew=1.6, ms=13)
        n_all = 8 + 2 * len(pos)
        ax.set_xlim(-0.2, 4.2)
        ax.set_ylim(2.2, -0.2)
        ax.set_aspect('equal')
        ax.axis('off')
        ax.set_title('%s : %d samples (%.0f%%)' % (nm, n_all, 100.0 * n_all / 24.0), fontsize=8.5)
    axs[0].plot([], [], 'o', color='black', ms=4, label='Y sample')
    axs[0].plot([], [], 's', mfc='none', mec='#C03030', mew=1.6, ms=8, label='Cb + Cr samples')
    fig.legend(handles=axs[0].get_legend_handles_labels()[0], labels=axs[0].get_legend_handles_labels()[1], loc='lower center', ncol=2, fontsize=7.5, frameon=False)
    fig.subplots_adjust(bottom=0.14, top=0.86, left=0.02, right=0.98, wspace=0.08)
    return fig

def HK3_sec03_pick_patch(R):
    # 挑一個 4x4 的 Cb 小區塊當數字範例：取所有對齊的 4x4 區塊中，起伏（最大減最小）排在第 90 百分位的那一個
    Cb = R['ycc'][:, :, 1]
    H4 = (Cb.shape[0] // 4) * 4
    W4 = (Cb.shape[1] // 4) * 4
    bl = Cb[:H4, :W4].reshape(H4 // 4, 4, W4 // 4, 4).transpose(0, 2, 1, 3)
    rg = bl.max(axis=(2, 3)) - bl.min(axis=(2, 3))
    tgt = np.percentile(rg, 90)
    i, j = np.unravel_index(int(np.argmin(np.abs(rg - tgt))), rg.shape)
    return int(i), int(j)

def HK3_sec03_fig_example(R, ij):
    i, j = ij
    Cb = R['ycc'][:, :, 1]
    P = Cb[4 * i:4 * i + 4, 4 * j:4 * j + 4]
    S = R['cb_sub'][2 * i:2 * i + 2, 2 * j:2 * j + 2]
    U = np.repeat(np.repeat(S, 2, axis=0), 2, axis=1)
    E = P - U
    fig = Figure(figsize=(8.0, 2.6))
    axs = fig.subplots(1, 4)
    lo = float(min(P.min(), S.min()))
    hi = float(max(P.max(), S.max()))
    for a, M, ttl, cm, vmin, vmax in [(axs[0], P, '(a) original Cb, 4x4', 'YlGnBu', lo, hi), (axs[1], S, '(b) average of each 2x2', 'YlGnBu', lo, hi),
                                      (axs[2], U, '(c) copy back to 4x4', 'YlGnBu', lo, hi),
                                      (axs[3], E, '(d) error = (a) - (c)', 'RdBu_r', -max(abs(E).max(), 1.0), max(abs(E).max(), 1.0))]:
        a.imshow(M, cmap=cm, vmin=vmin, vmax=vmax, interpolation='nearest')
        for r in range(M.shape[0]):
            for c in range(M.shape[1]):
                v = M[r, c]
                if cm == 'YlGnBu':
                    dark = (v - vmin) / float(max(vmax - vmin, 1e-9)) > 0.65
                else:
                    dark = abs(v) / float(vmax) > 0.6
                a.text(c, r, '%.0f' % v, ha='center', va='center', fontsize=8, color='white' if dark else 'black')
        a.set_xticks([])
        a.set_yticks([])
        a.set_title(ttl, fontsize=8)
    fig.tight_layout()
    return fig, float((E ** 2).mean())

def HK3_sec03_fig_zoom(R):
    img = R['img']
    rec = R['sub_only_recon']
    H, W = img.shape[:2]
    n = 64
    r0 = min(max(int(0.055 * H), 0), max(H - n, 0))
    c0 = min(max(int(0.28 * W), 0), max(W - n, 0))
    a = img[r0:r0 + n, c0:c0 + n]
    b = rec[r0:r0 + n, c0:c0 + n]
    em, gain = HK3_error_map(a, b)
    fig = Figure(figsize=(8.0, 2.9))
    axs = fig.subplots(1, 3)
    axs[0].imshow(a, interpolation='nearest')
    axs[0].set_title('original %dx%d crop' % (n, n), fontsize=8)
    axs[1].imshow(b, interpolation='nearest')
    axs[1].set_title('after 4:2:0 round trip only', fontsize=8)
    axs[2].imshow(em, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
    axs[2].set_title('error |a - b| x %.0f' % gain, fontsize=8)
    for x in axs:
        x.set_xticks([])
        x.set_yticks([])
    fig.tight_layout()
    return fig, (r0, c0, n)

def HK3_sec03_fig_mse(R, mse_sub, Qs):
    fig = Figure(figsize=(7.0, 3.0))
    ax = fig.add_subplot(1, 1, 1)
    xs = np.arange(len(Qs))
    w = 0.34
    m444 = np.array([R['dct444'][Q]['mse'] for Q in Qs])
    m420 = np.array([R['dct'][Q]['mse'] for Q in Qs])
    ax.bar(xs - w / 2, m444, w, color='#4C78A8', label='4:4:4 (quantization only)')
    ax.bar(xs - w / 2, np.full(len(Qs), mse_sub), w, bottom=m444, color='#F58518', label='+ subsampling alone (MSE %.1f)' % mse_sub)
    ax.bar(xs + w / 2, m420, w, color='#54A24B', label='4:2:0 measured')
    for k in range(len(Qs)):
        ax.text(xs[k] - w / 2, m444[k] + mse_sub + 6, '%.0f' % (m444[k] + mse_sub), ha='center', va='bottom', fontsize=7)
        ax.text(xs[k] + w / 2, m420[k] + 6, '%.0f' % m420[k], ha='center', va='bottom', fontsize=7)
    ax.set_xticks(xs)
    ax.set_xticklabels(['Q=%d' % Q for Q in Qs], fontsize=8)
    ax.set_ylabel('MSE', fontsize=8)
    ax.set_ylim(0, 1.25 * max((m444 + mse_sub).max(), m420.max()))
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=7, loc='upper right')
    ax.set_title('MSE of 4:4:4 + MSE of subsampling  vs  MSE of 4:2:0', fontsize=8.5)
    fig.tight_layout()
    return fig

def HK3_sec03_step1(doc, R, state):
    img = R['img']
    H, W = R['H'], R['W']
    M = R['M']
    Mi = R['Minv']
    ycc = R['ycc']
    Y, Cb, Cr = ycc[:, :, 0], ycc[:, :, 1], ycc[:, :, 2]
    f = img.astype(np.float64)
    fm = HK3_fmt_round
    HK3_H(doc, '3. 色彩空間轉換：RGB → YCbCr 與色度子取樣', 1)
    HK3_P(doc, 'JPEG 在做 DCT 之前，先對彩色影像做兩件事：**(1) 換座標**：把每個像素的 (R, G, B) 用一個 3x3 矩陣換成 (Y, Cb, Cr)，把亮度與色彩分開；'
               '**(2) 丟掉人眼不敏感的部分**：色彩（Cb、Cr）的空間解析度減半。第一件事是純線性代數，完全可逆；第二件事才是有損的。')

    # ---------------------------------------------------------------- 3.1
    HK3_H(doc, '3.1 為什麼不直接壓縮 RGB', 2)
    HK3_BUL(doc, '**RGB 三個通道混在一起**：每個通道都同時帶著亮度與色彩，所以通道之間有相關（本圖的相關係數見 2.6 節與表 3-3）。對三個有重疊資訊的通道各壓一次，是浪費。')
    HK3_BUL(doc, '**人眼對亮度比對色彩敏感**：我們看得清亮度（明暗）的細小變化，卻不太分得出色彩的細小變化；常見的解釋是視覺系統處理明暗的細胞數量與解析度都高於處理色彩的。'
                 '彩色電視當年為了相容黑白電視，也是把訊號拆成「亮度 + 色差」傳送，JPEG 沿用同樣的想法。')
    HK3_P(doc, '所以先把**亮度**與**色彩**拆開：亮度（Y）每個像素都留；色彩（Cb、Cr）可以存得粗一點。要拆開，需要一個可逆的**線性變換**。')

    # ---------------------------------------------------------------- 3.2
    HK3_H(doc, '3.2 RGB → YCbCr：一個 3x3 矩陣乘法', 2)
    HK3_P(doc, '三個新通道的意義是：')
    HK3_BUL(doc, '**Y（亮度，luma）**：R、G、B 的加權平均，就是灰階圖。')
    HK3_BUL(doc, '**Cb（藍色差）**：B 比亮度多出多少（B − Y），再縮放並平移 128。')
    HK3_BUL(doc, '**Cr（紅色差）**：R 比亮度多出多少（R − Y），再縮放並平移 128。')
    HK3_P(doc, '本作業與 JPEG/JFIF 使用同一組係數（ITU-R BT.601）。對每一個像素，把 (R, G, B) 寫成一個**行向量**（3x1），左乘矩陣 M，再加上平移量 (0, 128, 128)：')
    HK3_FIG(doc, HK3_sec03_fig_matrix(R), width=5.9,
            caption='圖 3-1　上：RGB 轉 YCbCr（矩陣乘法加平移）；下：反變換，矩陣正是 M 的反矩陣（記成 M^-1）')
    rs = M.sum(axis=1)
    kb = 0.5 / (1.0 - M[0, 2])
    kr = 0.5 / (1.0 - M[0, 0])
    HK3_P(doc, '**這個矩陣的幾個性質**（都可以直接從 M 的數字看出來）：')
    HK3_BUL(doc, '**第 1 列是加權平均**：三個權重加起來 = %.3f。綠色權重 %.3f 最大、藍色 %.3f 最小，因為人眼對綠光最敏感、對藍光最不敏感。' % (rs[0], M[0, 1], M[0, 2]))
    HK3_BUL(doc, '**第 2、3 列的係數和 = %.3f、%.3f**（理論上都是 0）：所以灰色像素（R = G = B）一定得到 Cb = Cr = 128，色差通道只記錄「偏離灰色多少」。' % (abs(rs[1]), abs(rs[2])))
    HK3_BUL(doc, '第 2、3 列其實就是色差：把 Y 的式子代進去可以驗證，下面兩式與矩陣是同一件事。')
    HK3_EQ(doc, ['$C_b = %.4f @times (B - Y) + 128$' % kb, '$C_r = %.4f @times (R - Y) + 128$' % kr], fontsize=15, width=3.6, dy=0.5)
    HK3_P(doc, '整張圖的矩陣寫法：把所有 N = H x W 個像素排成 N x 3 的矩陣 X，則轉換就是一次矩陣乘法（程式裡的 HK3_rgb2ycc 只有一行：rgb 乘上 M 的轉置，再加上平移量）：')
    HK3_EQ(doc, ['$X_{@mathrm{ycc}} = X_{@mathrm{rgb}} @, M^{T} + @mathbf{1}@, @mathbf{o}^{T}, @qquad @mathbf{o} = (0, 128, 128)^{T}$'], fontsize=15, width=5.0, dy=0.5)
    HK3_H(doc, '3.2.1 反矩陣：解碼端怎麼還原', 3)
    det = float(np.linalg.det(M))
    HK3_P(doc, 'M 的行列式 det(M) = %.4f 不等於 0，所以 M **可逆**。解碼端只要乘上反矩陣就能還原（先減掉平移量 128）：' % det)
    HK3_EQ(doc, ['$R = Y + %.3f @times (C_r - 128)$' % Mi[0, 2],
                 '$G = Y - %.4f @times (C_b - 128) - %.4f @times (C_r - 128)$' % (abs(Mi[1, 1]), abs(Mi[1, 2])),
                 '$B = Y + %.3f @times (C_b - 128)$' % Mi[2, 1]], fontsize=15, width=4.4, dy=0.5)
    HK3_P(doc, '（反矩陣有兩個元素在理論上（用沒有四捨五入的 BT.601 係數）是 0；M 的係數只取到小數第 6 位，所以數值上約 %.0e 的量級，圖 3-1 寫成 0。）'
               '程式用 np.linalg.inv(M) 算出反矩陣。實測把整張圖轉過去再轉回來，最大誤差只有 **%.1e**（浮點誤差）：**色彩轉換本身不損失任何資訊**。'
               % (max(abs(Mi[0, 1]), abs(Mi[2, 2])), R['ycc_roundtrip_err']))
    HK3_H(doc, '3.2.2 實際算一次', 3)
    # 挑三個有代表性的像素：最紅、最藍、最接近灰色
    cand = [('最紅的像素（Cr 最大）', int(np.argmax(Cr))), ('最藍的像素（Cb 最大）', int(np.argmax(Cb))),
            ('最接近灰色的像素（Cb、Cr 都最接近 128）', int(np.argmin(np.abs(Cb - 128) + np.abs(Cr - 128))))]
    rows = []
    for nm, idx in cand:
        r, c = divmod(idx, W)
        rows.append([nm, '(%d, %d)' % (r, c), '(%d, %d, %d)' % tuple(int(v) for v in img[r, c]),
                     '%.2f' % Y[r, c], '%.2f' % Cb[r, c], '%.2f' % Cr[r, c]])
    HK3_TBL(doc, ['像素', '位置 (列, 行)', '(R, G, B)', 'Y', 'Cb', 'Cr'], rows, widths=[2.3, 0.9, 1.1, 0.55, 0.55, 0.55], size=9,
            caption='表 3-1　三個像素的轉換結果：Cr 最大的像素就是最紅的，Cb 最大的像素就是最藍的；最接近灰色的像素 Cb、Cr 最接近 128（灰色的色差為 0）')
    state.update(Cb=Cb, Cr=Cr, H=H, M=M)
    state.update(Mi=Mi, W=W, Y=Y, cand=cand)
    state.update(f=f, fm=fm, img=img, nm=nm)
    state.update(rows=rows)


def HK3_sec03_step2(doc, R, state):
    Cb, Cr, M, Mi = state['Cb'], state['Cr'], state['M'], state['Mi']
    W, Y, cand, f = state['W'], state['Y'], state['cand'], state['f']
    img, nm = state['img'], state['nm']
    r0, c0 = divmod(cand[0][1], W)
    p = [int(v) for v in img[r0, c0]]
    HK3_P(doc, '以第一個像素 (R, G, B) = (%d, %d, %d) 為例，逐項乘開：' % tuple(p))
    HK3_EQ(doc, ['$Y = ' + HK3_sec03_term(M[0], p) + ' = %.2f$' % Y[r0, c0],
                 '$C_b = ' + HK3_sec03_term(M[1], p) + ' + 128 = %.2f$' % Cb[r0, c0],
                 '$C_r = ' + HK3_sec03_term(M[2], p) + ' + 128 = %.2f$' % Cr[r0, c0]], fontsize=12, width=6.0, dy=0.45)
    back = Mi @ np.array([Y[r0, c0], Cb[r0, c0] - 128.0, Cr[r0, c0] - 128.0])
    HK3_P(doc, '把 (Y, Cb − 128, Cr − 128) 乘上反矩陣，得到 (R, G, B) = (%.1f, %.1f, %.1f)，與原像素一致。' % tuple(back))

    # ---------------------------------------------------------------- 3.3
    HK3_H(doc, '3.3 Y、Cb、Cr 三張通道圖', 2)
    HK3_FIG(doc, HK3_sec03_fig_channels(R), width=5.9, dpi=120,
            caption='圖 3-2　上排：Y、Cb、Cr 當成灰階圖（固定 0~255 的灰階，所以色差圖對比較低）；下排：原圖，以及把 Cb 或 Cr 單獨還原成顏色的樣子')
    HK3_P(doc, '看圖可以發現：**Y 就是一張完整的黑白照片**，毛髮、眼睛等細節都在這裡；Cb、Cr 比較「平」，大部分只有色塊的輪廓。用數字量化這個觀察：')
    stats = []
    for nm, ch in [('R', f[:, :, 0]), ('G', f[:, :, 1]), ('B', f[:, :, 2]), ('Y', Y), ('Cb', Cb), ('Cr', Cr)]:
        stats.append([nm, '%.0f ~ %.0f' % (ch.min(), ch.max()), '%.1f' % ch.std(), '%.2f' % np.abs(np.diff(ch, axis=1)).mean()])
    HK3_TBL(doc, ['通道', '數值範圍', '標準差', '相鄰像素差的平均 |Δ|'], stats, widths=[0.8, 1.4, 1.2, 2.2], size=9,
            caption='表 3-2　各通道的統計：|Δ| 是左右相鄰像素差的絕對值平均，越小代表越平滑')
    dY = np.abs(np.diff(Y, axis=1)).mean()
    dCb = np.abs(np.diff(Cb, axis=1)).mean()
    dCr = np.abs(np.diff(Cr, axis=1)).mean()
    rat = max(dCb, dCr) / dY
    HK3_P(doc, '**Cb、Cr 的相鄰像素差是 Y 的 %.0f%%、%.0f%%**，也就是色差通道的空間變化%s，%s'
          % (100 * dCb / dY, 100 * dCr / dY, '比亮度緩慢得多' if rat < 0.7 else ('比亮度緩慢' if rat < 1.0 else '並沒有比亮度緩慢'),
             '把它們的解析度降低，損失的資訊相對較少。' if rat < 1.0 else '所以子取樣在這張圖上的代價會比較大（見 3.5 節）。'))
    def cc(a, b):
        return float(np.corrcoef(np.asarray(a).ravel(), np.asarray(b).ravel())[0, 1])
    c_ycb, c_ycr, c_cbcr = cc(Y, Cb), cc(Y, Cr), cc(Cb, Cr)
    HK3_TBL(doc, ['', '配對 1', '配對 2', '配對 3'], [
        ['轉換前（RGB）', 'R-G：%.2f' % cc(f[:, :, 0], f[:, :, 1]), 'R-B：%.2f' % cc(f[:, :, 0], f[:, :, 2]), 'G-B：%.2f' % cc(f[:, :, 1], f[:, :, 2])],
        ['轉換後（YCbCr）', 'Y-Cb：%.2f' % c_ycb, 'Y-Cr：%.2f' % c_ycr, 'Cb-Cr：%.2f' % c_cbcr],
    ], widths=[1.4, 1.5, 1.5, 1.6], size=9,
        caption='表 3-3　通道之間的相關係數（皮爾森）：本圖亮度與兩個色差通道的相關係數只有 %.2f、%.2f；兩個色差之間仍有 %.2f（%s）。'
                '轉換的目的是把亮度與色彩分開，並不保證完全去相關' % (c_ycb, c_ycr, c_cbcr, '紅色區域 Cr 高 Cb 低、藍色區域 Cb 高 Cr 低，互補' if c_cbcr < -0.3 else '互相關聯'))
    state.update(dCb=dCb, dCr=dCr, dY=dY)


def HK3_sec03_step3(doc, R, state):
    H, W, fm = state['H'], state['W'], state['fm']

    # ---------------------------------------------------------------- 3.4
    HK3_H(doc, '3.4 色度子取樣：4:4:4、4:2:2、4:2:0', 2)
    HK3_P(doc, '子取樣（chroma subsampling）的做法是：**亮度 Y 每個像素都留，色差 Cb、Cr 只留比較少的樣本**。慣用記法 J:a:b 描述一塊 4 個像素寬、2 列高的區域：J = 4 是區域寬度，a 是第 1 列的色度樣本數，b 是第 2 列的色度樣本數：')
    HK3_BUL(doc, '**4:4:4**：a = 4、b = 4，色度每個像素都留，不子取樣。')
    HK3_BUL(doc, '**4:2:2**：a = 2、b = 2，水平方向每 2 個像素共用一組色度（寬度減半）。')
    HK3_BUL(doc, '**4:2:0**：a = 2、b = 0（第 2 列沿用第 1 列的色度），水平與垂直都減半，每 2x2 個像素共用一組色度。這是 JPEG 最常見的設定，也是本作業的預設。')
    HK3_FIG(doc, HK3_sec03_fig_scheme(R), width=5.9,
            caption='圖 3-3　三種子取樣在 4x2 個像素裡的樣本位置（黑點是亮度樣本，紅框是一組 Cb、Cr 樣本）；標題是樣本總數與相對於 4:4:4 的比例')
    nY = H * W
    nC = R['cb_sub'].size
    HK3_P(doc, '**樣本數的比例**：4:4:4 有 3HW 個樣本；4:2:0 的 Y 有 HW 個，Cb、Cr 各 (H/2)(W/2) 個。本影像實測：')
    HK3_EQ(doc, ['$@frac{HW + 2 @times (H/2)(W/2)}{3HW} = @frac{%s + 2 @times %s}{3 @times %s} = %.2f$'
                 % (HK3_sec03_brace(nY), HK3_sec03_brace(nC), HK3_sec03_brace(nY), R['sub_only_samples_ratio'])], fontsize=15, width=5.0, dy=0.85)
    nb420 = R['dct'][50]['ncoef'] // 64
    nb444 = R['dct444'][50]['ncoef'] // 64
    HK3_P(doc, '也就是**還沒做任何變換，樣本數就已經減半**。接下來要做 DCT 的 8x8 區塊數也跟著減半：4:2:0 共 %s 個區塊，4:4:4 則是 %s 個。'
          % (fm(nb420), fm(nb444)))
    HK3_P(doc, '**怎麼下取樣、上取樣**：下取樣取每個 2x2 的平均；上取樣把每個樣本複製成 2x2（最簡單的 nearest 做法；JPEG 標準沒有規定解碼端要用哪一種上取樣）。'
               '影像尺寸不是偶數時，邊緣會先複製補齊。')
    HK3_EQ(doc, ['$C_b^{@prime}(m,n) = @frac{1}{4} @sum_{u,v @in @{0,1@}} C_b(2m+u,@, 2n+v)$',
                 '$@hat{C}_b(2m+u,@, 2n+v) = C_b^{@prime}(m,n), @qquad u, v @in @{0,1@}$'], fontsize=15, width=4.8, dy=0.7)
    ij = HK3_sec03_pick_patch(R)
    figex, mse_patch = HK3_sec03_fig_example(R, ij)
    HK3_P(doc, '用真實數字看一次：取 Cb 通道裡一個 4x4 的小區塊（從原圖第 %d 列、第 %d 行開始；挑的是起伏排在第 90 百分位的區塊，不是特別挑的極端例子）。'
               '下取樣後 16 個數字剩 4 個，上取樣回來後同一個 2x2 裡的四個值被迫相同，誤差就是每個像素與其 2x2 平均的差：' % (4 * ij[0], 4 * ij[1]))
    HK3_FIG(doc, figex, width=5.9,
            caption='圖 3-4　子取樣的數字例子（Cb 通道）：(a) 原始 (b) 2x2 平均 (c) 複製回 4x4 (d) 誤差；這個小區塊的均方誤差是 %.1f' % mse_patch)


def HK3_sec03_step4(doc, R, state):
    Cb, Cr, H, Mi = state['Cb'], state['Cr'], state['H'], state['Mi']
    W, dCb, dCr, dY = state['W'], state['dCb'], state['dCr'], state['dY']
    img, rows = state['img'], state['rows']

    # ---------------------------------------------------------------- 3.5
    HK3_H(doc, '3.5 只做子取樣的代價：PSNR', 2)
    sub_mse = HK3_psnr(img, R['sub_only_recon'])[0]
    HK3_P(doc, '現在先不做 DCT 與量化，**只做子取樣**：把 Cb、Cr 下取樣再上取樣，Y 完全不動，轉回 RGB，與原圖比較。結果 **PSNR = %.2f dB**（MSE = %.1f）。'
               '（PSNR 的定義在第 7 章，數字越大越接近原圖。）' % (R['sub_only_psnr'], sub_mse))
    figz, (zr, zc, zn) = HK3_sec03_fig_zoom(R)
    HK3_FIG(doc, figz, width=5.9,
            caption='圖 3-5　眼睛附近 %dx%d（左上角在第 %d 列、第 %d 行）放大：亮度 Y 完全沒動，兩張圖的差別只在色彩；右圖是放大後的誤差（誤差集中在色彩變化的邊緣）' % (zn, zn, zr, zc))
    HK3_P(doc, '**這個數字可以用線性代數預測出來。** 子取樣只讓 Cb、Cr 出錯（Y 的誤差是 0）。誤差向量 e = (0, e_Cb, e_Cr) 回到 RGB 時會被反矩陣放大：RGB 誤差 = M^-1 e（M^-1 是 M 的反矩陣），'
               '所以平均每個樣本的 MSE 是')
    HK3_EQ(doc, ['$@mathrm{MSE}_{@mathrm{RGB}} = @frac{1}{3} @mathrm{tr}@left( (M^{-1})^{T} M^{-1} @, @Sigma @right), @qquad @Sigma = E[ e e^{T} ]$'], fontsize=15, width=5.6, dy=0.6)
    A = Mi.T @ Mi
    up_cb = HK3_upsample(R['cb_sub'], (H, W))
    up_cr = HK3_upsample(R['cr_sub'], (H, W))
    e = np.stack([np.zeros((H, W)), Cb - up_cb, Cr - up_cr], axis=2).reshape(-1, 3)
    Sg = e.T @ e / float(e.shape[0])
    pred = float(np.trace(A @ Sg) / 3.0)
    HK3_P(doc, '其中 Σ 是三個通道誤差的二階矩矩陣。實測 Cb、Cr 通道的均方誤差分別是 %.1f、%.1f；代入上式預測 MSE = **%.1f**，而實際量到的 MSE = **%.1f**，只差 %.1f%%'
               '（差在最後的 clip 與 round 成整數）。'
               % (Sg[1, 1], Sg[2, 2], pred, sub_mse, 100.0 * abs(pred - sub_mse) / max(sub_mse, 1e-12)))
    w = np.diag(A) / 3.0
    HK3_P(doc, '矩陣 A = (M^-1)^T M^-1 的對角線除以 3，就是 Y、Cb、Cr 各通道單位誤差對 RGB 的 MSE 的貢獻權重：**Y %.2f、Cb %.2f、Cr %.2f**，三者都在 1 附近。'
               '換句話說，**MSE 與 PSNR 對亮度誤差與色度誤差幾乎一視同仁**，但人眼並不是這樣看的，所以 4:2:0 在 PSNR 上吃虧，視覺上通常吃虧較少。' % (w[0], w[1], w[2]))
    HK3_H(doc, '3.5.1 子取樣為 PSNR 設下的上限', 3)
    Qs = [Q for Q in (10, 50, 90) if Q in R['dct444'] and Q in R['dct']]
    HK3_P(doc, '上面算出「只做子取樣」的 MSE = %.1f。如果量化的誤差與子取樣的誤差互不相干，整條 4:2:0 流程的 MSE 就應該等於「只有量化（4:4:4）的 MSE」加上這個數字。用 R 裡的三組 Q 驗證：' % sub_mse)
    rows = []
    rel = []
    for Q in Qs:
        a = R['dct444'][Q]
        b = R['dct'][Q]
        s = a['mse'] + sub_mse
        rel.append(100.0 * abs(s - b['mse']) / b['mse'])
        rows.append(['%d' % Q, '%.2f' % a['psnr'], '%.1f' % a['mse'], '%.1f' % sub_mse, '%.1f' % s, '%.1f' % b['mse'], '%.2f' % b['psnr']])
    HK3_TBL(doc, ['Q', '4:4:4 PSNR (dB)', '4:4:4 MSE', '+ 子取樣 MSE', '= 相加', '4:2:0 實測 MSE', '4:2:0 PSNR (dB)'], rows,
            widths=[0.4, 1.0, 0.85, 0.95, 0.75, 1.1, 1.0], size=8.5,
            caption='表 3-4　整條流程的 MSE 近似等於「只量化（4:4:4）的 MSE」加上「只子取樣的 MSE」，相差 %.1f%%~%.1f%%' % (min(rel), max(rel)))
    HK3_FIG(doc, HK3_sec03_fig_mse(R, sub_mse, Qs), width=5.0,
            caption='圖 3-6　左邊的堆疊長條（藍 + 橘）與右邊的綠色長條高度接近：兩種誤差大致互不相干，直接相加')
    HK3_P(doc, '這個結果有兩個意義：')
    HK3_BUL(doc, '4:2:0 的 PSNR 有一個**天花板**：即使量化誤差降到接近 0，MSE 也不會低於約 %.1f，本作業（nearest 上取樣）的 4:2:0 PSNR 不會高過約 **%.2f dB**。Q=%d 時 4:4:4 已有 %.2f dB，4:2:0 只有 %.2f dB。'
            % (sub_mse, R['sub_only_psnr'], Qs[-1], R['dct444'][Qs[-1]]['psnr'], R['dct'][Qs[-1]]['psnr']))
    HK3_BUL(doc, '在低到中等的 Q，量化誤差遠大於子取樣誤差（Q=%d：%.1f 對 %.1f），子取樣的代價相對不明顯，卻換到了 **一半的樣本數**。這就是 4:2:0 划算的地方。' % (Qs[0], R['dct444'][Qs[0]]['mse'], sub_mse))
    HK3_P(doc, '實際位元組數與 PSNR 的 4:2:0 對 4:4:4 比較，見第 8 章。')

    # ---------------------------------------------------------------- 3.6
    HK3_H(doc, '3.6 小結', 2)
    HK3_BUL(doc, 'RGB 轉 YCbCr 是**每像素一次 3x3 矩陣乘法**，反變換是反矩陣；轉換本身可逆（來回誤差 %.1e），不省空間，只是把資料整理成「亮度 + 色差」。' % R['ycc_roundtrip_err'])
    HK3_BUL(doc, '色差通道比亮度平滑（|Δ| 只有 Y 的 %.0f%%~%.0f%%），所以對 Cb、Cr 做 4:2:0 子取樣，**樣本數直接減半**（比例 %.2f），這是第一個有損的步驟。' % (100 * min(dCb, dCr) / dY, 100 * max(dCb, dCr) / dY, R['sub_only_samples_ratio']))
    HK3_BUL(doc, '只做子取樣的 PSNR 是 %.2f dB，它同時是 4:2:0 整體 PSNR 的上限。下一章開始處理 Y、Cb、Cr 各自的 8x8 區塊：先做 **DCT**。' % R['sub_only_psnr'])


def HK3_docsec_03(doc, R):
    state = {}
    HK3_sec03_step1(doc, R, state)
    HK3_sec03_step2(doc, R, state)
    HK3_sec03_step3(doc, R, state)
    HK3_sec03_step4(doc, R, state)
