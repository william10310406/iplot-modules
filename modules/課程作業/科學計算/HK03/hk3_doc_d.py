"""HK3 Word 說明（Doc3）第 9~11 章與組成整份文件。"""
import numpy as np
from docx import Document
from docx.shared import Cm
from matplotlib.figure import Figure

from hk3_docbase import HK3_BUL, HK3_EQ, HK3_FIG, HK3_H, HK3_P, HK3_TBL, HK3_doc_fonts, HK3_tx
from hk3_doc_a import HK3_docsec_01, HK3_docsec_02, HK3_docsec_03
from hk3_doc_b import HK3_docsec_04, HK3_docsec_05, HK3_docsec_06
from hk3_doc_c import HK3_docsec_07, HK3_docsec_08
from hk3_core import HK3_error_map, HK3_fmt_int, HK3_status

####################################################################
### 第 9~11 章：SVD 低秩近似、整個流程總結（GUI 與程式架構）、參考資料
####################################################################

def HK3_sec09_layers(R):
    # 綠色通道做一次 SVD（單一 512x512 通道，約 0.05 秒），畫前幾個秩 1 圖層與逐層累加
    g = R['img'][:, :, 1].astype(np.float64)
    U, S, Vt = np.linalg.svd(g, full_matrices=False)
    n = 4
    fig = Figure(figsize=(7.0, 3.8))
    part = np.zeros_like(g)
    for i in range(n):
        layer = S[i] * np.outer(U[:, i], Vt[i, :])
        part = part + layer
        ax = fig.add_subplot(2, n, i + 1)
        ax.imshow(layer[::2, ::2], cmap='gray', interpolation='nearest')
        ax.set_title(HK3_tx('layer %d:  $@sigma_{%d}$ = %.0f' % (i + 1, i + 1, S[i])), fontsize=9)
        ax.axis('off')
        ax2 = fig.add_subplot(2, n, n + i + 1)
        ax2.imshow(np.clip(part[::2, ::2], 0, 255), cmap='gray', vmin=0, vmax=255, interpolation='nearest')
        ax2.set_title('sum of first %d layer%s' % (i + 1, '' if i == 0 else 's'), fontsize=9)
        ax2.axis('off')
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.01, wspace=0.05, hspace=0.14)
    return fig

def HK3_sec09_decay(R):
    S = R['svd_S'].astype(np.float64)
    idx = np.arange(1, S.shape[1] + 1)
    sq = S ** 2
    Ec = 100.0 * np.cumsum(sq, axis=1) / sq.sum(axis=1, keepdims=True)
    cols = ['#d62728', '#2ca02c', '#1f77b4']
    nm = ['R channel', 'G channel', 'B channel']
    fig = Figure(figsize=(7.4, 3.3))
    a1 = fig.add_subplot(1, 2, 1)
    for c in range(3):
        a1.semilogy(idx, S[c], color=cols[c], lw=1.5, label=nm[c])
    a2 = fig.add_subplot(1, 2, 2)
    for c in range(3):
        a2.semilogx(idx, Ec[c], color=cols[c], lw=1.5, label=nm[c])
        for k in R['view_ks']:
            a2.plot([k], [Ec[c, k - 1]], 'o', color=cols[c], ms=4)
    for j, k in enumerate(R['view_ks']):
        for a in (a1, a2):
            a.axvline(k, color='gray', lw=0.8, ls=':')
            a.annotate('k=%d' % k, xy=(k, 1.0), xycoords=('data', 'axes fraction'), xytext=(3, -11 - 11 * j * (a is a1)),
                       textcoords='offset points', fontsize=8, color='dimgray')
    a2.axhline(99.0, color='k', lw=0.8, ls='--')
    a2.text(1.1, 99.2, '99 %', fontsize=8)
    lo = 5.0 * np.floor(Ec[:, 0].min() / 5.0)
    a2.set_ylim(lo, 100.5)
    a1.set_xlabel('index i')
    a1.set_ylabel(HK3_tx('singular value $@sigma_i$ (log scale)'))
    a1.set_title('Singular value decay', fontsize=10)
    a2.set_xlabel('k  (number of layers kept, log scale)')
    a2.set_ylabel('cumulative energy  (%)')
    a2.set_title('Cumulative energy E(k)', fontsize=10)
    for a in (a1, a2):
        a.grid(True, alpha=0.3)
        a.legend(fontsize=8, loc='lower left' if a is a1 else 'lower right')
    fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.15, wspace=0.28)
    return fig

def HK3_sec09_recon(R):
    img = R['img']
    vks = R['view_ks']
    n = len(vks) + 1
    fig = Figure(figsize=(7.6, 4.1))
    ax = fig.add_subplot(2, n, 1)
    ax.imshow(img)
    ax.set_title('original', fontsize=9)
    ax.axis('off')
    gain = HK3_error_map(img, R['svd'][vks[0]]['recon'])[1]
    for j, k in enumerate(vks):
        r = R['svd'][k]
        ax = fig.add_subplot(2, n, j + 2)
        ax.imshow(r['recon'])
        ax.set_title('k=%d  %.2f bpp  %.2f dB' % (k, r['bpp'], r['psnr']), fontsize=8)
        ax.axis('off')
        e = HK3_error_map(img, r['recon'], gain)[0]
        ax = fig.add_subplot(2, n, n + j + 2)
        ax.imshow(e, cmap='gray', vmin=0, vmax=255)
        ax.set_title('error map (x%.0f)' % gain, fontsize=8.5)
        ax.axis('off')
    ax = fig.add_subplot(2, n, n + 1)
    ax.axis('off')
    ax.text(0.5, 0.5, 'Error map =' + chr(10) + '|original - reconstruction|' + chr(10) + 'averaged over R,G,B' + chr(10) +
            'and multiplied by the' + chr(10) + 'same gain (x%.0f) in' % gain + chr(10) + 'all three panels',
            ha='center', va='center', fontsize=8.5)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.01, wspace=0.05, hspace=0.12)
    return fig

def HK3_sec09_equal(R, Qs):
    import matplotlib.patches as mpatches
    img = R['img']
    r0, c0, sz = 28, 165, 80
    fig = Figure(figsize=(7.6, 3.6))
    gs = fig.add_gridspec(2, 5, wspace=0.05, hspace=0.3, left=0.01, right=0.99, top=0.9, bottom=0.01)
    def rect(ax):
        ax.add_patch(mpatches.Rectangle((c0 - 0.5, r0 - 0.5), sz, sz, fill=False, ec='yellow', lw=1.3))
    for j, Q in enumerate(Qs):
        d = R['dct'][Q]
        s = R['svd_match'][Q]
        items = [(d['recon'], 'DCT-JPEG Q=%d' % Q + chr(10) + '%.2f bpp, %.2f dB' % (d['bpp'], d['psnr']), 'zoom: DCT'),
                 (s['recon'], 'SVD k=%d' % s['k'] + chr(10) + '%.2f bpp, %.2f dB' % (s['bpp'], s['psnr']), 'zoom: SVD')]
        for m, (rec, tt, zt) in enumerate(items):
            ax = fig.add_subplot(gs[j, m])
            ax.imshow(rec)
            rect(ax)
            ax.set_title(tt, fontsize=8.5)
            ax.axis('off')
            ax = fig.add_subplot(gs[j, 3 + m])
            ax.imshow(rec[r0:r0 + sz, c0:c0 + sz], interpolation='nearest')
            ax.set_title(zt, fontsize=8.5)
            ax.axis('off')
        ax = fig.add_subplot(gs[j, 2])
        ax.imshow(img[r0:r0 + sz, c0:c0 + sz], interpolation='nearest')
        ax.set_title('zoom: original', fontsize=8.5)
        ax.axis('off')
    return fig

def HK3_sec09_rd(R):
    qs = R['sweep_Qs']
    ks = R['svd_ks']
    fig = Figure(figsize=(7.4, 3.5))
    a = fig.add_subplot(1, 2, 1)
    a.plot([R['dct'][Q]['bpp'] for Q in qs], [R['dct'][Q]['psnr'] for Q in qs], 'o-', color='#1f77b4', lw=1.6,
           label='DCT-JPEG (Q = %d ... %d)' % (qs[0], qs[-1]))
    a.plot([R['svd'][k]['bpp'] for k in ks], [R['svd'][k]['psnr'] for k in ks], 's-', color='#d62728', lw=1.6, ms=4,
           label='SVD (k = %d ... %d)' % (ks[0], ks[-1]))
    for Q in qs:
        d = R['dct'][Q]
        s = R['svd_match'][Q]
        a.plot([d['bpp'], s['bpp']], [d['psnr'], s['psnr']], color='gray', lw=1.0, alpha=0.8)
        a.plot([s['bpp']], [s['psnr']], 'x', color='#d62728', ms=6)
    for k in ks[::2] + [ks[-1]]:
        a.annotate('k=%d' % k, (R['svd'][k]['bpp'], R['svd'][k]['psnr']),
                   xytext=((-50, -3) if k == ks[-1] else (-26, 5) if k == R['view_ks'][-1] else (4, -11)), textcoords='offset points',
                   fontsize=7, color='#d62728')
    rawbpp = 8.0 * R['raw'] / (R['H'] * R['W'])
    a.axvline(rawbpp, color='k', lw=0.8, ls='--')
    a.text(rawbpp * 0.93, a.get_ylim()[0] + 0.7, 'raw: %.0f bpp' % rawbpp, fontsize=8, ha='right', va='bottom')
    a.set_xscale('log')
    a.set_xlim(0.14, 80)
    a.margins(y=0.08)
    a.set_xlabel('bits per pixel (bpp, log scale)')
    a.set_ylabel('PSNR (dB)')
    a.set_title('Rate-distortion: DCT vs SVD', fontsize=10)
    a.grid(True, alpha=0.3)
    a.legend(fontsize=8, loc='upper left')
    b = fig.add_subplot(1, 2, 2)
    gaps = [R['dct'][Q]['psnr'] - R['svd_match'][Q]['psnr'] for Q in qs]
    xs = np.arange(len(qs))
    b.bar(xs, gaps, color='#4c72b0', width=0.65)
    for x, g in zip(xs, gaps):
        b.text(x, g + 0.1, '%.1f' % g, ha='center', va='bottom', fontsize=8)
    b.set_xticks(xs)
    b.set_xticklabels(['Q=%d' % Q for Q in qs], fontsize=8)
    b.set_ylim(0, max(gaps) * 1.18)
    b.set_ylabel('PSNR(DCT) - PSNR(SVD)  (dB)')
    b.set_title('Gap at the same bit rate', fontsize=10)
    b.grid(True, axis='y', alpha=0.3)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.9, bottom=0.14, wspace=0.28)
    return fig

def HK3_sec09_step1(doc, R, state):
    HK3_H(doc, '9. SVD 低秩近似', 1)
    img = R['img']
    H, W = R['H'], R['W']
    S = R['svd_S'].astype(np.float64)
    ks = R['svd_ks']
    vks = R['view_ks']
    qs = R['sweep_Qs']
    sq = S ** 2
    Ec = np.cumsum(sq, axis=1) / sq.sum(axis=1, keepdims=True)
    Etot = np.cumsum(sq.sum(axis=0)) / sq.sum()
    n3 = 3.0 * H * W
    gaps = [R['dct'][Q]['psnr'] - R['svd_match'][Q]['psnr'] for Q in qs]
    kv = vks[-1]
    kx = 20 if 20 in R['svd'] else ks[len(ks) // 2]
    ms_img = float(np.mean(img.astype(np.float64) ** 2))

    HK3_P(doc, 'DCT 的做法是：不管哪一張圖，都用同一組「固定的餘弦圖樣」去表示每個 8x8 區塊。SVD 則走另一條路：'
               '**針對這一張圖自己算出一組最適合它的基底**，再只留下最重要的幾個。這一章回答三個問題：'
               'SVD 低秩近似是怎麼運作的？它存起來要花多少？它和 JPEG 用的 DCT 相比誰比較好？')
    HK3_P(doc, '先講結論：在**相同位元率**之下，SVD 的 PSNR 比 DCT-JPEG 低 **%.1f ~ %.1f dB**（見 9.6 節），'
               'Q = %d 時差 %.1f dB，Q = %d 時差 %.1f dB。這就是 JPEG 選擇 DCT 而不是 SVD 的原因之一，9.7 節會把原因一項一項講清楚。'
               % (min(gaps), max(gaps), qs[0], gaps[0], qs[-1], gaps[-1]))

    # ---------------- 9.1 ----------------
    HK3_H(doc, '9.1 直覺：矩陣可以拆成許多「秩 1 圖層」', 2)
    HK3_P(doc, '灰階影像就是一個 m x n 的矩陣 A（本圖 m = n = %d），彩色影像是 R、G、B 三個矩陣。'
               '**本章對三個通道各自獨立做 SVD**（程式裡的 HK3_svd_prepare 就是對每個通道呼叫一次 numpy 的 SVD）。' % H)
    HK3_P(doc, 'SVD（奇異值分解）說：任何矩陣 A 都能寫成 A = U Σ V^T。U 與 V 的欄向量彼此垂直、長度為 1（正交矩陣），'
               'Σ 是對角矩陣，對角線上的**奇異值** σ1 ≥ σ2 ≥ … ≥ 0。把乘法展開，就是一疊「秩 1 圖層」的加總：')
    HK3_EQ(doc, ['$A = U@,@Sigma@,V^T = @sum_{i=1}^{r} @sigma_i@,u_i@,v_i^T$'], fontsize=18, width=4.6, dy=0.95)
    HK3_P(doc, '每個 u_i v_i^T 是「一個欄向量乘一個列向量」（外積）：整張圖的每一列都只是 v_i^T 的倍數，'
               '所以它是最單純的圖，只有一個橫向圖樣和一個縱向圖樣；σ_i 是這一層的**權重**。'
               '直覺上，第 1 層描述整體的亮暗分佈，後面的圖層一層一層補上更細的結構。')
    HK3_P(doc, '和線性代數的關係：v_i 是對稱矩陣 A^T A 的特徵向量，σ_i^2 是對應的特徵值，u_i 則由 A v_i 得到。'
               '也就是說 SVD 本質上就是 A^T A 的特徵分解，第 3、4 章用到的正交矩陣、轉置與反矩陣在這裡又出現了一次。')
    HK3_EQ(doc, ['$A^T A@,v_i = @sigma_i^2@,v_i, @qquad u_i = @frac{1}{@sigma_i}@,A@,v_i$'], fontsize=17, width=4.8, dy=0.85)
    HK3_FIG(doc, HK3_sec09_layers(R), width=6.0, dpi=120,
            caption='圖 9-1  綠色通道的前 4 個秩 1 圖層（上排，各自拉伸對比，標題為權重 σ）與逐層累加的結果（下排）。'
                    '每個圖層都是「橫向圖樣 x 縱向圖樣」的格狀圖案；第 1 層是整體的亮暗分佈，隨著層數增加，累加結果逐漸出現大塊的明暗結構，但細節仍然模糊。')
    state.update(Ec=Ec, Etot=Etot, H=H, S=S)
    state.update(W=W, gaps=gaps, ks=ks, kv=kv)
    state.update(kx=kx, ms_img=ms_img, n3=n3, qs=qs)
    state.update(sq=sq, vks=vks)


def HK3_sec09_step2(doc, R, state):
    ks, n3, sq = state['ks'], state['n3'], state['sq']

    # ---------------- 9.2 ----------------
    HK3_H(doc, '9.2 Eckart–Young：截斷 SVD 就是最佳低秩近似', 2)
    HK3_P(doc, '只保留前 k 個圖層，就得到秩 k 的近似 A_k：')
    HK3_EQ(doc, ['$A_k = @sum_{i=1}^{k} @sigma_i@,u_i@,v_i^T$'], fontsize=18, width=3.4, dy=0.95)
    HK3_P(doc, '**Eckart–Young 定理**：在所有「秩不超過 k」的矩陣 B 之中，A_k 與 A 最接近（Frobenius 範數與 2-範數皆然），'
               '而且誤差可以直接由被丟掉的奇異值算出（Frobenius 範數是它們平方和的平方根；2-範數則恰好是 σ_{k+1}）：')
    HK3_EQ(doc, ['$@Vert A - A_k @Vert_F = @sqrt{@sum_{i=k+1}^{r} @sigma_i^2} = @min_{@mathrm{rank}(B)@leq k} @Vert A - B @Vert_F$'],
           fontsize=16, width=6.0, dy=1.0)
    HK3_P(doc, '這個定理有一個很實用的推論。因為 ||A||_F^2 = Σσ_i^2（總能量），而 PSNR 用的 MSE 就是 ||A − A_k||_F^2 除以像素數，'
               '所以**不必真的重建影像，只看奇異值就能預測 MSE 與 PSNR**（三個通道合起來平均）：')
    HK3_EQ(doc, ['$@mathrm{MSE}_k @approx @frac{1}{3mn}@;@sum_{c=1}^{3}@quad@sum_{i>k} @sigma_{c,i}^2$'], fontsize=17, width=3.9, dy=0.95)
    rows = []
    maxd = 0.0
    for k in ks:
        tail = float(sq[:, k:].sum())
        mse_p = tail / n3
        psnr_p = 10.0 * np.log10(255.0 ** 2 / max(mse_p, 1e-9))
        r = R['svd'][k]
        d = r['psnr'] - psnr_p
        maxd = max(maxd, abs(d))
        if abs(d) < 0.0005:
            d = 0.0
        rows.append([k, '%.2f %%' % (100.0 * tail / float(sq.sum())), '%.1f' % mse_p, '%.1f' % r['mse'],
                     '%.2f' % psnr_p, '%.2f' % r['psnr'], '%+.3f' % d])
    HK3_TBL(doc, ['k', '丟掉的能量', '預測 MSE', '實測 MSE', '預測 PSNR (dB)', '實測 PSNR (dB)', '差 (dB)'], rows,
            widths=[0.45, 0.95, 0.85, 0.85, 1.05, 1.05, 0.8], size=9,
            caption='表 9-1  Eckart–Young 公式預測值（只用奇異值）與程式實測值（含 float16 儲存、四捨五入成 uint8、clip 到 0~255）的對照。')
    HK3_P(doc, '預測與實測最多只差 **%.3f dB**。' % maxd +
               ('這表示程式裡的 SVD 重建確實就是 Eckart–Young 的最佳近似，float16 儲存、取整數與 clip 造成的額外誤差可以忽略。'
                if maxd < 0.05 else
                '這個差距來自 float16 儲存、取整數與 clip 造成的額外誤差；主要的誤差仍然是被丟掉的奇異值。') +
               '換句話說：**對「固定的 k」，SVD 已經是不可能再改進的最佳解**。'
               '後面會看到，問題不在近似得好不好，而在「每個 k 要付多少儲存量」。')
    state.update(d=d, k=k, maxd=maxd, r=r)
    state.update(rows=rows)


def HK3_sec09_step3(doc, R, state):
    Ec, Etot, H, S = state['Ec'], state['Etot'], state['H'], state['S']
    W, ks, kv, kx = state['W'], state['ks'], state['kv'], state['kx']
    ms_img = state['ms_img']

    # ---------------- 9.3 ----------------
    HK3_H(doc, '9.3 儲存量：k(m+n+1)', 2)
    HK3_P(doc, '要把 A_k 存起來，不必存 m x n 個數，只要存 U 的前 k 欄（m x k）、V 的前 k 欄（n x k）和 k 個奇異值。'
               '每個通道 k(m+n+1) 個數，三個通道共 3k(m+n+1) 個數。壓縮比（以「數值個數」計）和不會變大的條件是：')
    HK3_EQ(doc, ['$@mathrm{ratio} = @frac{mn}{k(m+n+1)}, @qquad k < @frac{mn}{m+n+1}$'], fontsize=17, width=4.6, dy=0.95)
    be_cnt = H * W / (H + W + 1.0)
    HK3_P(doc, '本圖 m = n = %d，所以 mn/(m+n+1) = %.2f：**k 一旦超過 %d，儲存的數值就比原圖還多**。'
               '例如 k = %d 時要存 %s 個數（原圖共 %s 個值），個數比是 %.2f 倍。'
               % (H, be_cnt, int(be_cnt), kx, HK3_fmt_int(R['svd'][kx]['numbers']), HK3_fmt_int(R['raw']),
                  R['svd'][kx]['ratio_count']))
    perlayer = R['svd'][ks[0]]['bytes'] / float(ks[0])
    be_byt = R['svd'][ks[0]]['ratio'] * ks[0]
    HK3_P(doc, '真正存檔時，每個數要佔位元組。原圖每個值只要 1 位元組（8 bit），但 U、V 的元素是介於 -1 和 1 之間的小數，'
               '本程式用 **float16（2 位元組）**；奇異值的大小則和像素總量同級（σ1 至少是 sqrt(mn) 乘上平均像素值，本圖最大約 %s），'
               '而 float16 最大只能表示 65,504，所以奇異值改用 **float32（4 位元組）**。'
               '每個通道要 k(2(m+n)+4) 位元組，三個通道合計：' % HK3_fmt_int(S.max()))
    HK3_EQ(doc, ['$@mathrm{bytes} = 3k@,(2(m+n)+4), @qquad @mathrm{bpp} = @frac{8 @times @mathrm{bytes}}{mn}$'],
           fontsize=17, width=5.0, dy=0.95)
    HK3_P(doc, '也就是**每多保留一個圖層，就要多付 %s 位元組**。以位元組計，break-even 在 k = %.2f，'
               'k 超過 %d 之後 SVD 的檔案比未壓縮的原圖（%s 位元組）還大。'
               '位元組比和個數比差了約兩倍，是因為 SVD 存的是浮點數（每個至少 2 位元組），而原圖的值是 8 位元整數。'
               % (HK3_fmt_int(perlayer), be_byt, int(be_byt), HK3_fmt_int(R['raw'])))

    # ---------------- 9.4 ----------------
    HK3_H(doc, '9.4 奇異值衰減與累積能量', 2)
    HK3_P(doc, '要知道需要保留多少個圖層，就看奇異值掉得多快。下圖左邊是三個通道的奇異值（縱軸取對數），右邊是累積能量比例 E(k)：')
    HK3_EQ(doc, ['$E(k) = @frac{@sigma_1^2 + @sigma_2^2 + @cdots + @sigma_k^2}{@sigma_1^2 + @sigma_2^2 + @cdots + @sigma_r^2}$'], fontsize=17, width=4.0, dy=1.0)
    HK3_FIG(doc, HK3_sec09_decay(R), width=6.0, dpi=130,
            caption='圖 9-2  左：R、G、B 三個通道的奇異值衰減（semilogy）。右：累積能量比例（橫軸為對數），圓點標出第 9.5 節要看的 k。')
    k99 = [int(np.argmax(Ec[c] >= 0.99)) + 1 for c in range(3)]
    HK3_BUL(doc, '**第 1 個奇異值遠大於其他**：σ1 / σ2 = %.1f ~ %.1f，單單第 1 層就占 %.0f ~ %.0f %% 的能量。'
                 '原因是像素值都是正的（0~255），「整體平均亮度」本身就是一個很強的秩 1 成分，作用和 DCT 的 DC 係數類似。'
                 % (float((S[:, 0] / S[:, 1]).min()), float((S[:, 0] / S[:, 1]).max()),
                    100.0 * float(Ec[:, 0].min()), 100.0 * float(Ec[:, 0].max())))
    HK3_BUL(doc, '**第 1 個之後衰減趨緩**：σ_%d 仍有 σ1 的 %.1f %% 左右（三通道平均）。累積到 99 %% 的能量，R、G、B 分別需要 k = %d、%d、%d。'
                 % (kv, 100.0 * float((S[:, kv - 1] / S[:, 0]).mean()), k99[0], k99[1], k99[2]))
    HK3_BUL(doc, '**能量比例會騙人**：k = %d 時三個通道合計已保留 %.1f %% 的能量，但 PSNR 只有 %.2f dB。'
                 '原因是總能量裡包含了平均亮度（影像的均方值是 %.0f），所以剩下的 %.1f %% 乘上這個均方值，MSE 仍有 %.0f。'
                 'PSNR 看的是**誤差**，不是保留的能量比例。'
                 % (kv, 100.0 * float(Etot[kv - 1]), R['svd'][kv]['psnr'], ms_img, 100.0 * (1.0 - float(Etot[kv - 1])),
                    R['svd'][kv]['mse']))
    HK3_P(doc, '**這張圖的紋理（毛髮）很多，是高秩的影像**：尾端的奇異值沒有快速掉到 0，要把它們一個一個補回來都要花儲存量，'
               '這就是低秩近似壓縮效率不高的根本原因。')
    state.update(be_byt=be_byt, perlayer=perlayer)


def HK3_sec09_step4(doc, R, state):
    H, W, k, ks = state['H'], state['W'], state['k'], state['ks']
    r, rows, vks = state['r'], state['rows'], state['vks']

    # ---------------- 9.5 ----------------
    HK3_H(doc, '9.5 不同 k 的重建結果', 2)
    HK3_P(doc, '下圖並排原圖和 k = %s 的重建，以及對應的誤差圖（三張誤差圖用同樣的放大倍數，才能直接比較亮度）。'
               % '、'.join(str(k) for k in vks))
    HK3_FIG(doc, HK3_sec09_recon(R), width=6.0, dpi=120,
            caption='圖 9-3  SVD 低秩近似的重建（上排）與誤差圖（下排）。標題列出 k、位元率與 PSNR。')
    HK3_P(doc, '觀察：k = %d 時，影像像是由少數幾條橫條與直條疊出來的色塊，只有大塊的色彩結構，毛髮與眼睛的細節都沒有；'
               '誤差圖亮的地方集中在毛髮和邊緣。k 增大後細節逐漸回來，但整張圖的每個角落都要靠同樣的全域圖層去修，效率不高。'
               '表 9-2 列出所有測試過的 k：' % vks[0])
    rows = []
    for k in ks:
        r = R['svd'][k]
        rows.append([k, HK3_fmt_int(r['numbers']), '%.2f' % r['ratio_count'],
                     ('%.3f *' % r['ratio'] if r['ratio'] < 1.0 else '%.2f' % r['ratio']), '%.3f' % r['bpp'], '%.2f' % r['psnr']])
    HK3_TBL(doc, ['k', '儲存數值個數 3k(m+n+1)', '壓縮比（個數）', '壓縮比（位元組）', 'bpp', 'PSNR (dB)'], rows,
            widths=[0.5, 1.6, 1.1, 1.1, 0.8, 0.9], size=9,
            caption='表 9-2  不同 k 的 SVD 結果。帶 * 的列表示儲存量已經超過原圖（壓縮比小於 1）。')
    r1, rl = R['svd'][ks[0]], R['svd'][ks[-1]]
    HK3_P(doc, '三個重點：（1）k = %d 時壓縮比高達 %.1f 倍，但 PSNR 只有 %.2f dB，畫面只剩下模糊的整體明暗；'
               '（2）PSNR 隨 k 的增加很慢，從 k = %d 到 k = %d，PSNR 才從 %.2f dB 升到 %.2f dB，位元率卻增加了 %.0f 倍；'
               '（3）k = %d（保留了 %.0f %% 的奇異值）時位元組比只有 %.2f，檔案是原圖的 %.1f 倍大，PSNR 也只有 %.2f dB，'
               '因為被丟掉的奇異值雖然小，累積起來仍有誤差（全部 %d 個都留、且不做 float16 儲存時才是無損，實測最大誤差只有 %.1e）。'
               % (ks[0], r1['ratio'], r1['psnr'], ks[0], ks[-1], r1['psnr'], rl['psnr'], rl['bpp'] / r1['bpp'],
                  ks[-1], 100.0 * ks[-1] / min(H, W), rl['ratio'], 1.0 / rl['ratio'], rl['psnr'], min(H, W), R['svd_full_err']))
    state.update(k=k, rows=rows)


def HK3_sec09_step5(doc, R, state):
    d, k, ks, qs = state['d'], state['k'], state['ks'], state['qs']
    rows = state['rows']

    # ---------------- 9.6 ----------------
    HK3_H(doc, '9.6 與 DCT 在相同位元率下比較', 2)
    HK3_P(doc, '公平的比較必須在**相同的位元率**下進行。對每個 Q，先取 DCT 實際的 bpp，再用下式算出位元組數相近的 SVD 的 k（k 必須是整數，所以兩邊的 bpp 只能相近，不會完全相等）：')
    HK3_EQ(doc, ['$k = @mathrm{round}@left(@frac{@mathrm{bpp} @times mn}{8 @times 3 @times (2(m+n)+4)}@right)$'],
           fontsize=17, width=4.8, dy=1.2)
    rows = []
    for Q in qs:
        d = R['dct'][Q]
        s = R['svd_match'][Q]
        rows.append([Q, HK3_fmt_int(d['bytes']), '%.3f' % d['bpp'], '%.2f' % d['psnr'], s['k'], '%.3f' % s['bpp'],
                     '%.2f' % s['psnr'], '%.2f' % (d['psnr'] - s['psnr'])])
    HK3_TBL(doc, ['Q', 'DCT bytes', 'DCT bpp', 'DCT PSNR', 'SVD 的 k', 'SVD bpp', 'SVD PSNR', 'DCT − SVD (dB)'], rows,
            widths=[0.4, 0.85, 0.75, 0.8, 0.7, 0.7, 0.8, 1.0], size=9,
            caption='表 9-3  相同位元率下，DCT-JPEG（4:2:0）與 SVD 的 PSNR。最後一欄是 DCT 領先的 dB 數。')
    Qa = 30 if 30 in R['dct'] else qs[len(qs) // 2 - 1]
    Qb = 90 if 90 in R['dct'] else qs[-1]
    HK3_FIG(doc, HK3_sec09_equal(R, [Qa, Qb]), width=6.0, dpi=120,
            caption='圖 9-4  相同位元率下的視覺比較（黃框處放大）。在這兩個位元率下，DCT 都保留了較多的毛髮與眼睛細節；'
                    'SVD 的畫面則被橫條與直條的圖樣主導，細節要等 k 很大才出現。')
    HK3_FIG(doc, HK3_sec09_rd(R), width=6.0, dpi=130,
            caption='圖 9-5  左：率失真曲線，DCT（藍）與 SVD（紅，k 從 %d 到 %d），灰線連接相同位元率下的一對點（x 為對應的 SVD）。'
                    '右：相同位元率下 DCT 領先 SVD 的 dB 數。' % (ks[0], ks[-1]))
    Qm = 50 if 50 in R['dct'] else qs[len(qs) // 2]
    tgt = R['dct'][Qm]['psnr']
    bpp_m = R['dct'][Qm]['bpp']
    hi = None
    for k in ks:
        if R['svd'][k]['psnr'] >= tgt:
            hi = k
            break
    HK3_P(doc, '差距有多大？反過來問：**要讓 SVD 達到和 DCT 一樣的畫質，需要多少位元？**以 Q = %d 為例，DCT 用 %.3f bpp 達到 %.2f dB。'
               % (Qm, bpp_m, tgt) + ('' if hi is None or hi == ks[0] else
               'SVD 在 k = %d 時只有 %.2f dB（%.2f bpp），要到 k = %d 才有 %.2f dB（%.2f bpp）；'
               '所以 SVD 需要約 %.1f ~ %.1f 倍的位元才追得上。'
               % (ks[ks.index(hi) - 1], R['svd'][ks[ks.index(hi) - 1]]['psnr'], R['svd'][ks[ks.index(hi) - 1]]['bpp'],
                  hi, R['svd'][hi]['psnr'], R['svd'][hi]['bpp'], R['svd'][ks[ks.index(hi) - 1]]['bpp'] / bpp_m,
                  R['svd'][hi]['bpp'] / bpp_m)))
    km = R['svd_match'][Qm]['k']
    lk = np.log2(np.array(ks, dtype=float))
    pk = np.array([R['svd'][k]['psnr'] for k in ks])
    est = float(np.interp(np.log2(2.0 * km), lk, pk))
    HK3_P(doc, '**公平性的檢查**：這裡的 SVD 只用最簡單的 float16 儲存。假設把 U、V 改成 8 位元（每個數 1 位元組），每個圖層的成本'
               '約減半，同位元率下 k 約加倍。以 Q = %d（k = %d）為例，k 加倍到 %d 時用內插估計 PSNR 約 %.1f dB，'
               % (Qm, km, 2 * km, est) +
               ('仍比 DCT 的 %.2f dB 低 %.1f dB。（這個估計沒有計入 8 位元量化的額外誤差，對 SVD 是有利的。）所以差距主要來自方法本身，而不是儲存格式。'
                % (tgt, tgt - est) if est < tgt else
                '已經追上 DCT 的 %.2f dB，所以儲存格式對這個比較的影響不能忽略。' % tgt))
    state.update(Qm=Qm)


def HK3_sec09_step6(doc, R, state):
    Ec, H, Qm, W = state['Ec'], state['H'], state['Qm'], state['W']
    be_byt, gaps, maxd, perlayer = state['be_byt'], state['gaps'], state['maxd'], state['perlayer']

    # ---------------- 9.7 ----------------
    HK3_H(doc, '9.7 為什麼 JPEG 用 DCT，而不是 SVD？', 2)
    HK3_P(doc, 'Eckart–Young 說 SVD 是「**固定 k**的最佳」，但壓縮要的是「**固定位元數**的最佳」，這是兩件不同的事。'
               '一個圖層要付 %s 位元組，而 Q = %d 的整個 JPEG 檔只有 %s 位元組，**只夠 SVD 存 %.1f 個圖層**。'
               '下表整理 DCT 在各方面的優勢：'
               % (HK3_fmt_int(perlayer), Qm, HK3_fmt_int(R['dct'][Qm]['bytes']), R['dct'][Qm]['bytes'] / perlayer))
    nbasis = 100.0 * (H + W) / (H + W + 1.0)
    HK3_TBL(doc, ['面向', 'DCT（JPEG 採用）', 'SVD'],
            [['基底要不要傳',
              '基底是固定的 64 個餘弦圖樣（矩陣 C），編碼端與解碼端都已知，不必存進檔案。',
              '基底 U、V 隨影像而變，必須存進檔案。k(m+n+1) 個數中，基底就占 %.1f %%。' % nbasis],
             ['局部性',
              '8x8 區塊只看局部，一個區塊的邊緣或紋理只影響自己，也容易針對局部調整。',
              '奇異向量橫跨整張圖（長度 %d），眼睛、毛髮等局部細節必須用很多個全域圖層去湊。' % H],
             ['計算與平行',
              '每個區塊做 2 次 8x8 矩陣乘法，每像素約 %d 次乘加，與影像大小無關；區塊互相獨立，可平行、可串流。' % (2 * 8),
              '要對整張圖做 SVD，每像素約 min(m,n) = %d 的量級，影像越大越慢，還要把整張圖放進記憶體。' % min(H, W)],
             ['量化與熵編碼',
              '係數有固定的「頻率」意義，可以用視覺感知的量化表把高頻量粗，Zigzag 後尾端一大串 0，RLE + Huffman 效果很好。',
              '要存的是浮點數的 U、V，幾乎沒有 0，沒有天然的量化表，也沒有零游程可以利用。'],
             ['對紋理的適應',
              '毛髮、邊緣在 DCT 裡只是少數高頻係數，量化掉也只是模糊。',
              '低秩假設要求影像像「橫向圖樣 x 縱向圖樣」的疊加；紋理與斜線是高秩的，本圖要 99 %% 的能量就要 k = %d ~ %d。'
              % (min(int(np.argmax(Ec[c] >= 0.99)) + 1 for c in range(3)), max(int(np.argmax(Ec[c] >= 0.99)) + 1 for c in range(3)))],
             ['最佳性',
              '不是每張圖的最佳，但對相鄰像素高度相關的影像，DCT 的表現接近最佳的 Karhunen–Loève 變換（Ahmed 等人，1974）。',
              '對固定 k 是最佳（Eckart–Young），卻不是對固定位元數的最佳。']],
            widths=[1.0, 2.5, 2.5], size=9,
            caption='表 9-4  DCT 與 SVD 在影像壓縮上的比較。')
    HK3_P(doc, '**SVD 並不是沒有用**：對本質上低秩的資料（平滑漸層、簡單幾何圖形）、雜訊去除、PCA、推薦系統與潛在語意分析，'
               'SVD 都非常好用。但對自然影像的壓縮，「基底固定又不用傳、局部、可平行、能搭配量化與熵編碼」的 DCT 勝出。'
               '如果改成對每個 8x8 區塊各做一次 SVD，則每個區塊都要存自己的基底，更不划算。')
    HK3_P(doc, '**本章小結**')
    HK3_BUL(doc, 'SVD 把矩陣拆成 σ_i u_i v_i^T 的疊加，保留前 k 個就是最佳的秩 k 近似；誤差可由被丟掉的奇異值精確預測'
                 '（預測與實測最多差 %.3f dB）。' % maxd)
    HK3_BUL(doc, '儲存量是 k(m+n+1)，每個圖層要 %s 位元組；以位元組計 k 超過 %d 就比原圖大。' % (HK3_fmt_int(perlayer), int(be_byt)))
    HK3_BUL(doc, '相同位元率下 DCT 比 SVD 高 %.1f ~ %.1f dB。原因是基底固定不用傳、區塊局部、可平行，而且能搭配量化與熵編碼。'
                 % (min(gaps), max(gaps)))


def HK3_docsec_09(doc, R):
    state = {}
    HK3_sec09_step1(doc, R, state)
    HK3_sec09_step2(doc, R, state)
    HK3_sec09_step3(doc, R, state)
    HK3_sec09_step4(doc, R, state)
    HK3_sec09_step5(doc, R, state)
    HK3_sec09_step6(doc, R, state)

####################################################################
### 第 10 章：整個流程總結、GUI 改進與程式架構
####################################################################

def HK3_sec10_box(ax, pos, title, lines, fc, ec, **opt):
    x, y, w, h = pos
    lw, tfs, lfs, dy, y1 = opt.get('lw', 1.3), opt.get('tfs', 9.5), opt.get('lfs', 8.2), opt.get('dy', 2.4), opt.get('y1', 4.6)
    import matplotlib.patches as mpatches
    ax.add_patch(mpatches.FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.0,rounding_size=1.1',
                                         fc=fc, ec=ec, lw=lw, zorder=2))
    ax.text(x + w / 2.0, y + h - 2.0, title, ha='center', va='center', fontsize=tfs, fontweight='bold', zorder=3)
    for i, ln in enumerate(lines):
        ax.text(x + w / 2.0, y + h - y1 - dy * i, ln, ha='center', va='center', fontsize=lfs, zorder=3)

def HK3_sec10_arrow(ax, p0, p1, color='#444444', lw=1.5, style='-|>', ls='-'):
    ax.annotate('', xy=p1, xytext=p0, zorder=4,
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0, mutation_scale=12))

def HK3_sec10_flow():
    import matplotlib.patches as mpatches
    fig = Figure(figsize=(7.2, 9.2))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 72)
    ax.set_ylim(0, 92)
    ax.axis('off')
    bh, pitch, y0 = 8.6, 11.2, 75.4
    ex, dx, bw = 1.0, 41.5, 29.5
    encfc, encec = '#dbe9fb', '#3b6ea8'
    decfc, decec = '#dff2e1', '#3f8f4f'
    enc = [('E1  Input image', ['RGB, H x W x 3, uint8 (8 bit each)', 'raw size = H*W*3 bytes']),
           ('E2  RGB -> YCbCr', ['[Y,Cb,Cr] = M [R,G,B] + off', 'off = [0,128,128], M = 3x3 (BT.601)']),
           ('E3  Chroma subsampling 4:2:0', ['Cb, Cr: average of every 2x2 pixels', 'Y keeps the full resolution']),
           ('E4  8x8 blocks + 2D DCT', ['level shift: B = pixel - 128', 'D = C B C^T  (all blocks at once)']),
           ('E5  Quantization  (LOSSY)', ['q = round( D / T(Q) )', 'T(Q): standard table scaled by Q']),
           ('E6  Zigzag + run-length (RLE)', ['DC: difference to previous block', 'AC: (zero run, value) pairs + EOB']),
           ('E7  Huffman coding + header', ['frequent symbols get short codes', 'bytes = ceil(bits / 8) + header'])]
    dec = [('D7  Output image + PSNR', ['round, clip to 0..255 (uint8)', 'PSNR = 10 log10(255^2 / MSE)']),
           ('D6  YCbCr -> RGB', ['[R,G,B] = M^-1 ([Y,Cb,Cr] - off)', 'inverse of the 3x3 matrix']),
           ('D5  Chroma upsampling', ['copy each Cb, Cr sample into 2x2', '(nearest neighbour)']),
           ('D4  Inverse DCT + 128', ["B = C^T D' C  (all blocks at once)", 'then add the 128 back']),
           ('D3  Dequantization', ["D' = q * T(Q)", 'needs only q and Q, not the original']),
           ('D2  RLE decode + inverse zigzag', ['rebuild the 8x8 integer blocks', 'DC = running sum of differences']),
           ('D1  Huffman decoding', ['bits -> (zero run, value) symbols', 'lossless: same symbols as the encoder'])]
    ax.text(ex + bw / 2.0, 88.4, 'ENCODER  (compress)', ha='center', va='center', fontsize=11.5, fontweight='bold', color=encec)
    ax.text(dx + bw / 2.0, 88.4, 'DECODER  (decompress)', ha='center', va='center', fontsize=11.5, fontweight='bold', color=decec)
    mid = [('compare', 'PSNR, MSE', '#555555'), ('lossless', '(invertible)', '#555555'), ('small loss', '(chroma only)', '#555555'),
           ('lossless', '(orthogonal)', '#555555'), ('MAIN LOSS', '(rounding)', '#c0392b'),
           ('lossless', '(reversible)', '#555555'), None]
    for i in range(7):
        y = y0 - pitch * i
        cy = y + bh / 2.0
        lossy = (i == 4)
        HK3_sec10_box(ax, (ex, y, bw, bh), enc[i][0], enc[i][1], '#fde0dc' if lossy else encfc, '#c0392b' if lossy else encec, lw=2.4 if lossy else 1.3)
        HK3_sec10_box(ax, (dx, y, bw, bh), dec[i][0], dec[i][1], decfc, decec)
        if mid[i] is not None:
            ax.plot([ex + bw, dx], [cy, cy], ls=':', color='#999999', lw=1.2, zorder=1)
            ax.text(36.0, cy + 1.5, mid[i][0], ha='center', va='center', fontsize=8.2, color=mid[i][2],
                    fontweight='bold' if lossy else 'normal', zorder=3, bbox=dict(fc='white', ec='none', pad=0.6))
            ax.text(36.0, cy - 1.6, mid[i][1], ha='center', va='center', fontsize=7.4, color=mid[i][2], zorder=3,
                    bbox=dict(fc='white', ec='none', pad=0.6))
        if i < 6:
            ycur_bottom = y
            ynext_top = y - pitch + bh
            HK3_sec10_arrow(ax, (ex + bw / 2.0, ycur_bottom), (ex + bw / 2.0, ynext_top), color=encec)
            HK3_sec10_arrow(ax, (dx + bw / 2.0, ynext_top), (dx + bw / 2.0, ycur_bottom), color=decec)
    cy6 = y0 - pitch * 6 + bh / 2.0
    HK3_sec10_arrow(ax, (ex + bw, cy6), (dx, cy6), color='#333333', lw=2.6)
    ax.text(36.0, cy6 + 1.7, 'JPEG', ha='center', va='center', fontsize=8.5, fontweight='bold', zorder=5,
            bbox=dict(fc='white', ec='none', pad=0.5))
    ax.text(36.0, cy6 - 1.9, 'bytes', ha='center', va='center', fontsize=8.5, fontweight='bold', zorder=5,
            bbox=dict(fc='white', ec='none', pad=0.5))
    # legend
    ly = 3.0
    for x, fc, ec, tx in [(2.0, encfc, encec, 'encoder step'), (22.0, decfc, decec, 'decoder step'),
                          (42.0, '#fde0dc', '#c0392b', 'the main lossy step')]:
        ax.add_patch(mpatches.Rectangle((x, ly - 0.9), 3.6, 1.8, fc=fc, ec=ec, lw=1.2))
        ax.text(x + 4.6, ly, tx, ha='left', va='center', fontsize=8.5)
    return fig

def HK3_sec10_arch():
    import matplotlib.patches as mpatches
    fig = Figure(figsize=(7.2, 8.0))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 72)
    ax.set_ylim(0, 82)
    ax.axis('off')
    ax.add_patch(mpatches.Rectangle((0.6, 0.6), 70.8, 80.8, fill=False, ec='#777777', lw=1.2, ls='--'))
    ax.text(2.2, 79.4, 'HK3.txt  (the only file submitted)', ha='left', va='center', fontsize=9, fontweight='bold', color='#555555')
    HK3_sec10_box(ax, (2.0, 65.5, 15.5, 8.6), 'Input file', ['HK3C.png', '(HK3Space)'], '#f2f2f2', '#777777', lfs=8.2)
    HK3_sec10_box(ax, (21.0, 65.5, 31.0, 8.6), 'HK3_find_image, HK3_load_image', ['search HK3Space, HK3HOMEDIR, parent', 'else a file dialog (mouse)'], '#f2f2f2', '#777777', tfs=8.6, lfs=8.0)
    HK3_sec10_box(ax, (55.5, 65.5, 14.5, 8.6), 'Image array', ['H x W x 3', 'uint8'], '#f2f2f2', '#777777', lfs=8.2)
    HK3_sec10_arrow(ax, (17.5, 69.8), (21.0, 69.8))
    HK3_sec10_arrow(ax, (52.0, 69.8), (55.5, 69.8))
    ax.add_patch(mpatches.FancyBboxPatch((2.0, 26.2), 68.0, 37.0, boxstyle='round,pad=0.0,rounding_size=1.2',
                                         fc='#fff7e0', ec='#b8860b', lw=1.6, zorder=1))
    ax.text(36.0, 61.1, 'COMPRESSION CORE   (numpy only, no scipy)', ha='center', va='center', fontsize=10, fontweight='bold', zorder=3)
    HK3_sec10_arrow(ax, (62.8, 65.5), (62.8, 63.2))
    cells = [('Color + chroma sampling', ['HK3_rgb2ycc, HK3_ycc2rgb', 'HK3_subsample, HK3_upsample']),
             ('DCT  (matrix form C B C^T)', ['HK3_dct_matrix, HK3_dct_blocks', 'HK3_idct_blocks']),
             ('Quantization', ['HK3_qtable, HK3_quantize', '(quality Q scales the table)']),
             ('Zigzag + RLE + Huffman bits', ['HK3_zigzag_order, HK3_rle, HK3_rle_decode', 'HK3_symbol_freq, HK3_huffman_lengths,',
                                              'HK3_zlib_bytes, HK3_header_bytes']),
             ('Complete codecs', ['HK3_dct_codec  (encode + decode)', 'HK3_svd_prepare, HK3_svd_codec']),
             ('Reference + measurements', ['HK3_pil_jpeg  (libjpeg reference)', 'HK3_psnr, HK3_error_map'])]
    for n, (t, ls_) in enumerate(cells):
        col, row = n % 2, n // 2
        HK3_sec10_box(ax, (3.5 + 33.0 * col, 49.0 - 10.6 * row, 32.0, 10.0), t, ls_, '#ffffff', '#b8860b', lw=1.0, tfs=8.8, lfs=7.8, dy=2.1, y1=4.2)
    HK3_sec10_arrow(ax, (18.5, 26.2), (18.5, 21.6))
    HK3_sec10_arrow(ax, (53.5, 26.2), (53.5, 21.6))
    ax.text(36.0, 23.8, 'same functions, same numbers', ha='center', va='center', fontsize=8.2, style='italic', color='#444444')
    HK3_sec10_box(ax, (2.0, 2.4, 33.0, 19.2), 'GUI  (Tkinter)', ['HK3(): 4 control rows + plot area', 'cmdRUN, HK3_Case3 (sliders, click)', 'HK3_Sweep (after() batches)',
                   'HK3_RUN_CASE1, HK3_RUN_CASE2', 'HK3_embed, HK3_status, HK3_open_file', 'cmdHK3_NOTE, cmdHK3_SAVEB, cmdEditHK3'], '#dbe9fb', '#3b6ea8', tfs=9.5, lfs=7.9, dy=2.4)
    HK3_sec10_box(ax, (37.0, 2.4, 33.0, 19.2), 'Word report  (Doc3 button)', ['cmdDoc3: load image, run HK3_report', 'HK3_report(img) -> R (all numbers)', 'HK3_docsec_01 ... HK3_docsec_11',
                   'HK3_H, HK3_P, HK3_FIG, HK3_EQ, HK3_TBL', 'HK3_build_doc -> HK3.docx -> open'], '#dff2e1', '#3f8f4f', tfs=9.5, lfs=7.9, dy=2.4)
    return fig

def HK3_sec10_step1(R, doc):
    HK3_H(doc, '10. 整個流程總結、GUI 改進與程式架構', 1)
    H, W = R['H'], R['W']
    qs = R['sweep_Qs']
    Qf = 50 if 50 in R['dct'] else qs[len(qs) // 2]
    r = R['dct'][Qf]

    HK3_P(doc, '前面第 2~9 章把壓縮的每個零件分開講。這一章先把它們接成一條完整的流程，'
               '再說明程式（GUI 與 Word 說明）相對於模板改了什麼、修了什麼，最後整理程式架構與作業規則的對應。')

    # ---------------- 10.1 ----------------
    HK3_H(doc, '10.1 整個壓縮與解壓縮流程', 2)
    HK3_P(doc, 'JPEG 式壓縮可以用一句話說完：**把影像換成「大部分是 0、而且可以用短碼表示」的整數，再用最少的位元存起來；'
               '解碼端照原路倒著做一次**。圖 10-1 把整條流程畫在一起：左邊是編碼端（壓縮），右邊是解碼端（解壓縮），'
               '同一列的兩個方塊互為逆運算（第一列是拿輸出圖和原圖比較）；最下面的 JPEG 位元組就是檔案本身。')
    HK3_FIG(doc, HK3_sec10_flow(), width=6.0, dpi=130,
            caption='圖 10-1  JPEG 式影像壓縮的完整流程。藍色為編碼端、綠色為解碼端，紅框的量化是主要的失真來源。'
                    '解碼端只需要量化後的整數與 Q，不需要原圖。')
    HK3_P(doc, '**整個流程只有量化（紅框）是主要的失真來源**：色彩矩陣、DCT（C 是正交矩陣，實測 max|C C^T − I| = %.1e）、'
               'Zigzag + RLE 和 Huffman 在數學上都能完全還原；只有色度子取樣會丟掉色度解析度，以及最後取整數時有不超過 0.5 的誤差。'
               % R['orth_err'])
    mse_sub = 255.0 ** 2 / 10.0 ** (R['sub_only_psnr'] / 10.0)
    sub_share = 100.0 * mse_sub / r['mse']
    HK3_P(doc, '用實測數字驗證：只做 4:2:0 子取樣（不做 DCT、不量化）時，PSNR 是 %.2f dB（MSE = %.0f）；'
               'Q = %d 的完整流程是 %.2f dB（MSE = %.0f）。子取樣單獨造成的 MSE 約為整體的 %.0f %%（兩種誤差不是嚴格相加，這只是粗略的比較）'
               % (R['sub_only_psnr'], mse_sub, Qf, r['psnr'], r['mse'], sub_share) +
               ('，其餘主要來自量化。' if sub_share < 50.0 else '，在這個 Q 之下子取樣的影響已經不小。'))
    HK3_TBL(doc, ['階段', '編碼端', '解碼端', '能否還原', '詳見'],
            [['色彩轉換', 'RGB 乘上 3x3 矩陣得到 Y、Cb、Cr', '乘上反矩陣回到 RGB', '可逆（只有浮點誤差）', '第 3 章'],
             ['色度子取樣', 'Cb、Cr 每 2x2 取平均', '每個樣本複製成 2x2', '否（樣本數剩 %.0f %%）' % (100.0 * R['sub_only_samples_ratio']), '第 3 章'],
             ['DCT', '每個 8x8 區塊 D = C B C^T', 'B = C^T D C', '可逆（C 正交）', '第 4 章'],
             ['量化', 'q = round(D / T)', "D' = q x T", '否（主要失真）', '第 5 章'],
             ['Zigzag + RLE', '排成一列，記錄 (run, value) 與 EOB', '還原成 8x8 整數係數', '可逆', '第 6 章'],
             ['Huffman', '常見符號用短碼', '依碼表還原符號', '可逆', '第 6 章'],
             ['取整與評估', '—', '加回 128、round、clip 成 uint8，算 PSNR', '取整誤差不超過 0.5', '第 7 章']],
            widths=[0.85, 1.7, 1.65, 1.2, 0.6], size=9,
            caption='表 10-1  流程各階段的作用與是否可還原。')
    HK3_P(doc, '再看資料量怎麼一路縮小。以 Q = %d、4:2:0 為例（亮度與兩個色度通道合計）：' % Qf)
    rl = r['rles']
    npairs = sum(len(x['vals']) for x in rl)
    nblk = sum(int(x['nb']) for x in rl)
    neob = sum(int((x['last'] < 62).sum()) for x in rl)
    nzrl = sum(int((x['runs'].astype(np.int64) // 16).sum()) for x in rl)
    pay = int(np.ceil(r['bits_payload'] / 8.0))
    HK3_TBL(doc, ['階段', '數量', '位元組', '說明'],
            [['原圖', '%s 個值' % format(R['raw'], ','), format(R['raw'], ','), '%d x %d x 3，每個值 8 bit' % (H, W)],
             ['YCbCr + 4:2:0 後', '%s 個樣本' % format(int(round(R['sub_only_samples_ratio'] * R['raw'])), ','), '—',
              '樣本數剩 %.0f %%（Cb、Cr 各剩 1/4）' % (100.0 * R['sub_only_samples_ratio'])],
             ['DCT + 量化後', '%s 個係數' % format(r['ncoef'], ','), '—',
              '其中非零 %s 個，零占 %.1f %%' % (format(r['nnz'], ','), 100.0 * r['zero_frac'])],
             ['RLE 符號', '%s 個 (run, value)' % format(npairs, ','), '—',
              '另有 %s 個 DC 差值、%s 個 EOB、%s 個 ZRL' % (format(nblk, ','), format(neob, ','), format(nzrl, ','))],
             ['Huffman 位元', '%s bits' % format(int(r['bits_payload']), ','), format(pay, ','), '含振幅位元，向上取整成位元組'],
             ['加上檔頭', '—', format(r['bytes'], ','), '檔頭約 %d 位元組' % (r['bytes'] - pay)]],
            widths=[1.2, 1.4, 0.9, 2.5], size=9,
            caption='表 10-2  各階段的資料量（Q = %d）。' % Qf)
    HK3_P(doc, '最終結果：**%s 位元組，壓縮比 %.2f 倍，%.3f bpp，PSNR %.2f dB**（若只用 zlib 壓縮 RLE 符號則是 %s 位元組）。'
               '各 Q 的完整結果見第 8 章。' % (format(r['bytes'], ','), r['ratio'], r['bpp'], r['psnr'], format(r['bytes_zlib'], ',')))
    return Qf, qs, r


def HK3_sec10_step2(R, doc, qs):
    HK3_P(doc, '一個重要的說明：本程式的熵編碼**只計算 Huffman 位元數**（依最佳碼長與符號次數），不真的產生位元流；'
               '因為 Huffman 是無損的，解碼端直接從 RLE 符號還原係數，結果與先解 Huffman 再還原完全相同，'
               '而且解碼用的是真的 RLE 符號，不是偷用未壓縮的係數。')

    # ---------------- 10.2 ----------------
    HK3_H(doc, '10.2 GUI 改進了什麼', 2)
    HK3_P(doc, '按下主視窗的 HK3 之後，介面分成**上方控制區（4 排）**和**下方繪圖區**。'
               'RUN、品質掃描、mkNOTE 只會清掉繪圖區，控制區不會被刪掉。每顆按鈕的用法與對應的評分項目見第 1 章；'
               '這裡說明相對於模板「改了什麼、為什麼」。')
    HK3_TBL(doc, ['改進項目', '做法', '好處'],
            [['控制區與繪圖區拆分', '上方 4 排控制區（文件與檔案、計算、滑桿、狀態列），下方繪圖區；RUN、品質掃描、mkNOTE 只清繪圖區。連按 RUN 時先停掉舊的計算。',
              '按鈕不會被畫面清掉；不會同時跑好幾個計算。'],
             ['新增下拉選單', 'case（case-1 灰階 DCT 單通道示範、case-2 影像基礎、case-3 彩色影像壓縮，預設 case-3）、方法（DCT-JPEG / SVD）、色度子取樣（4:2:0 / 4:4:4）。',
              '同一個介面就能比較不同方法與設定。'],
             ['新增滑桿', 'Q 品質（1~100，預設 50）、k 奇異值個數（1~256，預設 20）、區塊 列（0~63，預設 7）、區塊 行（0~63，預設 21）。',
              '直接調整參數，看到結果。'],
             ['即時更新', '滑桿拖動後約 0.15 秒自動重算重畫，不必再按 RUN。', '互動流暢，容易觀察 Q、k 的影響。'],
             ['點圖選區塊', '用滑鼠點原圖就選取該 8x8 區塊，原圖上疊著區塊框。', '不必猜座標，直接看到該區塊的 DCT 係數與量化結果。'],
             ['狀態列', '顯示目前的 Q 或 k、bytes、壓縮比、PSNR、計算時間、使用的影像檔路徑與錯誤訊息。', '結果與錯誤原因一目了然。'],
             ['case-3 六格畫面', '原圖（疊區塊框）、重建圖、誤差圖（放大 N 倍）、量化前 DCT 係數熱圖、量化後整數係數、文字資訊（含 PIL JPEG 對照）。'
                                 '方法選 SVD 時，後三格換成奇異值衰減、累積能量與目前的 k、k 與儲存量的文字。',
              '把第 4~9 章的重點放進同一個畫面。'],
             ['品質掃描 Sweep', 'Q = %s 各跑一次（用 after() 分批執行，不卡畫面，狀態列顯示進度），畫 PSNR vs bpp 曲線：自己的 DCT、PIL JPEG、SVD（k 取成同位元率），並列出表格。'
                               % ', '.join(str(Q) for Q in qs),
              '一次看出整個率失真關係。'],
             ['圖放滿繪圖區並附工具列', '用 FigureCanvasTkAgg 放滿繪圖區，並附 NavigationToolbar2Tk（縮放、平移、存圖）。', '圖夠大，可以放大檢查細節與存檔。'],
             ['Doc3 Word 說明', '按下後重新計算所有數字並產生 HK3.docx，然後打開（本次計算約 %.1f 秒）；mkNOTE 是精簡的文字版說明。' % R['time'],
              '說明文件的數字永遠和程式一致。'],
             ['真實的壓縮數字', '顯示真實的位元組數（Huffman 位元數與 zlib 對照）、壓縮比、bpp，並附 PIL（libjpeg）的對照。', '取代模板只算「量化後零的比例」。'],
             ['跨平台開檔與開網頁', 'Doc1、Doc4 用標準庫 webbrowser 開預設瀏覽器；開檔案在 macOS 用參數列表呼叫 open、Windows 用 os.startfile、Linux 用 xdg-open。', 'Windows、macOS 都能用，路徑有中文或空白也沒問題。']],
            widths=[1.1, 3.6, 1.3], size=8.5,
            caption='表 10-3  GUI 相對於模板的改進。')


def HK3_sec10_step3(doc):

    # ---------------- 10.3 ----------------
    HK3_H(doc, '10.3 修掉的模板 bug', 2)
    HK3_P(doc, '改寫模板的過程中，一共找到並修掉 **15 個問題**。其中有些會讓程式直接當掉，有些會默默地存壞檔案或算出錯誤的數字：')
    bugs = [
        ['執行錯誤', 'HK3HOMEDIR 只在單獨執行時才定義；從主程式按 HK3 載入時，SAVE、Space、Doc2、Doc3、case-2 會出現 NameError。',
         '在檔案前面補上預設值，單獨執行與從主程式載入兩種啟動方式都能用。'],
        ['檔案與路徑', '找不到 HK3C.png 時整個程式當掉。',
         '依序找 HK3Space/、HK3HOMEDIR/、上層資料夾；都沒有就跳出檔案選擇視窗（用滑鼠選檔），狀態列說明原因。'],
        ['相依套件', '模板用到 scipy（DCT）、python-docx、PIL，卻沒有自動安裝，沒裝的電腦直接出錯。',
         'docx、PIL 加上 try/except ModuleNotFoundError 與 pip install 自動安裝；DCT 改用 numpy 自建正交矩陣，完全不需要 scipy。'],
        ['執行錯誤', 'cmdDoc3 用 exec(ssCont) 在函數的區域命名空間執行，docx 程式碼自己定義的函數彼此找不到。',
         '改成獨立命名空間 ns = dict(globals()) 再 exec(ssCont, ns)，加上 try/except；失敗跳訊息、成功更新狀態列。'],
        ['跨平台', 'Doc3 存檔時資料夾不存在會失敗；用 shell 字串開檔，路徑沒加引號，路徑有中文或空白就打不開。',
         '資料夾不存在先建立；macOS 以參數列表呼叫 open（不經過 shell 字串）、Windows 用 os.startfile、Linux 用 xdg-open。'],
        ['資料損毀', 'cmdHK3_SAVEB 沒有跳脫反斜線與雙引號，說明文字裡一有這些字元，存一次檔案就壞了。',
         '沿用作業二修好的版本（跳脫、end-1c、說明框不存在時提示），連存兩次內容完全相同。'],
        ['副作用', 'case-1 把 test_input.png 寫進 t2026fscSpace/，留下多餘的檔案。', '改用記憶體中的陣列，不寫檔。'],
        ['文字錯誤', 'LF_subWIN 的標題文字還是 Homework2。', '改成 Homework3。'],
        ['範例錯誤', 'case-2 去讀不存在的 input01.jpg；image3 = image2[0:129,0:129] 與註解的 128 不一致（多一列一行）。',
         '改讀 HK3C.png；裁切改成 128x128。'],
        ['使用者提示', 'Doc2 的 PDF 不存在時，按了沒有任何反應。', '跳出提示說明找不到檔案。'],
        ['跨平台', 'Doc1、Doc4 寫死用 Google Chrome 開網頁，沒裝 Chrome 的電腦打不開。', '改用標準庫 webbrowser，開預設瀏覽器。'],
        ['執行錯誤', 'cmdHK3_SpaceB 在資料夾不存在時崩潰；清除視窗時 del t2026fscListSpaceWIN 的變數名打錯。',
         '修正變數名稱，資料夾不存在時跳提示。'],
        ['介面', 'case-1、case-2 用 Canvas 套 Canvas，圖變得很小。', '圖直接放滿繪圖區並附工具列（FigureCanvasTkAgg + NavigationToolbar2Tk）。'],
        ['結果正確性', '模板的「壓縮率」只算量化後 0 的比例，不是真正的壓縮比。',
         '改成真實的位元組數（Huffman 位元數與 zlib）、壓縮比、bpp。'],
        ['介面', '控制元件與繪圖混在同一個區域，清畫面時會連按鈕一起被清掉；連按 RUN 時舊的計算沒有停止。',
         '拆成控制區與繪圖區，RUN、mkNOTE 只清繪圖區；連按 RUN 先停掉舊的計算。']]
    HK3_TBL(doc, ['#', '類別', '模板的問題', '修正'], [[i + 1] + b for i, b in enumerate(bugs)],
            widths=[0.3, 0.8, 2.45, 2.45], size=8.5, caption='表 10-4  修掉的 15 個模板問題。')
    cnt = {}
    for b in bugs:
        cnt[b[0]] = cnt.get(b[0], 0) + 1
    HK3_P(doc, '依性質分類：' + '、'.join('%s %d 項' % (k, v) for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])) +
               '。其中「相依套件」與「跨平台」的修正，讓程式在助教的電腦上不必手動安裝 python-docx、PIL，也不受作業系統與瀏覽器種類的限制。')


def HK3_sec10_step4(R, doc, Qf, qs, r):

    # ---------------- 10.4 ----------------
    HK3_H(doc, '10.4 程式架構', 2)
    HK3_P(doc, '整個程式的設計原則是：**壓縮核心只寫一份，GUI 與 Word 說明共用它**。因此畫面上看到的數字和 Word 裡的數字永遠一致，'
               '也不會有兩套實作互相矛盾。圖 10-2 是整體架構：核心只用 numpy，兩個前端（GUI、Word 說明）都呼叫同一批函數。')
    HK3_FIG(doc, HK3_sec10_arch(), width=6.0, dpi=130,
            caption='圖 10-2  程式架構。壓縮核心（numpy）被 GUI 與 Word 說明共用；所有程式碼都放在 HK3.txt 一個檔案裡。')
    HK3_TBL(doc, ['層', '函數', '作用'],
            [['壓縮核心（numpy）', 'HK3_rgb2ycc / HK3_ycc2rgb', 'RGB 與 YCbCr 的 3x3 矩陣轉換與反轉換'],
             ['', 'HK3_dct_matrix / HK3_dct_blocks / HK3_idct_blocks', '正交 DCT 矩陣 C，所有區塊一次做 C B C^T 與 C^T D C'],
             ['', 'HK3_qtable / HK3_quantize', '依 Q 縮放標準量化表；除以量化表後四捨五入'],
             ['', 'HK3_zigzag_order / HK3_rle / HK3_rle_decode', 'Zigzag 順序；DC 差值與 (run, value) 編碼及其逆運算'],
             ['', 'HK3_symbol_freq / HK3_huffman_lengths / HK3_symbol_bits / HK3_zlib_bytes / HK3_header_bytes',
              '統計符號次數、求 Huffman 碼長、計算位元數；zlib 對照；檔頭估計'],
             ['', 'HK3_dct_codec', '完整的編碼 + 解碼，回傳 bytes、壓縮比、bpp、PSNR 與重建影像'],
             ['', 'HK3_pil_jpeg', '用 PIL（libjpeg）做真的 JPEG 當對照'],
             ['', 'HK3_svd_prepare / HK3_svd_codec', '每個通道做 SVD；保留前 k 個奇異值的低秩近似與儲存量'],
             ['', 'HK3_psnr / HK3_error_map', 'MSE 與 PSNR；誤差圖'],
             ['影像與報告', 'HK3_find_image / HK3_load_image', '找檔與檔案選擇視窗；讀成 RGB 陣列'],
             ['', 'HK3_report', '算出 Word 說明需要的所有數字（字典 R）'],
             ['GUI', 'HK3()', '4 排控制區 + 繪圖區'],
             ['', 'cmdRUN / HK3_Case3 / HK3_Sweep', 'RUN；case-3 互動畫面（滑桿即時更新、點圖選區塊）；after() 分批的品質掃描'],
             ['', 'HK3_RUN_CASE1 / HK3_RUN_CASE2', 'case-1、case-2 示範'],
             ['', 'HK3_embed / HK3_status / HK3_open_file', '圖放滿繪圖區 + 工具列；狀態列；跨平台開檔'],
             ['說明', 'cmdHK3_NOTE / cmdDoc3 / cmdHK3_SAVEB / cmdHK3_SpaceB / cmdEditHK3', '文字版說明；產生 Word；存說明；列出資料夾；編輯 HK3.txt'],
             ['Word 產生', 'HK3_doc_fonts / HK3_H / HK3_P / HK3_BUL / HK3_FIG / HK3_EQ / HK3_TBL', '字型與排版輔助函數'],
             ['', 'HK3_docsec_01 ~ HK3_docsec_11 / HK3_build_doc', '十一個章節函數；依序組成整份 Word 並存檔']],
            widths=[0.95, 2.6, 2.45], size=8.5, caption='表 10-5  函數清單。')
    HK3_P(doc, '**按下 Doc3 之後發生的事**：cmdDoc3 抽出 Word 程式碼區塊並執行：先讀入影像，呼叫 HK3_report 算出字典 R（這次花了 %.1f 秒，包含 %d 個 Q 的 DCT-JPEG、PIL 對照與 SVD），'
               '再由 HK3_build_doc 依序呼叫十一個章節函數。章節函數只負責畫圖與排版，所有數字都從 R 取出，所以**每次按都會用最新的程式與影像重新計算**。'
               % (R['time'], len(qs)))

    # ---------------- 10.5 ----------------
    HK3_H(doc, '10.5 與作業規則的對應', 2)
    dB = max(abs(R['dct'][Q]['bytes'] - R['pil'][Q]['bytes']) / float(R['pil'][Q]['bytes']) for Q in qs)
    dP = max(abs(R['dct'][Q]['psnr'] - R['pil'][Q]['psnr']) for Q in qs)
    HK3_TBL(doc, ['規則', '程式怎麼做', '可以怎麼驗證'],
            [['只交一個 HK3.txt', '壓縮核心、GUI、Word 產生程式全部放在 HK3.txt 裡；Word 的程式碼放在 HK3.txt 的說明區塊，按 Doc3 時抽出來在獨立的命名空間執行。',
              '把 HK3.txt 單獨放進作業資料夾就能跑，不需要其他 .py 檔。'],
             ['自動安裝套件', 'python-docx、PIL 缺少時用 try/except ModuleNotFoundError 自動 pip install。',
              '在沒有裝這兩個套件的電腦上按 Doc3 或 RUN，程式會自己安裝。'],
             ['不用 scipy', 'DCT 用 numpy 自己建正交矩陣，所有區塊用矩陣乘法一次做完；SVD 用 numpy 的線性代數。',
              '實測 max|C C^T − I| = %.1e；與 PIL（libjpeg）比較，位元組最多差 %.2f %%，PSNR 最多差 %.3f dB（Q = %s）。'
              % (R['orth_err'], 100.0 * dB, dP, ', '.join(str(Q) for Q in qs))],
             ['全部用滑鼠操作', '所有功能都用按鈕、下拉選單、滑桿與點圖操作；找不到影像時跳出檔案選擇視窗，用滑鼠選檔。',
              '整個過程不需要在終端機或程式裡輸入任何東西。'],
             ['說明整個流程', 'Doc3 Word 說明（本文件）與 mkNOTE 文字說明；所有數字由程式當場算出，不是手打的。',
              '改變影像或參數後再按 Doc3，Word 內的數字會跟著改變。']],
            widths=[1.1, 2.9, 2.0], size=8.5, caption='表 10-6  作業規則與程式的對應。')

    # ---------------- 10.6 ----------------
    HK3_H(doc, '10.6 小結', 2)
    HK3_BUL(doc, '**影像壓縮**：從 RGB 到 YCbCr、子取樣、8x8 DCT、量化、Zigzag + RLE、Huffman，再倒著解碼，全部用 numpy 自己實作，'
                 '並與 PIL（libjpeg）對照；Q = %d 時壓縮比 %.2f 倍、PSNR %.2f dB。' % (Qf, r['ratio'], r['psnr']))
    HK3_BUL(doc, '**GUI 改進**：控制區與繪圖區拆分、下拉選單與滑桿、即時更新、點圖選區塊、狀態列、品質掃描，以及修掉 15 個模板問題。')
    HK3_BUL(doc, '**說明整個流程**：本文件從影像的基本概念一路講到 DCT 與 SVD 的比較，每一步都附公式、圖與實測數字。')


def HK3_docsec_10(doc, R):
    Qf, qs, r = HK3_sec10_step1(R, doc)
    HK3_sec10_step2(R, doc, qs)
    HK3_sec10_step3(doc)
    HK3_sec10_step4(R, doc, Qf, qs, r)

####################################################################
### 第 11 章：參考資料
####################################################################

def HK3_docsec_11(doc, R):
    HK3_H(doc, '11. 參考資料', 1)
    HK3_P(doc, '以下是本報告用到的資料。第一組是作業指定的教材，第二組是標準與論文，第三組是使用的軟體。'
               '表中最後一欄標出它主要支持本報告的哪些章節。')
    HK3_H(doc, '11.1 作業指定的教材', 2)
    HK3_TBL(doc, ['編號', '資料', '本報告用在'],
            [['[1]', 'Doc1：Understanding Linear Algebra 線上教材的 JPEG 一節。https://understandinglinearalgebra.org/sec-jpeg.html',
              '整體流程；第 3~7 章（用線性代數看色彩轉換、DCT、量化）'],
             ['[2]', 'Doc2：An_Introduction_to_Image_Compression-204.pdf（若放在 HK3Space 資料夾，GUI 的 Doc2 PDF 按鈕會打開它）。',
              '影像壓縮的背景閱讀'],
             ['[3]', 'Doc4：作業指定的教學影片。https://www.youtube.com/watch?v=Aq7YgjbVrPg', '整體流程的直覺（第 10 章）']],
            widths=[0.5, 3.9, 1.6], size=9, caption='表 11-1  作業指定的教材。')
    HK3_H(doc, '11.2 標準與論文', 2)
    HK3_TBL(doc, ['編號', '資料', '本報告用在'],
            [['[4]', 'ITU-T Recommendation T.81 (1992) | ISO/IEC 10918-1, Digital compression and coding of continuous-tone still images: '
                     'Requirements and guidelines（JPEG 標準；Annex K 的標準量化表與 Huffman 表）。', '第 5、6、7 章'],
             ['[5]', 'G. K. Wallace, The JPEG still picture compression standard, IEEE Transactions on Consumer Electronics, '
                     '38(1), xviii-xxxiv, 1992.', '第 10 章（整體流程）'],
             ['[6]', 'ITU-R Recommendation BT.601, Studio encoding parameters of digital television for standard 4:3 and wide-screen 16:9 aspect ratios'
                     '（Y、Cb、Cr 的係數）。', '第 3 章'],
             ['[7]', 'E. Hamilton, JPEG File Interchange Format, Version 1.02, 1992（JFIF；Cb、Cr 加 128 的慣例）。', '第 3 章'],
             ['[8]', 'N. Ahmed, T. Natarajan, K. R. Rao, Discrete cosine transform, IEEE Transactions on Computers, C-23(1), 90-93, 1974.',
              '第 4 章；第 9 章（DCT 與 KLT）'],
             ['[9]', 'D. A. Huffman, A method for the construction of minimum-redundancy codes, Proceedings of the IRE, 40(9), 1098-1101, 1952.', '第 6 章'],
             ['[10]', 'C. Eckart, G. Young, The approximation of one matrix by another of lower rank, Psychometrika, 1(3), 211-218, 1936.', '第 9 章'],
             ['[11]', 'G. Strang, Introduction to Linear Algebra, Wellesley-Cambridge Press（SVD、正交矩陣、特徵分解）。', '第 3、4、9 章'],
             ['[12]', 'Independent JPEG Group, libjpeg（品質係數 Q 縮放量化表的公式；與 PIL 的對照）。', '第 5、8 章']],
            widths=[0.5, 4.1, 1.4], size=9, caption='表 11-2  標準與論文。')
    HK3_H(doc, '11.3 使用的軟體', 2)
    HK3_TBL(doc, ['編號', '軟體', '用途'],
            [['[13]', 'Python 與 NumPy（C. R. Harris et al., Array programming with NumPy, Nature 585, 357-362, 2020）',
              '全部壓縮運算：矩陣乘法、numpy.linalg.svd；不使用 scipy'],
             ['[14]', 'Matplotlib（J. D. Hunter, Matplotlib: A 2D graphics environment, Computing in Science & Engineering 9(3), 90-95, 2007）',
              'GUI 與本報告的圖、公式（mathtext）'],
             ['[15]', 'Pillow（PIL）', '讀入 HK3C.png；以 libjpeg 做真的 JPEG 對照'],
             ['[16]', 'python-docx', '產生本 Word 檔'],
             ['[17]', 'Tkinter（Python 標準庫）', 'GUI']],
            widths=[0.5, 3.4, 2.1], size=9, caption='表 11-3  使用的軟體。')
    HK3_P(doc, '本報告所有的圖、表與數字，都是程式對 HK3C.png（%d x %d）當場算出來的，不是從別處複製。'
               '標準與論文的細節若與本報告的敘述有出入，以原文為準。' % (R['H'], R['W']), size=10)


####################################################################
### 組成整份 Word：依序呼叫 11 個章節函數
####################################################################
def HK3_build_doc(R):
    secs = [HK3_docsec_01, HK3_docsec_02, HK3_docsec_03, HK3_docsec_04, HK3_docsec_05, HK3_docsec_06,
            HK3_docsec_07, HK3_docsec_08, HK3_docsec_09, HK3_docsec_10, HK3_docsec_11]
    doc = Document()
    HK3_doc_fonts(doc)
    # 頁面：A4、四邊 2 公分（python-docx 預設是 Letter、左右邊界 3.2 公分，文字區太窄，圖會超出版面）
    page = doc.sections[0]
    page.page_width = Cm(21.0)
    page.page_height = Cm(29.7)
    page.left_margin = Cm(2.0)
    page.right_margin = Cm(2.0)
    page.top_margin = Cm(2.0)
    page.bottom_margin = Cm(2.0)
    for fn in secs:
        HK3_status('Doc3：寫入 ' + fn.__name__ + '（共 %d 章）' % len(secs))
        fn(doc, R)
    return doc
