"""HK3 Word 說明（Doc3）第 4~6 章。"""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from hk3_docbase import HK3_BUL, HK3_FIG, HK3_H, HK3_P, HK3_TBL, HK3_eq_fig, HK3_fig_png
from hk3_core import (
    HK3_QC,
    HK3_QY,
    HK3_ZZ,
    HK3_bitlen,
    HK3_fmt_int,
    HK3_header_bytes,
    HK3_huffman_lengths,
    HK3_pad,
    HK3_qtable,
    HK3_symbol_freq,
)

# ======================================================================
# 第 4~6 章：DCT、量化、Zigzag / RLE / 熵編碼
# 只用 numpy + matplotlib Figure；圖內文字一律 ASCII；數字全部取自 R 或 core 函數
# ======================================================================

HK3_SEC04_BLUE = '#2a78d6'
HK3_SEC04_ORANGE = '#eb6834'
HK3_SEC04_AQUA = '#1baf7a'
HK3_SEC04_INK = '#52514e'
HK3_SEC04_GRID = '#dcdcd8'

def HK3_sec04_num(v, nd=0):
    # 數字轉字串；避免出現 -0
    s = '%.*f' % (nd, float(v))
    try:
        if float(s) == 0.0:
            s = s.lstrip('-')
    except ValueError:
        return s
    return s

def HK3_sec04_eq(doc, lines, fontsize=16, dy=0.55, width=None, pt=13.0):
    # 算式圖：和 HK3_EQ 一樣用 mathtext 畫，但依圖片的實際寬度決定在 Word 裡的顯示寬度，
    # 讓算式字體約為 pt 點（HK3_EQ 固定放大到 6 吋寬，短算式會變成巨大的字）
    fig = HK3_eq_fig(lines, fontsize, dy)
    head = HK3_fig_png(fig, 200).getvalue()[16:20]
    wpx = int.from_bytes(head, 'big')
    w_in = min(6.3, max(0.8, wpx / 200.0 * pt / float(fontsize)))
    HK3_FIG(doc, fig, width=w_in, dpi=200)

def HK3_sec04_style(ax, grid=True, fs=7):
    # 圖表共用的低調樣式：細軸線、淡網格、小字
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    for sp in ('left', 'bottom'):
        ax.spines[sp].set_color('#8a8a86')
        ax.spines[sp].set_linewidth(0.7)
    ax.tick_params(labelsize=fs, length=2.5, width=0.6, colors=HK3_SEC04_INK, pad=2)
    if grid:
        ax.grid(True, color=HK3_SEC04_GRID, linewidth=0.5)
        ax.set_axisbelow(True)

def HK3_sec04_heat(ax, M, cvals=None, cmap='RdBu_r', vmin=None, vmax=None, **opt):
    nd, fs, tsize = opt.get('nd', 0), opt.get('fs', 6.5), opt.get('tsize', 8)
    zero_gray, title, labels = opt.get('zero_gray', False), opt.get('title'), opt.get('labels', True)
    # 8x8 熱圖並在每格標數字；cvals 是用來上色的值（可以和標示的數字不同，例如 sign-log）
    M = np.asarray(M, dtype=float)
    Cv = M if cvals is None else np.asarray(cvals, dtype=float)
    if vmax is None:
        vmax = float(np.abs(Cv).max())
        if vmax == 0:
            vmax = 1.0
    if vmin is None:
        vmin = -vmax
    im = ax.imshow(Cv, cmap=cmap, vmin=vmin, vmax=vmax, interpolation='nearest', aspect='equal')
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            rgba = im.cmap(im.norm(Cv[i, j]))
            lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
            col = 'white' if lum < 0.45 else 'black'
            if zero_gray and M[i, j] == 0:
                col = '#8f8f8f'
            ax.text(j, i, HK3_sec04_num(M[i, j], nd), ha='center', va='center', fontsize=fs, color=col)
    ax.set_xticks(range(M.shape[1]))
    ax.set_yticks(range(M.shape[0]))
    ax.set_xticks(np.arange(-0.5, M.shape[1], 1.0), minor=True)
    ax.set_yticks(np.arange(-0.5, M.shape[0], 1.0), minor=True)
    ax.grid(which='minor', color='white', linewidth=0.6)
    ax.tick_params(which='minor', length=0)
    ax.tick_params(which='major', labelsize=6, length=2, pad=1.5)
    for sp in ax.spines.values():
        sp.set_visible(False)
    if labels:
        ax.set_xlabel('v (horizontal frequency)', fontsize=6.5, labelpad=2)
        ax.set_ylabel('u (vertical frequency)', fontsize=6.5, labelpad=2)
    if title:
        ax.set_title(title, fontsize=tsize, pad=3)
    return im

def HK3_sec04_slog(M):
    # 帶正負號的對數：sign(x) * log(1 + |x|)，讓一個超大的 DC 不會把其他格子都壓成白色
    M = np.asarray(M, dtype=float)
    return np.sign(M) * np.log1p(np.abs(M))

def HK3_sec04_mosaic(C, s=6, gap=4):
    # 64 張 2D 基底影像 E_uv = c_u c_v^T 拼成一張大圖（每張各自除以自己的最大絕對值，黑=負、白=正）
    tile = 8 * s
    N = 8 * tile + 7 * gap
    img = np.empty((N, N, 3))
    img[:, :, :] = np.array([0.66, 0.73, 0.86])
    for u in range(8):
        for v in range(8):
            b = np.outer(C[u], C[v])
            b = b / np.abs(b).max()
            g = (np.kron(b, np.ones((s, s))) + 1.0) / 2.0
            r0 = u * (tile + gap)
            c0 = v * (tile + gap)
            img[r0:r0 + tile, c0:c0 + tile, :] = g[:, :, None]
    return img, tile, gap

def HK3_sec04_partial(C, D, K):
    # 只保留 zigzag 順序前 K 個（最低頻的 K 個）係數後做反變換
    DK = np.zeros(64)
    idx = HK3_ZZ[:K]
    DK[idx] = np.asarray(D, dtype=float).reshape(64)[idx]
    return C.T @ DK.reshape(8, 8) @ C

def HK3_sec04_fig_basis1d(C):
    fig = Figure(figsize=(7.0, 3.4))
    xs = np.linspace(-0.5, 7.5, 240)
    n = np.arange(8)
    for k in range(8):
        ax = fig.add_subplot(2, 4, k + 1)
        a = np.sqrt(1.0 / 8.0) if k == 0 else np.sqrt(2.0 / 8.0)
        ax.plot(xs, a * np.cos((2 * xs + 1) * k * np.pi / 16.0), color='#a9c7ee', linewidth=1.0)
        ax.vlines(n, 0, C[k], color=HK3_SEC04_BLUE, linewidth=1.1)
        ax.plot(n, C[k], 'o', markersize=3.4, color=HK3_SEC04_BLUE)
        ax.axhline(0, color='#8a8a86', linewidth=0.5)
        ax.set_ylim(-0.62, 0.62)
        ax.set_xlim(-0.7, 7.7)
        ax.set_xticks([0, 2, 4, 6])
        ax.set_yticks([-0.5, 0, 0.5])
        ax.set_title('k=%d (DC)' % k if k == 0 else 'k=%d' % k, fontsize=8, color='#222222', pad=3)
        HK3_sec04_style(ax, grid=False, fs=6.5)
        if k >= 4:
            ax.set_xlabel('sample n', fontsize=6.5, labelpad=1)
    fig.tight_layout(h_pad=1.0, w_pad=0.8)
    return fig

def HK3_sec04_fig_block(R, blk):
    Yc = R['ycc'][:, :, 0]
    H, W = Yc.shape
    by, bx = blk['by'], blk['bx']
    r0 = int(min(max(8 * by - 16, 0), max(H - 40, 0)))
    c0 = int(min(max(8 * bx - 16, 0), max(W - 40, 0)))
    crop = Yc[r0:r0 + 40, c0:c0 + 40]
    fig = Figure(figsize=(7.6, 2.95))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.85, 1.0, 1.0], wspace=0.28)
    ax0 = fig.add_subplot(gs[0, 0])
    ax0.imshow(crop, cmap='gray', vmin=0, vmax=255, interpolation='nearest')
    ax0.add_patch(Rectangle((8 * bx - c0 - 0.5, 8 * by - r0 - 0.5), 8, 8, fill=False,
                            edgecolor=HK3_SEC04_ORANGE, linewidth=1.4))
    ax0.set_xticks([])
    ax0.set_yticks([])
    ax0.set_title('Y channel, 40x40 crop', fontsize=8, pad=3)
    ax0.set_xlabel('orange box = the 8x8 block', fontsize=6.5, labelpad=2)
    ax1 = fig.add_subplot(gs[0, 1])
    HK3_sec04_heat(ax1, blk['B'], cmap='gray', vmin=-128, vmax=127, nd=0, fs=6.5,
                   title='Block B (Y - 128)', labels=False)
    ax1.set_xlabel('pixel column j', fontsize=6.5, labelpad=2)
    ax1.set_ylabel('pixel row i', fontsize=6.5, labelpad=2)
    ax2 = fig.add_subplot(gs[0, 2])
    HK3_sec04_heat(ax2, blk['D'], cvals=HK3_sec04_slog(blk['D']), cmap='RdBu_r', nd=0, fs=6.5,
                   title='Coefficients D = C B C^T')
    return fig

def HK3_sec04_fig_partial(C, blk, Ks):
    B = np.asarray(blk['B'], dtype=float)
    D = np.asarray(blk['D'], dtype=float)
    fig = Figure(figsize=(7.4, 1.95))
    n = len(Ks) + 1
    ax = fig.add_subplot(1, n, 1)
    ax.imshow(B, cmap='gray', vmin=-128, vmax=127, interpolation='nearest')
    ax.set_title('original', fontsize=7.5, pad=3)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel('RMSE 0', fontsize=6.5, labelpad=2)
    rm = []
    for i, K in enumerate(Ks):
        rec = HK3_sec04_partial(C, D, K)
        r = float(np.sqrt(np.mean((rec - B) ** 2)))
        rm.append(r)
        ax = fig.add_subplot(1, n, i + 2)
        ax.imshow(rec, cmap='gray', vmin=-128, vmax=127, interpolation='nearest')
        ax.set_title('K=%d' % K, fontsize=7.5, pad=3)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel('RMSE %.1f' % r, fontsize=6.5, labelpad=2)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.82, bottom=0.2, wspace=0.12)
    return fig, rm

def HK3_sec04_fig_energy(R, Ks):
    e = np.asarray(R['energy_cum'], dtype=float)
    M = np.asarray(R['mean_abs_D'], dtype=float)
    fig = Figure(figsize=(7.4, 3.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.0], wspace=0.28)
    ax = fig.add_subplot(gs[0, 0])
    x = np.arange(1, 65)
    ax.plot(x, e * 100.0, color=HK3_SEC04_BLUE, linewidth=1.6, label='DCT (zigzag order)')
    ax.plot(x, x / 64.0 * 100.0, color='#8a8a86', linewidth=1.0, linestyle='--', label='evenly spread (no compaction)')
    for K in Ks:
        ax.plot([K], [e[K - 1] * 100.0], 'o', markersize=4, color=HK3_SEC04_BLUE, markeredgecolor='white', markeredgewidth=0.8)
    ax.annotate('K=1: %.1f%%' % (e[0] * 100.0), xy=(1, e[0] * 100.0), xytext=(7, e[0] * 100.0 - 14),
                fontsize=7, color=HK3_SEC04_INK, arrowprops=dict(arrowstyle='-', color='#8a8a86', linewidth=0.6))
    ax.annotate('K=10: %.1f%%' % (e[9] * 100.0), xy=(10, e[9] * 100.0), xytext=(18, e[9] * 100.0 - 17),
                fontsize=7, color=HK3_SEC04_INK, arrowprops=dict(arrowstyle='-', color='#8a8a86', linewidth=0.6))
    ax.set_xlim(0, 65)
    ax.set_ylim(0, 102)
    ax.set_xlabel('number of coefficients kept K (lowest first)', fontsize=7)
    ax.set_ylabel('cumulative energy (%)', fontsize=7)
    ax.set_title('Energy compaction (all Y blocks)', fontsize=8, pad=4)
    ax.legend(loc='lower right', fontsize=6.5, frameon=False)
    HK3_sec04_style(ax)
    ax2 = fig.add_subplot(gs[0, 1])
    lg = np.log10(M)
    HK3_sec04_heat(ax2, M, cvals=lg, cmap='viridis', vmin=float(lg.min()), vmax=float(lg.max()), nd=0, fs=6.2,
                   title='Mean |D| over all Y blocks')
    return fig

def HK3_sec04_fig_dft(C):
    x = np.arange(8, dtype=float) * 10.0
    d = C @ x
    X = np.fft.fft(x) / np.sqrt(8.0)
    E = float((x ** 2).sum())
    e_dct = float((d[:3] ** 2).sum() / E)
    e_dft = float((np.abs(X[[0, 1, 7]]) ** 2).sum() / E)
    fig = Figure(figsize=(7.4, 2.6))
    n = np.arange(-8, 16)
    xp = x[n % 8]
    m = n % 16
    xs = np.where(m < 8, x[np.minimum(m, 7)], x[np.clip(15 - m, 0, 7)])
    mid = (n >= 0) & (n <= 7)
    ax = fig.add_subplot(1, 3, 1)
    ax.plot(n, xp, '-', color='#b9b9b4', linewidth=1.0)
    ax.plot(n, xp, 'o', markersize=3, color='#b9b9b4')
    ax.plot(n[mid], xp[mid], 'o-', markersize=3.5, linewidth=1.4, color=HK3_SEC04_BLUE)
    for j in (-1, 7):
        ax.annotate('', xy=(j + 0.5, 8), xytext=(j + 0.5, 68), arrowprops=dict(arrowstyle='<->', color=HK3_SEC04_ORANGE, linewidth=0.9))
    ax.set_title('Periodic extension (DFT)', fontsize=8, pad=4)
    ax.set_xlabel('sample n (orange = jump)', fontsize=7)
    HK3_sec04_style(ax, fs=6.5)
    ax = fig.add_subplot(1, 3, 2)
    ax.plot(n, xs, '-', color='#b9b9b4', linewidth=1.0)
    ax.plot(n, xs, 'o', markersize=3, color='#b9b9b4')
    ax.plot(n[mid], xs[mid], 'o-', markersize=3.5, linewidth=1.4, color=HK3_SEC04_BLUE)
    ax.set_title('Mirror extension (DCT)', fontsize=8, pad=4)
    ax.set_xlabel('sample n (no jump)', fontsize=7)
    HK3_sec04_style(ax, fs=6.5)
    ax = fig.add_subplot(1, 3, 3)
    k = np.arange(8)
    ax.bar(k - 0.2, np.abs(d), width=0.38, color=HK3_SEC04_BLUE, label='DCT |D_k|')
    ax.bar(k + 0.2, np.abs(X), width=0.38, color=HK3_SEC04_ORANGE, label='DFT |X_k|')
    ax.set_xticks(k)
    ax.set_xlabel('frequency index k', fontsize=7)
    ax.set_title('Coefficient magnitude', fontsize=8, pad=4)
    ax.legend(fontsize=6.5, frameon=False)
    HK3_sec04_style(ax, fs=6.5)
    fig.tight_layout(w_pad=1.2)
    return fig, e_dct, e_dft


def HK3_sec04_step1(doc, R, state):
    HK3_H(doc, '4. 離散餘弦轉換 DCT', 1)
    C = np.asarray(R['C'], dtype=float)
    blk = R['block']
    Dy = R['Dy']
    nby, nbx = int(Dy.shape[0]), int(Dy.shape[1])
    nY = nby * nbx
    cs = R['cb_sub'].shape
    nC = ((cs[0] + 7) // 8) * ((cs[1] + 7) // 8)
    nblk = nY + 2 * nC
    by, bx = blk['by'], blk['bx']
    B = np.asarray(blk['B'], dtype=float)
    D = np.asarray(blk['D'], dtype=float)
    e = np.asarray(R['energy_cum'], dtype=float)
    Mabs = np.asarray(R['mean_abs_D'], dtype=float)
    cnt = {'f': 0, 't': 0}

    def FC(s):
        cnt['f'] += 1
        return '圖 4-%d　%s' % (cnt['f'], s)

    def TC(s):
        cnt['t'] += 1
        return '表 4-%d　%s' % (cnt['t'], s)

    HK3_P(doc, '流程位置：RGB → YCbCr → 4:2:0 子取樣 → 8×8 **DCT** → 量化 → Zigzag / RLE → Huffman → 位元組', size=10, italic=True, color=(90, 90, 90))
    HK3_P(doc, '前一章把影像拆成亮度 Y 與兩個色度 Cb、Cr。從這一章開始，對 **每個通道各自** 做同一件事：切成 8×8 的小區塊，'
              '把區塊裡的 64 個像素值換成 64 個「頻率係數」。')
    HK3_P(doc, '**直覺**：一小塊影像通常很平滑，只有一個大致的亮度，加上少數緩慢的明暗變化。如果改用「由慢到快的一組波形」去描述它，'
              '只需要少數幾個大係數，其餘係數都很小。係數愈多接近 0，後面的量化與熵編碼就愈能省位元。')
    HK3_P(doc, '要先記住一件事：**DCT 本身完全可逆、不丟任何資訊**（它只是換一組座標，見 4.3 的正交矩陣）；真正丟資訊的是第 5 章的量化。')

    # ------------------------------------------------------------------
    HK3_H(doc, '4.1 為什麼要轉換，為什麼用 8×8 區塊', 2)
    HK3_BUL(doc, '**像素之間高度相關（空間冗餘）**：相鄰像素常常很接近，直接存每個像素值很浪費。轉成頻率後，這種相關性被「集中」到少數低頻係數裡。')
    HK3_BUL(doc, '**切成小區塊，是因為影像是局部的**：不同位置的內容差很多（平滑色塊、毛髮、邊緣）。整張圖一次轉換，某處的細節會污染整個頻譜；'
                 '每個 8×8 區塊各自轉換，平滑的區塊可以只剩一兩個係數，有細節的區塊才多留一些。')
    HK3_BUL(doc, '**計算量小**：一個 8×8 區塊只要兩次 8×8 矩陣乘法（C·B 與 (C·B)·C^T，每次 8×8×8 = 512 次乘法）。'
                 '本圖 Y 通道有 %d × %d = %s 個區塊，4:2:0 的兩個色度通道各 %s 個區塊，合計 %s 個區塊、約 %s 次乘法；各區塊互不相干，也容易平行。'
            % (nby, nbx, HK3_fmt_int(nY), HK3_fmt_int(nC), HK3_fmt_int(nblk), HK3_fmt_int(nblk * 1024)))
    HK3_BUL(doc, '**代價**：每個區塊各自量化，區塊邊界不保證連續；Q 很小時會看到一格一格的 **區塊效應（blocking artifact）**，第 8 章的放大圖可以看到。')
    HK3_BUL(doc, '8 是歷史上的折衷：區塊太小（例如 2×2）集中不了能量，區塊太大（例如 32×32）運算變貴，而且更容易同時含有平滑區與邊緣，失去局部性。')

    # ------------------------------------------------------------------
    HK3_H(doc, '4.2 一維 DCT：把 8 個樣本寫成 8 個餘弦波的加權和', 2)
    HK3_P(doc, '先看一維。一列有 8 個樣本 x_0 … x_7。DCT 用 8 個固定的餘弦波當「積木」：k = 0 是常數，稱為 **直流（DC）**；'
              'k = 1 在區塊內走半個波長；k 愈大振盪愈快，k = 7 幾乎每個樣本都正負交替。積木的取樣位置是 **像素的中心** n + 1/2，'
              '所以餘弦裡面是 (2n+1)。第 k 個係數就是「訊號 x 和第 k 個積木有多像」：')
    HK3_sec04_eq(doc, ['$X_k = a_k @sum_{n=0}^{7} x_n @cos@left(@frac{(2n+1)k@pi}{16}@right), @quad k=0,1,@ldots,7$',
                 '$a_0 = @sqrt{@frac{1}{8}}, @quad a_k = @sqrt{@frac{2}{8}} = @frac{1}{2} @quad (k@geq 1)$'], fontsize=15, dy=0.68)
    HK3_P(doc, 'a_k 是正規化常數，讓每個積木（8 維向量）的長度剛好是 1。下圖的點是實際的 8 個取樣值，淡藍線是對應的連續餘弦波。')
    HK3_FIG(doc, HK3_sec04_fig_basis1d(C), width=6.2,
            caption=FC('一維 DCT 的 8 個基底（矩陣 C 的 8 個列）：k 愈大，8 個樣本內振盪愈快'))
    state.update(B=B, C=C, D=D, Dy=Dy)
    state.update(FC=FC, Mabs=Mabs, TC=TC, blk=blk)
    state.update(bx=bx, by=by, e=e)


def HK3_sec04_step2(doc, R, state):
    B, C, D, FC = state['B'], state['C'], state['D'], state['FC']
    TC = state['TC']

    # ------------------------------------------------------------------
    HK3_H(doc, '4.3 矩陣 C 與二維 DCT：D = C B C^T', 2)
    HK3_P(doc, '把 8 個基底排成 8×8 矩陣 C，**第 k 列就是第 k 個基底**，即 C[k, n] = a_k cos((2n+1)kπ/16)。一維 DCT 就是矩陣乘向量 X = C x。下表是本專案實際使用的 C（取自程式的矩陣，3 位小數）：')
    rows = []
    for k in range(8):
        rows.append(['k=%d' % k] + ['%.3f' % C[k, n] for n in range(8)])
    HK3_TBL(doc, ['', 'n=0', 'n=1', 'n=2', 'n=3', 'n=4', 'n=5', 'n=6', 'n=7'], rows,
            widths=[0.55] + [0.62] * 8, size=8.5, caption=TC('DCT 矩陣 C（第 0 列全部相等，其餘各列正負交替愈來愈快）'))
    HK3_P(doc, '二維影像要做兩次一維：先對區塊的每一 **行** 做（C·B），再對每一 **列** 做（右乘 C^T）。因為二維基底是兩個一維基底的乘積（可分離），'
              '一個 8×8 區塊只要：')
    HK3_sec04_eq(doc, ['$D = C @, B @, C^{@mathrm{T}}$   (forward)', '$B = C^{@mathrm{T}} @, D @, C$   (inverse)'], fontsize=17, dy=0.6)
    HK3_P(doc, '**線性代數詮釋**：令 c_u 為 C 的第 u 列（當成直行向量），定義 64 張「基底影像」E_uv = c_u c_v^T（一個直行乘一個橫列的外積，是 8×8 矩陣）。'
              '則 D 的每個元素 D_uv 是 B 與 E_uv 的內積，而 B 就是這 64 張基底影像用 D 當權重的加權和：')
    HK3_sec04_eq(doc, ['$D_{uv} = @sum_{i,j=0}^{7} C_{ui} B_{ij} C_{vj}$',
                 '$B = @sum_{u,v=0}^{7} D_{uv} @, E_{uv}, @quad E_{uv} = c_u c_v^{@mathrm{T}}$'], fontsize=15, dy=0.68)
    HK3_P(doc, '**C 是正交矩陣**：C 的 8 列兩兩垂直、長度為 1，所以 C C^T = I，反矩陣就是轉置。好處有三個：'
              '(1) 反變換不必解方程式或求反矩陣，只要乘上 C^T；(2) 數值穩定；(3) 長度與能量不變（4.7 的 Parseval）。')
    HK3_sec04_eq(doc, ['$c_u^{@mathrm{T}} c_v = @delta_{uv}$,  $C C^{@mathrm{T}} = I$,  $C^{-1} = C^{@mathrm{T}}$'], fontsize=16, dy=0.6)
    HK3_P(doc, '實測：max |C C^T − I| = %.2e，是浮點數捨入誤差的等級，也就是正交性確實成立。' % R['orth_err'])
    mB = float(B.mean())
    HK3_P(doc, '**先減 128**：DCT 之前把 Y 減 128（0~255 變成 −128~127），讓平均值靠近 0；否則 D[0,0] 會很大而且永遠為正。'
              '另外，**D[0,0] 就是區塊平均**：C 的第 0 列每個元素都是 1/√8，所以 D[0,0] = (1/8)·ΣB = 8 × 區塊平均值。'
              '下面 4.5 的範例區塊平均是 %.2f，8 × 平均 = %.2f，與 D[0,0] = %.2f 相符。' % (mB, 8 * mB, D[0, 0]))

    # ------------------------------------------------------------------
    HK3_H(doc, '4.4 64 張二維基底影像', 2)
    img, tile, gap = HK3_sec04_mosaic(C)
    fig = Figure(figsize=(5.2, 5.3))
    ax = fig.add_subplot(1, 1, 1)
    ax.imshow(img, interpolation='nearest')
    pos = [u * (tile + gap) + tile / 2.0 for u in range(8)]
    ax.set_xticks(pos)
    ax.set_yticks(pos)
    ax.set_xticklabels([str(u) for u in range(8)])
    ax.set_yticklabels([str(u) for u in range(8)])
    ax.tick_params(labelsize=8, length=2.5, pad=2)
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position('top')
    ax.set_xlabel('v : horizontal frequency (0..7)', fontsize=8, labelpad=4)
    ax.set_ylabel('u : vertical frequency (0..7)', fontsize=8, labelpad=4)
    for sp in ax.spines.values():
        sp.set_visible(False)
    HK3_FIG(doc, fig, width=4.6, caption=FC('二維 DCT 的 64 張基底影像（白 = 正、黑 = 負；每格 8×8 像素）。左上角是全白的 DC，往右是愈來愈密的直條紋，往下是愈來愈密的橫條紋，斜向是棋盤格'))
    HK3_P(doc, '**怎麼讀這張圖**：把 D 想成「配方」。任何 8×8 區塊都等於這 64 張圖的加權和，D[u,v] 就是第 (u,v) 張圖的權重。'
              '平滑漸層的區塊，配方裡主要只有左上角的 D[0,0]、D[0,1]、D[1,0] 有明顯的值；細密的條紋、毛髮與邊緣，會在右下角（高頻）產生係數。')
    state.update(mB=mB, rows=rows)


def HK3_sec04_step3(doc, R, state):
    C, D, FC, Mabs = state['C'], state['D'], state['FC'], state['Mabs']
    TC, blk, bx, by = state['TC'], state['blk'], state['bx'], state['by']
    e, mB, rows = state['e'], state['mB'], state['rows']

    # ------------------------------------------------------------------
    HK3_H(doc, '4.5 一個實際區塊：像素與 DCT 係數', 2)
    HK3_P(doc, '取亮度通道第 %d 列、第 %d 行的區塊（像素列 %d~%d、行 %d~%d；這就是 GUI 區塊滑桿的預設位置），先減 128 得到 B，再算 D = C B C^T。下圖左邊是它在原圖的位置（橘框），中間是 B 的 64 個數值，右邊是 D 的 64 個係數；'
              'D 的顏色用「正負號 × log」上色，才不會被絕對值最大的 D[0,0] 壓得其他格子全白，格內數字是四捨五入的實際值。'
          % (by, bx, 8 * by, 8 * by + 7, 8 * bx, 8 * bx + 7))
    HK3_FIG(doc, HK3_sec04_fig_block(R, blk), width=6.3,
            caption=FC('範例區塊（Q 無關，量化前）：位置、像素值 B 與 DCT 係數 D（紅 = 正、藍 = 負）'))
    ac = [(abs(D[u, v]), u, v) for u in range(8) for v in range(8) if (u, v) != (0, 0)]
    ac.sort(reverse=True)
    top3 = '、'.join(['D[%d,%d] = %.1f' % (u, v, D[u, v]) for _, u, v in ac[:3]])
    hi = float((D[4:, 4:] ** 2).sum())
    acE = float((D ** 2).sum() - D[0, 0] ** 2)
    HK3_P(doc, '**怎麼讀**：D[0,0] = %.1f，區塊平均亮度約 %.0f（%.1f + 128），是整個 D 裡絕對值最大的數。除了 DC 以外，絕對值最大的三個係數是 %s，'
              '（D[u,v] 的 u 是垂直頻率、v 是水平頻率：D[0,1] 代表左右方向的明暗變化，D[1,0] 代表上下方向。）右下角 u, v 都 ≥ 4 的 16 個高頻係數合計只占 AC 能量的 %.1f%%。'
          % (D[0, 0], mB + 128.0, mB, top3, 100.0 * hi / acE))
    Ks = [1, 3, 6, 10, 21, 64]
    figp, rm = HK3_sec04_fig_partial(C, blk, Ks)
    HK3_P(doc, '下面做一個小實驗：只保留最低頻的 K 個係數（頻率由低到高的排序方式見第 6 章的 zigzag），其餘設成 0，再用 B = C^T D C 反變換。'
              'K 只要 %d，RMSE 就從 %.1f（只剩平均值）降到 %.1f；K = 64 時等於完整還原，RMSE 只剩浮點誤差 %.1e。'
          % (Ks[3], rm[0], rm[3], rm[-1]))
    HK3_FIG(doc, figp, width=6.3, caption=FC('只用最低頻的 K 個係數重建範例區塊（灰階為 B 的值，RMSE 為與原區塊的方均根誤差）'))

    # ------------------------------------------------------------------
    HK3_H(doc, '4.6 能量集中在低頻', 2)
    HK3_P(doc, '定義「能量」為係數的平方和。對整張圖所有 Y 區塊，把 64 個係數依 zigzag 順序（低頻在前）累加能量，就得到下面的累積曲線。'
              '如果能量平均分散在 64 個係數，曲線會是一條對角線（虛線）；DCT 的曲線明顯高於對角線，代表 **少數低頻係數就裝了大部分能量**。')
    Kt = [1, 3, 6, 10, 15, 21, 28, 36, 45, 64]
    rows = [[str(K), '%.1f%%' % (100.0 * e[K - 1]), '%.1f%%' % (100.0 * max(0.0, 1.0 - e[K - 1]))] for K in Kt]
    HK3_TBL(doc, ['前 K 個係數', '累積能量比例', '剩下的比例'], rows, widths=[1.3, 1.5, 1.5], size=9,
            caption=TC('全圖亮度區塊的累積能量（energy_cum）'))
    HK3_FIG(doc, HK3_sec04_fig_energy(R, [1, 3, 6, 10, 21, 36]), width=6.3,
            caption=FC('左：累積能量比例（點對應上表）。右：每個頻率位置在全圖所有區塊的平均絕對值 |D|（顏色為對數尺度）'))
    HK3_P(doc, '**實測**：DC 一個係數就占 %.1f%% 的能量，前 10 個占 %.1f%%，前 28 個占 %.1f%%。但要注意：這張狒狒圖毛髮很多、色塊邊緣很多，'
              '剩下 54 個係數仍然有 %.1f%% 的能量，右圖也顯示最高頻位置的平均 |D| 仍有 %.1f（DC 為 %.1f）。'
              '所以「集中」是相對的：DCT 把能量從平均分散變成偏向左上角，量化才有機會把右下角大量歸零；但這張圖的高頻細節本來就多，'
              '這也是第 8 章 PSNR 只有 %.1f~%.1f dB（4:2:0，Q = %d~%d）的原因之一。'
          % (100.0 * e[0], 100.0 * e[9], 100.0 * e[27], 100.0 * (1.0 - e[9]), Mabs[7, 7], Mabs[0, 0],
             min(R['dct'][q_]['psnr'] for q_ in R['sweep_Qs']), max(R['dct'][q_]['psnr'] for q_ in R['sweep_Qs']),
             min(R['sweep_Qs']), max(R['sweep_Qs'])))


def HK3_sec04_step4(doc, R, state):
    B, C, D, Dy = state['B'], state['C'], state['D'], state['Dy']
    FC, blk = state['FC'], state['blk']

    # ------------------------------------------------------------------
    HK3_H(doc, '4.7 正交變換保持能量：Parseval', 2)
    HK3_P(doc, '因為 C 是正交矩陣，DCT 只是把 64 維空間轉了一個角度，**向量長度不變**。寫成算式（F 代表矩陣所有元素平方和再開根號，即 Frobenius 範數）：')
    HK3_sec04_eq(doc, ['$@sum_{i,j} B_{ij}^2 = @sum_{u,v} D_{uv}^2$',
                 '$@Vert D @Vert_F^2 = @mathrm{tr}(D D^{@mathrm{T}}) = @mathrm{tr}(C B C^{@mathrm{T}} C B^{@mathrm{T}} C^{@mathrm{T}}) = @mathrm{tr}(C B B^{@mathrm{T}} C^{@mathrm{T}})$',
                 '$@quad = @mathrm{tr}(B B^{@mathrm{T}} C^{@mathrm{T}} C) = @mathrm{tr}(B B^{@mathrm{T}}) = @Vert B @Vert_F^2$'],
          fontsize=13, dy=0.62, width=6.3)
    HK3_P(doc, '其中 tr 是矩陣的跡（對角線元素相加），推導只用到 tr(XY) = tr(YX) 與 C^T C = I。')
    sB = float((B ** 2).sum())
    sD = float((D ** 2).sum())
    Ypad = HK3_pad(R['ycc'][:, :, 0], 8, 8) - 128.0
    eP = float((Ypad ** 2).sum())
    eD = float((Dy ** 2).sum())
    HK3_P(doc, '實測：範例區塊 ΣB² = %.2f、ΣD² = %.2f（相對差 %.1e）；整個 Y 通道 ΣB² = %s、ΣD² = %s（相對差 %.1e）。'
          % (sB, sD, abs(sB - sD) / sB, HK3_fmt_int(eP), HK3_fmt_int(eD), abs(eP - eD) / eP))
    sq = float(((D - blk['q'] * blk['table']) ** 2).sum())
    sp_ = float(((B - np.asarray(blk['recon'], dtype=float)) ** 2).sum())
    HK3_P(doc, '這個性質有兩個實用的意義：(1) 「能量集中」是有意義的量，不會因為換座標而憑空增減；'
              '(2) **係數域的誤差等於像素域的誤差**。量化會讓係數從 D 變成 D′，在像素域造成的總平方誤差正好等於係數誤差的平方和（尚未計入最後四捨五入到整數與截斷到 0~255）。'
              '以範例區塊（Q=50）驗證：係數誤差平方和 = %.2f，像素誤差平方和 = %.2f。' % (sq, sp_))

    # ------------------------------------------------------------------
    HK3_H(doc, '4.8 DCT 相對於 DFT 的好處', 2)
    HK3_P(doc, '傅立葉轉換（DFT）也能做頻率分析，為什麼影像壓縮選 DCT？')
    HK3_BUL(doc, '**實數**：DFT 的係數是複數（每個頻率有振幅與相位）。實數輸入的 DFT 雖然有共軛對稱，總自由度仍是 8 個實數，但要處理複數與相位；'
                 'DCT 的係數全是實數，8 個樣本對應 8 個實數係數，不需要另外處理相位。')
    HK3_BUL(doc, '**邊界不連續較小**：DFT 隱含假設區塊「週期性重複」，若區塊左右兩端數值差很多（例如漸層），接起來會有一個跳躍，跳躍需要很多高頻成分去表示，能量就散開了。'
                 'DCT 等價於先把 8 個樣本 **鏡射** 成 16 個（x_0 … x_7, x_7 … x_0）再做傅立葉（並有半個樣本的位移），接縫處連續，所以能量更集中在低頻。')
    figd, e_dct, e_dft = HK3_sec04_fig_dft(C)
    HK3_P(doc, '下圖用一個最簡單的漸層（8 個樣本 0, 10, …, 70）示範：DFT 的週期延伸在接縫有大跳躍，DCT 的鏡射延伸沒有。'
              '結果最低頻的 3 個實數自由度（DCT 的 k = 0, 1, 2；DFT 的頻率 0 與 ±1）所含的能量，DCT 有 %.1f%%，DFT 只有 %.1f%%。'
          % (100.0 * e_dct, 100.0 * e_dft))
    HK3_FIG(doc, figd, width=6.3, caption=FC('漸層訊號：週期延伸（DFT）與鏡射延伸（DCT）；右圖為兩種轉換的係數絕對值'))
    HK3_BUL(doc, '**計算**：8×8 很小，直接用兩次矩陣乘法（本專案的做法）就夠快；DCT 和 DFT 一樣也有類似 FFT 的快速演算法，在硬體或大區塊時才需要。')
    HK3_P(doc, '**小結**：DCT 是一個可逆、保能量、實數的正交變換，把每個 8×8 區塊變成「一個平均值 + 63 個由慢到快的變化量」。'
              '下一章要處理的就是：這 64 個實數係數太精細了，用量化把它們變成整數，並讓大量係數歸零。')


def HK3_docsec_04(doc, R):
    state = {}
    HK3_sec04_step1(doc, R, state)
    HK3_sec04_step2(doc, R, state)
    HK3_sec04_step3(doc, R, state)
    HK3_sec04_step4(doc, R, state)


# ======================================================================
# 第 5 章 量化
# ======================================================================

def HK3_sec05_nz_by_channel(d):
    # 每個通道（Y, Cb, Cr）量化後非零係數的比例：AC 非零個數 = counts 總和；DC 非零由差值累加還原
    out = []
    for r in d['rles']:
        dc = np.cumsum(r['dcdiff'].astype(np.int64))
        nz = int(r['counts'].astype(np.int64).sum()) + int((dc != 0).sum())
        tot = int(r['nb']) * 64
        out.append((nz, tot))
    return out

def HK3_sec05_fig_tables(R):
    Qs = R['view_Qs']
    fig = Figure(figsize=(6.6, 6.6))
    for i, Q in enumerate(Qs[:4]):
        ax = fig.add_subplot(2, 2, i + 1)
        T = HK3_qtable(HK3_QY, Q)
        HK3_sec04_heat(ax, T, cvals=np.log10(T), cmap='YlOrRd', vmin=0.0, vmax=float(np.log10(255.0)), nd=0, fs=6.5,
                       title='Luminance step table T at Q=%d' % Q, labels=False)
    fig.subplots_adjust(hspace=0.22, wspace=0.12)
    return fig

def HK3_sec05_fig_block(blk):
    D = np.asarray(blk['D'], dtype=float)
    T = np.asarray(blk['table'], dtype=float)
    q = np.asarray(blk['q'])
    Dh = q * T
    fig = Figure(figsize=(6.8, 6.9))
    ax = fig.add_subplot(2, 2, 1)
    HK3_sec04_heat(ax, D, cvals=HK3_sec04_slog(D), cmap='RdBu_r', nd=0, fs=6.8, title='D : before quantisation', labels=False)
    ax = fig.add_subplot(2, 2, 2)
    HK3_sec04_heat(ax, T, cvals=np.log10(T), cmap='YlOrRd', vmin=0.0, vmax=float(np.log10(255.0)), nd=0, fs=6.8,
                   title='T : step table (Q=50)', labels=False)
    ax = fig.add_subplot(2, 2, 3)
    HK3_sec04_heat(ax, q, cvals=HK3_sec04_slog(q), cmap='RdBu_r', vmax=float(np.log1p(np.abs(q).max())), nd=0, fs=7.5,
                   zero_gray=True, title='q = round(D / T) : integers to store', labels=False)
    ax = fig.add_subplot(2, 2, 4)
    HK3_sec04_heat(ax, Dh, cvals=HK3_sec04_slog(Dh), cmap='RdBu_r', vmax=float(np.log1p(np.abs(D).max())), nd=0, fs=6.8,
                   zero_gray=True, title='D_hat = q x T : what the decoder sees', labels=False)
    fig.subplots_adjust(hspace=0.22, wspace=0.12)
    return fig

def HK3_sec05_fig_zero(R, zc):
    Qs = R['sweep_Qs']
    fig = Figure(figsize=(7.2, 3.1))
    ax = fig.add_subplot(1, 2, 1)
    allz = [100.0 * R['dct'][Q]['zero_frac'] for Q in Qs]
    ax.plot(Qs, allz, '-o', color='#222222', linewidth=1.8, markersize=4, label='all channels')
    ax.plot(Qs, [100.0 * zc[Q][0] for Q in Qs], '-o', color=HK3_SEC04_BLUE, linewidth=1.3, markersize=3.5, label='Y')
    ax.plot(Qs, [100.0 * zc[Q][1] for Q in Qs], '-o', color=HK3_SEC04_ORANGE, linewidth=1.3, markersize=3.5, label='Cb')
    ax.plot(Qs, [100.0 * zc[Q][2] for Q in Qs], '--o', color=HK3_SEC04_AQUA, linewidth=1.3, markersize=3.5, label='Cr')
    ax.set_xlabel('quality Q', fontsize=7)
    ax.set_ylabel('zero coefficients (%)', fontsize=7)
    ax.set_ylim(0, 100)
    ax.set_title('Fraction of zeros after quantisation', fontsize=8, pad=4)
    ax.legend(fontsize=6.5, frameon=False, loc='lower left')
    HK3_sec04_style(ax)
    ax = fig.add_subplot(1, 2, 2)
    nnz = [R['dct'][Q]['nnz'] / 1000.0 for Q in Qs]
    by_ = [R['dct'][Q]['bytes'] / 1000.0 for Q in Qs]
    ax.plot(nnz, by_, '-o', color=HK3_SEC04_BLUE, linewidth=1.4, markersize=4)
    for Q, a, b in zip(Qs, nnz, by_):
        ax.annotate('Q=%d' % Q, xy=(a, b), xytext=(-5, 5), textcoords='offset points', ha='right', va='bottom',
                    fontsize=6.5, color=HK3_SEC04_INK)
    ax.set_xlim(-28, max(nnz) * 1.06)
    ax.set_xticks([x_ for x_ in range(0, int(max(nnz)) + 1, 50)])
    ax.set_xlabel('non-zero coefficients (thousands)', fontsize=7)
    ax.set_ylabel('file size (kB, estimated)', fontsize=7)
    ax.set_title('Fewer non-zero values, smaller file', fontsize=8, pad=4)
    HK3_sec04_style(ax)
    fig.tight_layout(w_pad=1.6)
    return fig

def HK3_sec05_fig_nzmap(R):
    Qs = R['view_Qs']
    fig = Figure(figsize=(6.6, 6.6))
    for i, Q in enumerate(Qs[:4]):
        ax = fig.add_subplot(2, 2, i + 1)
        P = 100.0 * (R['dct'][Q]['Q0'] != 0).mean(axis=(0, 1))
        HK3_sec04_heat(ax, P, cmap='Blues', vmin=0.0, vmax=110.0, nd=0, fs=6.5,
                       title='Q=%d : %% of Y blocks with q != 0' % Q, labels=False)
    fig.subplots_adjust(hspace=0.22, wspace=0.12)
    return fig


def HK3_sec05_step1(doc, R, state):
    HK3_H(doc, '5. 量化 Quantization', 1)
    blk = R['block']
    D = np.asarray(blk['D'], dtype=float)
    T = np.asarray(blk['table'], dtype=float)
    q = np.asarray(blk['q'])
    Dh = q * T
    cnt = {'f': 0, 't': 0}

    def FC(s):
        cnt['f'] += 1
        return '圖 5-%d　%s' % (cnt['f'], s)

    def TC(s):
        cnt['t'] += 1
        return '表 5-%d　%s' % (cnt['t'], s)

    HK3_P(doc, '流程位置：RGB → YCbCr → 4:2:0 子取樣 → 8×8 DCT → **量化** → Zigzag / RLE → Huffman → 位元組', size=10, italic=True, color=(90, 90, 90))
    HK3_P(doc, '量化是整個壓縮流程裡 **最關鍵、也是主要失真來源** 的一步。**直覺**：用刻度很粗的尺量長度，只能回報「幾格」，格子內的零頭就丟了，而且回不來。'
              'DCT 之後每個係數是帶小數的實數；量化把它除以一個 **步長 T** 再四捨五入成整數 q，只存這個整數。解碼端拿到 q 與同一張表 T，乘回去得到近似值 D′（公式中記為 D-hat）：')
    HK3_sec04_eq(doc, ['$q_{uv} = @mathrm{round}@left(@frac{D_{uv}}{T_{uv}}@right)$,   $@hat{D}_{uv} = q_{uv} @, T_{uv}$,   $|D_{uv} - @hat{D}_{uv}| @leq @frac{T_{uv}}{2}$'],
          fontsize=15, dy=0.75, width=6.2)
    HK3_P(doc, '步長大 → 整數小（很多變成 0）→ 好壓縮，但誤差大；步長小 → 整數大 → 畫質好，但位元多。四捨五入的規則是「0.5 往遠離 0 的方向進位」（與 libjpeg 一致）。'
              '誤差最多是半格 T/2，而且 **除法加四捨五入是不可逆的**：D 和 D′ 之間的差永遠找不回來。其他步驟（DCT、zigzag、RLE、Huffman）在數學上都是可逆的，所以除了色度子取樣（第 3 章）與最後取整數，失真主要是在這裡產生（細節與數字見 5.6）。')

    # ------------------------------------------------------------------
    HK3_H(doc, '5.1 兩張標準量化表', 2)
    HK3_P(doc, '為什麼每個頻率的步長不一樣？因為 **人眼對低頻（大範圍的明暗）很敏感，對高頻（細密紋理）比較遲鈍**。'
              '所以左上角（低頻）步長小、仔細量；右下角（高頻）步長大、粗略量，把有限的位元花在人眼看得出來的地方。'
              '標準（ITU-T T.81 附錄 K）給了兩張表，它們就是 Q = 50 時使用的表：一張給亮度 Y，一張給色度 Cb、Cr。列是垂直頻率 u、行是水平頻率 v。')
    hdr = ['u / v'] + [str(v) for v in range(8)]
    rows = [[str(u)] + ['%d' % HK3_QY[u, v] for v in range(8)] for u in range(8)]
    HK3_TBL(doc, hdr, rows, widths=[0.55] + [0.55] * 8, size=9, caption=TC('標準亮度量化表（HK3_QY）'))
    rows = [[str(u)] + ['%d' % HK3_QC[u, v] for v in range(8)] for u in range(8)]
    HK3_TBL(doc, hdr, rows, widths=[0.55] + [0.55] * 8, size=9, caption=TC('標準色度量化表（HK3_QC，Cb 與 Cr 共用）'))
    n99 = int((HK3_QC == 99).sum())
    HK3_P(doc, '**觀察**：亮度表從左上角的 %d 逐漸增加到右下角附近的 %d（最大值 %d）；色度表更粗：最小 %d，而且有 %d 個位置（64 個中的 %.0f%%）直接是 99。'
              '色度的步長整體比亮度大，原因見 5.5。'
          % (HK3_QY[0, 0], HK3_QY[7, 7], HK3_QY.max(), HK3_QC.min(), n99, 100.0 * n99 / 64.0))
    state.update(D=D, Dh=Dh, FC=FC, T=T)
    state.update(TC=TC, blk=blk, q=q, rows=rows)


def HK3_sec05_step2(doc, R, state):
    D, Dh, FC, T = state['D'], state['Dh'], state['FC'], state['T']
    TC, blk, q, rows = state['TC'], state['blk'], state['q'], state['rows']

    # ------------------------------------------------------------------
    HK3_H(doc, '5.2 品質 Q 與縮放公式', 2)
    HK3_P(doc, '使用者不直接挑 64 個步長，而是只調一個旋鈕 **品質 Q（1~100）**。Q 先換成一個縮放比例 s（百分比），再去縮放標準表 T^0（下式與 libjpeg / PIL 完全相同）：')
    HK3_sec04_eq(doc, ['$s(Q) = @lfloor 5000 / Q @rfloor  @quad (Q < 50)$,    $s(Q) = 200 - 2Q  @quad (Q @geq 50)$',
                 '$T_{uv}(Q) = @mathrm{clip}@left(@lfloor (T^0_{uv} @, s(Q) + 50) / 100 @rfloor ,  1,  255 @right)$'],
          fontsize=14, dy=0.7, width=6.3)
    HK3_P(doc, '**意義**：Q = 50 時 s = 100%%，表不變；Q 愈小 s 愈大，步長愈粗（Q = 10 時 s = %d%%，步長是原表的 %d 倍）；Q 愈大步長愈細，Q = 100 時 s = 0，'
              '步長被 clip 到最小值 1，只剩四捨五入成整數的誤差。clip 到 1~255 是因為基準（baseline）JPEG 的量化表每個步長只用 8 位元儲存。Q 不是「保留百分之幾的資訊」，它只是步長的縮放旋鈕。'
          % (5000 // 10, 5000 // 10 // 100))
    Qt = [1, 5, 10, 20, 30, 50, 70, 90, 100]
    rows = []
    for Q in Qt:
        s = 5000 // Q if Q < 50 else 200 - 2 * Q
        ty = HK3_qtable(HK3_QY, Q)
        tc = HK3_qtable(HK3_QC, Q)
        rows.append([str(Q), str(s), '%d' % ty[0, 0], '%d' % ty[7, 7], '%.1f' % ty.mean(), '%d' % tc[0, 0], '%d' % tc[7, 7], '%.1f' % tc.mean()])
    HK3_TBL(doc, ['Q', 's(Q) (%)', '亮度 T(0,0)', '亮度 T(7,7)', '亮度平均步長', '色度 T(0,0)', '色度 T(7,7)', '色度平均步長'], rows,
            widths=[0.45, 0.65, 0.8, 0.8, 0.9, 0.8, 0.8, 0.9], size=8.5, caption=TC('不同 Q 的縮放比例與步長（由 HK3_qtable 算出）'))
    HK3_FIG(doc, HK3_sec05_fig_tables(R), width=5.3,
            caption=FC('亮度量化表在不同 Q 下的樣子（列 = u、行 = v，顏色愈深步長愈大）：Q 小，整張表一起變粗'))

    # ------------------------------------------------------------------
    HK3_H(doc, '5.3 範例區塊：量化前與量化後', 2)
    nnz = int((q != 0).sum())
    HK3_P(doc, '回到第 4 章的範例區塊（亮度，Q = 50，所以 T 就是標準亮度表）。下圖四張：左上是量化前的 D，右上是步長表 T，左下是 q = round(D/T)（要存的整數，灰色的 0 一目了然），'
              '右下是解碼端乘回去得到的 D′ = q × T。64 個係數中只剩 **%d 個非零**，其餘 %d 個都變成 0。'
          % (nnz, 64 - nnz))
    HK3_FIG(doc, HK3_sec05_fig_block(blk), width=5.6,
            caption=FC('範例區塊的量化：D（量化前）、T（步長）、q（量化後整數）、D′（反量化，圖中標為 D_hat）；列 = u、行 = v'))
    sel = [(0, 0), (0, 1), (1, 0), (1, 1), (4, 4), (7, 7)]
    rows = []
    for u, v in sel:
        rows.append(['(%d,%d)' % (u, v), '%.2f' % D[u, v], '%d' % T[u, v], '%.3f' % (D[u, v] / T[u, v]), '%d' % q[u, v],
                     '%d' % Dh[u, v], '%.2f' % (D[u, v] - Dh[u, v])])
    HK3_TBL(doc, ['(u,v)', 'D', 'T', 'D / T', 'q = round(D/T)', 'D′ = q × T', '誤差 D − D′'], rows,
            widths=[0.7, 0.9, 0.6, 0.85, 1.1, 0.95, 1.0], size=9, caption=TC('六個係數的量化過程（低頻留得住，高頻被歸零）'))
    ok = bool(np.all(np.abs(D - Dh) <= T / 2.0 + 1e-9))
    HK3_P(doc, '**逐個看**：DC 係數 D[0,0] = %.2f，除以 T = %d 得 %.3f，四捨五入成 %d，還原成 %d，只差 %.2f；高頻的 D[7,7] = %.2f 除以 T = %d 只有 %.3f，四捨五入後是 0，'
              '這個係數的資訊 **整個丟掉**（誤差 = 它本身）。全部 64 個係數的誤差是否都不超過 T/2：%s。'
          % (D[0, 0], T[0, 0], D[0, 0] / T[0, 0], q[0, 0], Dh[0, 0], D[0, 0] - Dh[0, 0], D[7, 7], T[7, 7], D[7, 7] / T[7, 7], '是' if ok else '否'))
    HK3_P(doc, '由 Parseval（4.7）可知，這 64 個係數誤差的平方和就是這個區塊像素誤差的平方和，也就是 MSE 的來源：此區塊平方和 %.1f，平均每個像素的平方誤差 %.2f。'
          % (float(((D - Dh) ** 2).sum()), float(((D - Dh) ** 2).sum()) / 64.0))
    state.update(Q=Q, rows=rows)


def HK3_sec05_step3(doc, R, state):
    FC, Q, TC, rows = state['FC'], state['Q'], state['TC'], state['rows']

    # ------------------------------------------------------------------
    HK3_H(doc, '5.4 量化讓大部分係數變成 0', 2)
    zc = {}
    for Q in R['sweep_Qs']:
        zc[Q] = [1.0 - nz / float(tot) for nz, tot in HK3_sec05_nz_by_channel(R['dct'][Q])]
    HK3_P(doc, '零是最便宜的符號：連續的 0 可以用 (run, value) 縮寫，整個區塊尾巴的 0 只要一個 EOB（第 6 章）。所以 **零的比例** 愈高，要編碼的符號就愈少、檔案愈小。下圖左是全部係數（Y、Cb、Cr）中 0 的比例隨 Q 的變化，'
              '右圖是非零係數個數與估計位元組數的關係：大致成正比（下表最後一欄：每個非零係數平均花 %.1f~%.1f 位元，Q 愈大非零值本身愈大，每個值要的位元也略增）。'
          % (min(R['dct'][q_]['bits_payload'] / float(R['dct'][q_]['nnz']) for q_ in R['sweep_Qs']),
             max(R['dct'][q_]['bits_payload'] / float(R['dct'][q_]['nnz']) for q_ in R['sweep_Qs'])))
    HK3_FIG(doc, HK3_sec05_fig_zero(R, zc), width=6.3,
            caption=FC('左：量化後 0 的比例隨 Q 變化（含各通道）。右：非零係數個數 vs. 估計檔案大小'))
    rows = []
    for Q in R['sweep_Qs']:
        d = R['dct'][Q]
        rows.append([str(Q), HK3_fmt_int(d['nnz']), '%.1f%%' % (100.0 * d['zero_frac']), '%.1f%%' % (100.0 * zc[Q][0]),
                     '%.1f%%' % (100.0 * zc[Q][1]), '%.1f%%' % (100.0 * zc[Q][2]), HK3_fmt_int(d['bytes']),
                     '%.2f' % (d['bits_payload'] / float(d['nnz']))])
    d50 = R['dct'][50]
    HK3_TBL(doc, ['Q', '非零係數個數', '全部 0 比例', 'Y 0 比例', 'Cb 0 比例', 'Cr 0 比例', '估計 bytes', '每個非零係數的位元'], rows,
            widths=[0.4, 0.9, 0.8, 0.7, 0.7, 0.7, 0.8, 1.0], size=8.5,
            caption=TC('各 Q 的零係數統計（全部係數共 %s 個：Y %s + Cb、Cr 各 %s）' % (HK3_fmt_int(d50['ncoef']), HK3_fmt_int(d50['rles'][0]['nb'] * 64), HK3_fmt_int(d50['rles'][1]['nb'] * 64))))
    HK3_P(doc, '**實測**：Q = %d 時 %.1f%% 的係數是 0；Q = 50 時是 %.1f%%；Q = %d 時降到 %.1f%%。'
          % (R['sweep_Qs'][0], 100.0 * R['dct'][R['sweep_Qs'][0]]['zero_frac'], 100.0 * d50['zero_frac'],
             R['sweep_Qs'][-1], 100.0 * R['dct'][R['sweep_Qs'][-1]]['zero_frac']))
    HK3_P(doc, '下圖更細：每個頻率位置，在所有亮度區塊中「量化後不是 0」的比例。Q 小的時候只有左上角還有非零，Q 大的時候右下角也開始有值。這張圖就是「低通濾波器」的樣子：量化自動把高頻拿掉，而且是依內容決定（細節多的區塊會保留更多）。')
    HK3_FIG(doc, HK3_sec05_fig_nzmap(R), width=5.3,
            caption=FC('各頻率位置的非零比例（亮度，%；列 = u、行 = v）：量化像是一個隨內容變化的低通濾波器'))

    # ------------------------------------------------------------------
    HK3_H(doc, '5.5 為什麼色度表比亮度表更粗', 2)
    HK3_P(doc, '人眼對明暗細節的解析力遠高於對顏色細節的解析力，色度即使變得粗糙，肉眼也不容易察覺。第 3 章已經利用這一點把 Cb、Cr 子取樣；量化再用一次：色度表的步長更大。'
              '效果從數字看得很清楚：Q = 50 時亮度係數有 %.1f%% 是 0，Cb 有 %.1f%%、Cr 有 %.1f%%。色度的係數大多數被歸零，肉眼卻不容易察覺，省下大量位元。'
              '（色度本來就比亮度平滑、又已經子取樣過，所以零的比例較高不只是量化表的功勞；但表較粗確實讓更多係數被歸零。）'
          % (100.0 * zc[50][0], 100.0 * zc[50][1], 100.0 * zc[50][2]))
    state.update(Q=Q, rows=rows)


def HK3_sec05_step4(doc, R, state):
    Q, TC, rows = state['Q'], state['TC'], state['rows']

    # ------------------------------------------------------------------
    HK3_H(doc, '5.6 為什麼說量化是主要的失真來源', 2)
    HK3_P(doc, '整個流程可能造成誤差的地方有四個：(1) 色度子取樣（第 3 章）；(2) **量化**；(3) 重建後四捨五入成整數、截斷到 0~255；(4) 浮點運算的捨入（DCT 與反 DCT 的 1e-15 級誤差，可忽略）。'
              '(3) 的四捨五入誤差最多 0.5，均勻分佈時 MSE ≈ 1/12，換算 PSNR 約 %.1f dB，遠高於實際結果，所以也可以忽略。真正要比的是 (1) 和 (2)。'
          % (10.0 * np.log10(255.0 ** 2 * 12.0)))
    HK3_P(doc, '比較方法：同一個 Q，用 4:4:4（不子取樣，誤差只來自量化）與 4:2:0（量化 + 子取樣）各做一次，兩者的 MSE 差約略就是子取樣額外造成的誤差（兩種誤差不嚴格相加，但足以比較大小）。'
              '第 3 章測得「只做子取樣、不量化」的 PSNR = %.2f dB（MSE = %.1f）。' % (R['sub_only_psnr'], 255.0 ** 2 / 10.0 ** (R['sub_only_psnr'] / 10.0)))
    rows = []
    for Q in [10, 50, 90]:
        a = R['dct444'][Q]
        b = R['dct'][Q]
        rows.append([str(Q), '%.2f' % a['psnr'], '%.1f' % a['mse'], '%.2f' % b['psnr'], '%.1f' % b['mse'], '%.1f' % (b['mse'] - a['mse']),
                     '%.0f%%' % (100.0 * (b['mse'] - a['mse']) / b['mse'])])
    HK3_TBL(doc, ['Q', '4:4:4 PSNR (dB)', '4:4:4 MSE', '4:2:0 PSNR (dB)', '4:2:0 MSE', 'MSE 差（子取樣造成）', '占 4:2:0 MSE'], rows,
            widths=[0.4, 1.0, 0.85, 1.0, 0.85, 1.2, 0.95], size=8.5, caption=TC('量化與子取樣各造成多少誤差'))
    sh = {}
    for q_ in (10, 50, 90):
        sh[q_] = 100.0 * (R['dct'][q_]['mse'] - R['dct444'][q_]['mse']) / R['dct'][q_]['mse']
    dmse = [R['dct'][q_]['mse'] - R['dct444'][q_]['mse'] for q_ in (10, 50, 90)]
    HK3_P(doc, '**結論**：子取樣額外增加的 MSE 在三個 Q 分別是 %.1f、%.1f、%.1f，與「只做子取樣」的 MSE（%.1f）同一量級，並沒有隨 Q 明顯下降；'
              '而量化誤差（4:4:4 的 MSE）從 Q = 10 的 %.1f 一路降到 Q = 90 的 %.1f。所以子取樣占 4:2:0 總 MSE 的比例由 %.0f%%（Q = 10）、%.0f%%（Q = 50）上升到 %.0f%%（Q = 90）。'
          % (dmse[0], dmse[1], dmse[2], 255.0 ** 2 / 10.0 ** (R['sub_only_psnr'] / 10.0),
             R['dct444'][10]['mse'], R['dct444'][90]['mse'], sh[10], sh[50], sh[90]))
    if sh[10] < 50.0 and sh[90] >= 50.0:
        HK3_P(doc, '所以 **在一般使用的 Q 範圍內量化是主要的失真來源；到了很高的 Q，色度子取樣反而變成主因**：Q = 90 時 4:2:0 的 PSNR 只有 %.2f dB，改用 4:4:4 可以到 %.2f dB'
                  '（代價是位元組數從 %s 增加為 %s）。這個比較也說明為什麼高品質設定常常關掉色度子取樣。'
              % (R['dct'][90]['psnr'], R['dct444'][90]['psnr'], HK3_fmt_int(R['dct'][90]['bytes']), HK3_fmt_int(R['dct444'][90]['bytes'])))
    else:
        HK3_P(doc, '依上表的占比判斷：子取樣所占的比例在這張圖上始終是 %.0f%% 到 %.0f%%，量化與子取樣的相對重要性請以表中數字為準。' % (min(sh.values()), max(sh.values())))
    HK3_P(doc, '**小結**：量化把 64 個實數變成大量的 0 與一些小整數。下一章的工作是用最少的位元把這些整數寫下來。')


def HK3_docsec_05(doc, R):
    state = {}
    HK3_sec05_step1(doc, R, state)
    HK3_sec05_step2(doc, R, state)
    HK3_sec05_step3(doc, R, state)
    HK3_sec05_step4(doc, R, state)


# ======================================================================
# 第 6 章 Zigzag、RLE 與熵編碼
# ======================================================================

def HK3_sec06_canon(lens):
    # 由碼長建立 canonical Huffman 碼（JPEG 的 DHT 表就是用這種方式存碼長）
    items = sorted((int(l), s) for s, l in enumerate(lens) if l > 0)
    code = 0
    prev = 0
    out = {}
    for l, s in items:
        code <<= (l - prev)
        out[s] = format(code, '0%db' % l)
        code += 1
        prev = l
    return out

def HK3_sec06_amp_bits(v, size):
    # JPEG 的振幅位元：正數直接寫二進位；負數寫 (v + 2^size - 1)（等於絕對值的反相位元）
    if size == 0:
        return ''
    x = int(v) if v >= 0 else int(v) + (1 << size) - 1
    return format(x, '0%db' % size)

def HK3_sec06_trail(arr2d):
    # 每個區塊最後一個非零係數之後有幾個 0（全 0 區塊算 64 個）
    nz = arr2d != 0
    has = nz.any(axis=1)
    last_from_end = np.argmax(nz[:, ::-1], axis=1)
    return np.where(has, last_from_end, 64)

def HK3_sec06_path(ax, color, lw=0.9, alpha=0.9, zorder=2):
    xs = [int(k) % 8 for k in HK3_ZZ]
    ys = [int(k) // 8 for k in HK3_ZZ]
    ax.plot(xs, ys, '-', color=color, linewidth=lw, alpha=alpha, zorder=zorder)
    for i in range(63):
        dx, dy = xs[i + 1] - xs[i], ys[i + 1] - ys[i]
        mx, my = (xs[i] + xs[i + 1]) / 2.0, (ys[i] + ys[i + 1]) / 2.0
        ax.annotate('', xy=(mx + 0.06 * dx, my + 0.06 * dy), xytext=(mx - 0.15 * dx, my - 0.15 * dy),
                    arrowprops=dict(arrowstyle='-|>', color=color, linewidth=0.0, mutation_scale=6, alpha=alpha), zorder=zorder)

def HK3_sec06_fig_zigzag(blk):
    order = np.zeros(64, dtype=int)
    order[HK3_ZZ] = np.arange(64)
    O = order.reshape(8, 8)
    fig = Figure(figsize=(7.2, 3.7))
    ax = fig.add_subplot(1, 2, 1)
    ax.imshow(O, cmap='Blues', vmin=-30, vmax=70, interpolation='nearest')
    for i in range(8):
        for j in range(8):
            ax.text(j - 0.4, i - 0.38, str(O[i, j]), fontsize=6.5, ha='left', va='top', color='#222222')
    HK3_sec06_path(ax, HK3_SEC04_ORANGE, lw=1.1)
    ax.set_xticks(range(8))
    ax.set_yticks(range(8))
    ax.tick_params(labelsize=6, length=2, pad=1.5)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xlabel('v (horizontal frequency)', fontsize=6.5, labelpad=2)
    ax.set_ylabel('u (vertical frequency)', fontsize=6.5, labelpad=2)
    ax.set_title('Zigzag scan order (0..63)', fontsize=8, pad=3)
    ax2 = fig.add_subplot(1, 2, 2)
    q = np.asarray(blk['q'])
    nzm = (q != 0).astype(float)
    HK3_sec04_heat(ax2, q, cvals=nzm, cmap='Blues', vmin=0.0, vmax=2.2, nd=0, fs=7.5, zero_gray=True,
                   title='Example block q, same path', labels=True)
    HK3_sec06_path(ax2, HK3_SEC04_ORANGE, lw=0.9, alpha=0.55)
    fig.subplots_adjust(wspace=0.22)
    return fig

def HK3_sec06_fig_stem(blk):
    q = np.asarray(blk['q'])
    raster = q.reshape(64)
    zz = np.asarray(blk['zz'])
    fig = Figure(figsize=(7.0, 3.7))
    lo = min(int(raster.min()), int(zz.min())) - 4
    hi = max(int(raster.max()), int(zz.max())) + 4
    for r, (vals, name) in enumerate([(raster, 'Raster order (row by row)'), (zz, 'Zigzag order')]):
        ax = fig.add_subplot(2, 1, r + 1)
        nzi = np.nonzero(vals)[0]
        last = int(nzi.max()) if len(nzi) else -1
        ax.axvspan(last + 0.5, 63.5, color='#f7e0d6', zorder=0)
        ax.vlines(np.arange(64), 0, vals, color=HK3_SEC04_BLUE, linewidth=1.3)
        ax.plot(np.arange(64), vals, 'o', markersize=2.8, color=HK3_SEC04_BLUE)
        ax.axhline(0, color='#8a8a86', linewidth=0.5)
        ax.text(63.2, hi - 2, '%d trailing zeros' % (63 - last), ha='right', va='top', fontsize=7, color=HK3_SEC04_ORANGE)
        ax.set_xlim(-1, 64)
        ax.set_ylim(lo, hi)
        ax.set_title(name, fontsize=8, pad=3, loc='left')
        ax.set_ylabel('q value', fontsize=7)
        HK3_sec04_style(ax, fs=6.5)
        if r == 1:
            ax.set_xlabel('position in the 64-long sequence', fontsize=7)
    fig.tight_layout(h_pad=1.0)
    return fig

def HK3_sec06_fig_dc(R, dc, diff, row):
    fig = Figure(figsize=(7.2, 3.0))
    ax = fig.add_subplot(1, 2, 1)
    nbx = dc.shape[1]
    ax.plot(np.arange(nbx), dc[row], '-o', color=HK3_SEC04_BLUE, linewidth=1.2, markersize=3, label='DC value')
    ax.plot(np.arange(nbx), diff[row], '-o', color=HK3_SEC04_ORANGE, linewidth=1.2, markersize=3, label='DC difference')
    ax.axhline(0, color='#8a8a86', linewidth=0.5)
    ax.set_xlabel('block column index (block row %d)' % row, fontsize=7)
    ax.set_ylabel('quantised DC (integer)', fontsize=7)
    ax.set_title('DC along one block row', fontsize=8, pad=4)
    ax.legend(fontsize=6.5, frameon=False, loc='best')
    HK3_sec04_style(ax)
    ax = fig.add_subplot(1, 2, 2)
    a = dc.reshape(-1)
    b = diff.reshape(-1)
    lo = int(min(np.percentile(a, 0.5), np.percentile(b, 0.5)))
    hi = int(max(np.percentile(a, 99.5), np.percentile(b, 99.5)))
    bins = np.arange(lo - 0.5, hi + 1.5, 1.0)
    ax.hist(a, bins=bins, histtype='stepfilled', color=HK3_SEC04_BLUE, alpha=0.35, linewidth=0)
    ax.hist(a, bins=bins, histtype='step', color=HK3_SEC04_BLUE, linewidth=1.2, label='DC value')
    ax.hist(b, bins=bins, histtype='stepfilled', color=HK3_SEC04_ORANGE, alpha=0.35, linewidth=0)
    ax.hist(b, bins=bins, histtype='step', color=HK3_SEC04_ORANGE, linewidth=1.2, label='DC difference')
    ax.set_xlabel('value (integer steps)', fontsize=7)
    ax.set_ylabel('number of blocks', fontsize=7)
    ax.set_title('Differences are concentrated near 0', fontsize=8, pad=4)
    ax.legend(fontsize=6.5, frameon=False)
    HK3_sec04_style(ax)
    fig.tight_layout(w_pad=1.6)
    return fig

def HK3_sec06_fig_tree(lens, probs):
    names = ['A', 'B', 'C', 'D']
    codes = HK3_sec06_canon(lens)
    fig = Figure(figsize=(5.4, 2.7))
    ax = fig.add_subplot(1, 1, 1)
    ax.set_xlim(0, 7)
    ax.set_ylim(-0.9, 3.5)
    ax.axis('off')
    # 節點座標（A 最短，D 最長）；樹形由 lens 對應 [1,2,3,3]
    nodes = {'root': (3.0, 3.0, '1.0'), 'n1': (4.2, 2.0, '%.1f' % (probs[1] + probs[2] + probs[3])),
             'n2': (5.0, 1.0, '%.1f' % (probs[2] + probs[3]))}
    leaf = {'A': (1.6, 2.0), 'B': (3.4, 1.0), 'C': (4.3, 0.0), 'D': (5.7, 0.0)}
    def edge(p, q, lab):
        ax.plot([p[0], q[0]], [p[1], q[1]], '-', color='#8a8a86', linewidth=1.0, zorder=1)
        side = -1.0 if q[0] < p[0] else 1.0
        ax.text((p[0] + q[0]) / 2.0 + side * 0.2, (p[1] + q[1]) / 2.0 + 0.1, lab, fontsize=8,
                color=HK3_SEC04_ORANGE, ha='center', va='center', fontweight='bold')
    root = nodes['root'][:2]
    n1 = nodes['n1'][:2]
    n2 = nodes['n2'][:2]
    edge(root, leaf['A'], '0')
    edge(root, n1, '1')
    edge(n1, leaf['B'], '0')
    edge(n1, n2, '1')
    edge(n2, leaf['C'], '0')
    edge(n2, leaf['D'], '1')
    for k, (x, y, lab) in nodes.items():
        ax.plot([x], [y], 'o', markersize=17, color='white', markeredgecolor=HK3_SEC04_BLUE, markeredgewidth=1.2, zorder=3)
        ax.text(x, y, lab, ha='center', va='center', fontsize=7, zorder=4)
    for i, nm in enumerate(names):
        x, y = leaf[nm]
        ax.text(x, y, '%s  p=%.1f' % (nm, probs[i]), ha='center', va='center', fontsize=7.5, zorder=4,
                bbox=dict(boxstyle='round,pad=0.3', facecolor='#e8f0fb', edgecolor=HK3_SEC04_BLUE, linewidth=0.9))
        ax.text(x, y - 0.46, 'code ' + codes[i], ha='center', va='top', fontsize=7.5, color=HK3_SEC04_INK)
    return fig

def HK3_sec06_fig_huff(acf, lens, top):
    fig = Figure(figsize=(7.2, 3.2))
    ax = fig.add_subplot(1, 2, 1)
    n = len(top)
    names = ['0x%02X' % s for s, f, l in top]
    freqs = [f for s, f, l in top]
    ys = np.arange(n)[::-1]
    ax.barh(ys, freqs, color=HK3_SEC04_BLUE, height=0.62)
    for y, (s, f, l) in zip(ys, top):
        ax.text(f + max(freqs) * 0.015, y, 'len %d' % l, va='center', fontsize=6.5, color=HK3_SEC04_INK)
    ax.set_yticks(ys)
    ax.set_yticklabels(names, fontsize=6.5)
    ax.set_xlim(0, max(freqs) * 1.22)
    ax.set_xlabel('count (luminance AC, Q=50)', fontsize=7)
    ax.set_title('Most frequent AC symbols', fontsize=8, pad=4)
    HK3_sec04_style(ax)
    ax.grid(False)
    ax = fig.add_subplot(1, 2, 2)
    tot = float(acf.sum())
    idx = [s for s in range(256) if acf[s] > 0]
    info = np.array([-np.log2(acf[s] / tot) for s in idx])
    ln = np.array([lens[s] for s in idx])
    mx = float(max(info.max(), ln.max())) + 1.0
    ax.plot([0, mx], [0, mx], '--', color='#8a8a86', linewidth=1.0, label='length = -log2(p)')
    ax.plot(info, ln, 'o', markersize=4, color=HK3_SEC04_ORANGE, markeredgecolor='white', markeredgewidth=0.6, label='each symbol')
    ax.set_xlabel('information content -log2(p) (bits)', fontsize=7)
    ax.set_ylabel('Huffman code length (bits)', fontsize=7)
    ax.set_title('Code length follows information content', fontsize=8, pad=4)
    ax.set_xlim(0, mx)
    ax.set_ylim(0, mx)
    ax.legend(fontsize=6.5, frameon=False, loc='upper left')
    HK3_sec04_style(ax)
    fig.tight_layout(w_pad=1.6)
    return fig

def HK3_sec06_breakdown(d):
    # 把 payload 拆成 DC 碼、DC 振幅、AC 碼、AC 振幅四部分（亮度、色度各用一組表，與 HK3_dct_codec 相同）
    dcc = dca = acc = aca = 0
    for grp in (d['rles'][:1], d['rles'][1:]):
        dcf, acf, amp = HK3_symbol_freq(grp)
        dl = HK3_huffman_lengths(dcf)
        al = HK3_huffman_lengths(acf)
        dcc += int((dcf * dl).sum())
        acc += int((acf * al).sum())
        d_amp = int((np.arange(12) * dcf).sum())
        dca += d_amp
        aca += amp - d_amp
    return dcc, dca, acc, aca

def HK3_sec06_fig_break(R, parts):
    Qs = R['sweep_Qs']
    fig = Figure(figsize=(6.8, 3.3))
    ax = fig.add_subplot(1, 1, 1)
    names = ['DC code', 'DC amplitude', 'AC code (incl. EOB, ZRL)', 'AC amplitude', 'header']
    cols = [HK3_SEC04_BLUE, '#a9c7ee', HK3_SEC04_ORANGE, '#f6b79d', '#b9b9b4']
    tot = np.array([[parts[Q][0], parts[Q][1], parts[Q][2], parts[Q][3], parts[Q][4]] for Q in Qs], dtype=float)
    tot = tot / tot.sum(axis=1, keepdims=True) * 100.0
    x = np.arange(len(Qs))
    bottom = np.zeros(len(Qs))
    for j in range(5):
        ax.bar(x, tot[:, j], bottom=bottom, color=cols[j], width=0.62, label=names[j], edgecolor='white', linewidth=1.0)
        for i in range(len(Qs)):
            if tot[i, j] >= 6.0:
                ax.text(x[i], bottom[i] + tot[i, j] / 2.0, '%.0f' % tot[i, j], ha='center', va='center', fontsize=6.5,
                        color='white' if j in (0, 2) else '#222222')
        bottom += tot[:, j]
    ax.set_xticks(x)
    ax.set_xticklabels(['Q=%d' % Q + chr(10) + '%s B' % HK3_fmt_int(R['dct'][Q]['bytes']) for Q in Qs], fontsize=6.5)
    ax.set_ylabel('share of file size (%)', fontsize=7)
    ax.set_ylim(0, 100)
    ax.set_title('Where the bytes go (numbers inside bars are percent)', fontsize=8, pad=4)
    ax.legend(fontsize=6.5, frameon=False, loc='upper left', bbox_to_anchor=(1.01, 1.0))
    HK3_sec04_style(ax, grid=False)
    fig.tight_layout()
    return fig


def HK3_sec06_step1(doc, R, state):
    HK3_H(doc, '6. Zigzag、RLE 與熵編碼', 1)
    blk = R['block']
    q = np.asarray(blk['q'])
    zz = [int(v) for v in blk['zz']]
    pairs = blk['pairs']
    d50 = R['dct'][50]
    r0 = d50['rles'][0]
    Q0 = d50['Q0']
    pil_gap = max(abs(R['dct'][q_]['bytes'] / float(R['pil'][q_]['bytes']) - 1.0) for q_ in R['sweep_Qs']) * 100.0
    cnt = {'f': 0, 't': 0}

    def FC(s):
        cnt['f'] += 1
        return '圖 6-%d　%s' % (cnt['f'], s)

    def TC(s):
        cnt['t'] += 1
        return '表 6-%d　%s' % (cnt['t'], s)

    HK3_P(doc, '流程位置：RGB → YCbCr → 4:2:0 子取樣 → 8×8 DCT → 量化 → **Zigzag / RLE → Huffman** → 位元組', size=10, italic=True, color=(90, 90, 90))
    HK3_P(doc, '量化之後，每個區塊是 64 個整數，其中大部分是 0。要把它們變成位元流，還剩三個 **完全可逆（無損）** 的步驟：'
              '(1) **Zigzag**：把 8×8 方陣排成一條 64 長的線，讓 0 集中在尾巴；(2) **RLE**（run-length encoding，零游程編碼）：把一串 0 縮寫成「幾個 0 + 下一個非零值」；'
              '(3) **Huffman 熵編碼**：常出現的符號用短碼、少出現的用長碼。')

    # ------------------------------------------------------------------
    HK3_H(doc, '6.1 Zigzag：由低頻掃到高頻', 2)
    HK3_P(doc, '**直覺**：量化後的非零值幾乎都擠在左上角（低頻），右下角（高頻）幾乎全是 0（見第 5 章的非零比例圖）。如果像讀文章一樣一列一列掃，每掃完一列又回到左邊，'
              '0 和非零會交錯出現；改成沿著 **反對角線來回掃**（左上 → 右下），掃描順序就大致是「頻率由低到高」，所有的 0 自然擠到序列尾巴。')
    HK3_FIG(doc, HK3_sec06_fig_zigzag(blk), width=6.3,
            caption=FC('左：zigzag 掃描順序（格子左上角的數字是第幾個被掃到，0 是 DC）。右：同一條路徑掃過範例區塊的 q（灰色 0）'))
    fz = HK3_sec06_fig_stem(blk)
    nzi = [i for i, v in enumerate(zz) if v != 0]
    last_z = nzi[-1]
    rv = [int(v) for v in q.reshape(64)]
    last_r = max(i for i, v in enumerate(rv) if v != 0)
    tz = HK3_sec06_trail(Q0.reshape(-1, 64)[:, HK3_ZZ])
    tr = HK3_sec06_trail(Q0.reshape(-1, 64))
    HK3_P(doc, '範例區塊（第 5 章同一個）若依列掃，最後一個非零在位置 %d（從 0 算起），後面只有 %d 個 0；依 zigzag 掃，最後一個非零在位置 %d，尾巴有 **%d 個連續的 0**，一個 EOB 就能交代完。'
              '對全圖 %s 個亮度區塊（Q = 50）統計：zigzag 排列後平均每個區塊尾巴有 %.1f 個連續的 0，依列掃只有 %.1f 個；另外有 %.1f%% 的區塊，最後一個非零係數落在 zigzag 的前 10 個位置內（含 DC）。'
          % (last_r, 63 - last_r, last_z, 63 - last_z, HK3_fmt_int(Q0.shape[0] * Q0.shape[1]), float(tz.mean()), float(tr.mean()),
             100.0 * float((64 - tz <= 10).mean())))
    HK3_FIG(doc, fz, width=6.2, caption=FC('同一個區塊的 64 個 q：依列掃（上）與 zigzag（下）；橘色區域是最後一個非零之後的連續 0'))
    state.update(FC=FC, Q0=Q0, TC=TC, blk=blk)
    state.update(last_z=last_z, pairs=pairs, pil_gap=pil_gap, r0=r0)
    state.update(zz=zz)


def HK3_sec06_step2(doc, R, state):
    FC, Q0, blk, last_z = state['FC'], state['Q0'], state['blk'], state['last_z']
    pairs, pil_gap, r0, zz = state['pairs'], state['pil_gap'], state['r0'], state['zz']

    # ------------------------------------------------------------------
    HK3_H(doc, '6.2 Run-length：(前面幾個 0, 值) 配對', 2)
    zs = ' '.join(str(v) for v in zz[:last_z + 1])
    HK3_P(doc, '範例區塊 zigzag 後的 64 個數字，前 %d 個如下，之後 %d 個全是 0：' % (last_z + 1, 63 - last_z))
    HK3_P(doc, zs, size=10)
    HK3_P(doc, '第 0 個是 **DC**（下一小節另外處理）。其餘 63 個 AC 係數用 (run, value) 配對：run 是這個非零值前面連續有幾個 0，value 是非零值本身。')
    ptxt = ' '.join('(%d,%d)' % (r_, v_) for r_, v_ in pairs)
    HK3_P(doc, ptxt, size=10)
    if blk['eob']:
        HK3_P(doc, '最後一個非零值之後全是 0，所以再補一個結束符號 **EOB**（end of block）。原本 63 個 AC 係數，現在只剩 %d 個配對加上 1 個 EOB。' % len(pairs))
    else:
        HK3_P(doc, '這個區塊最後一個係數（第 63 個）本身就是非零，不需要 EOB。共 %d 個配對。' % len(pairs))
    # 驗算：由配對還原
    back = [zz[0]]
    for r_, v_ in pairs:
        back += [0] * r_ + [v_]
    back += [0] * (64 - len(back))
    same = (back == zz)
    HK3_P(doc, '**這個編碼是無損的**：只要把每個配對展開成「run 個 0 加上 value」，再補 0 補滿 64 個，就能還原。程式實際驗算：由 (run, value) 還原後與原序列完全相同：%s。'
          '（解壓縮時也是由這些符號還原，而不是偷用未壓縮的係數。）' % ('是' if same else '否'))
    HK3_P(doc, '**為什麼有效**：把 63 個數變成 %d 個配對。平滑區塊只剩幾對甚至只有 EOB，編碼量跟「非零係數的個數」成正比而不是跟 64 成正比。' % len(pairs))

    # ------------------------------------------------------------------
    HK3_H(doc, '6.3 DC 差值編碼', 2)
    dc = Q0[:, :, 0, 0].astype(np.int64)
    dcflat = dc.reshape(-1)
    diff = np.diff(dcflat, prepend=0).reshape(dc.shape)
    chk = bool(np.array_equal(diff.reshape(-1), r0['dcdiff'].astype(np.int64)))
    sz_raw = float(HK3_bitlen(np.abs(dcflat)).mean())
    sz_dif = float(HK3_bitlen(np.abs(diff.reshape(-1))).mean())
    prev_dc = int(zz[0]) - int(blk['dcdiff'])
    HK3_P(doc, 'DC（D[0,0]）代表整個區塊的平均亮度，數值最大。**相鄰區塊的平均亮度通常很接近**，所以不直接存 DC，而是存「這個區塊的 DC 減去前一個區塊的 DC」：')
    HK3_sec04_eq(doc, ['$@Delta_i = DC_i - DC_{i-1}, @quad DC_{-1} = 0$'], fontsize=16, dy=0.55)
    HK3_P(doc, '範例區塊的量化 DC 是 %d，前一個區塊的 DC 是 %d，所以實際編碼的差值是 **%d**。下圖左：同一列區塊的 DC（藍）與差值（橘）；右：全圖所有區塊的直方圖，原始 DC 散佈在很寬的範圍，差值（橘）則集中在 0 附近。'
              '這張圖的色塊邊緣很多，所以有些相鄰區塊的差值仍然不小，但整體而言差值比原始 DC 小（見下面的 size category 平均）。'
              '（本專案依「左到右、上到下」的區塊順序做差分；真實 JPEG 在 4:2:0 時以 MCU 為單位交錯排列，原理相同；整體估計的位元組數與 PIL 實際輸出在各 Q 的差距最大約 %.1f%%，見第 8 章。）'
              '用 DC 的 size category（需要幾個位元，見 6.4）平均來看：原始 DC 平均 %.2f 位元，差值平均只要 %.2f 位元。'
          % (zz[0], prev_dc, blk['dcdiff'], pil_gap, sz_raw, sz_dif))
    HK3_FIG(doc, HK3_sec06_fig_dc(R, dc, diff, blk['by']), width=6.3,
            caption=FC('DC 差值編碼（亮度，Q = 50）：左為同一列區塊，右為全圖直方圖'))
    if not chk:
        HK3_P(doc, '（註：此處重算的差值與 RLE 結果不一致，請檢查。）')
    state.update(r_=r_, v_=v_)


def HK3_sec06_step3(doc, R, state):
    FC, TC, blk, r0 = state['FC'], state['TC'], state['blk'], state['r0']

    # ------------------------------------------------------------------
    HK3_H(doc, '6.4 JPEG 的符號格式：size category、ZRL、EOB', 2)
    HK3_P(doc, 'Huffman 編碼的對象是「符號」，而不是整數本身（整數有幾千種可能，表會太大）。JPEG 把每個非零值拆成 **大小類別（size category）** 與 **振幅位元** 兩部分：')
    HK3_BUL(doc, '**size = 這個數的絕對值需要幾個二進位位數**。size = 1 只有 ±1；size = 2 是 ±2~3；size = 3 是 ±4~7；size = s 涵蓋 ±(2^(s−1) ~ 2^s − 1)。')
    HK3_BUL(doc, '**振幅位元** 共 size 個位元，用來區分同一類別裡的哪一個數：正數直接寫二進位；負數寫「正數的各位元反相」（等於 v + 2^size − 1）。')
    HK3_BUL(doc, '**AC 符號** = (run, size) 打包成一個位元組 (run << 4) | size，例如 run = 1、size = 1 是 0x11。Huffman 碼只針對這個位元組；之後再接 size 個振幅位元。')
    HK3_BUL(doc, '**DC 符號** 就是差值的 size（0~11），之後接 size 個振幅位元。')
    v1, v2 = 19, -9
    s1 = int(HK3_bitlen(np.array([abs(v1)]))[0])
    s2 = int(HK3_bitlen(np.array([abs(v2)]))[0])
    dcd = int(blk['dcdiff'])
    s3 = int(HK3_bitlen(np.array([abs(dcd)]))[0])
    HK3_P(doc, '例：+%d 的 size = %d，振幅位元 %s；%d 的 size = %d，振幅位元 %s（9 = %s，反相得 %s）；範例區塊的 DC 差值 %d 的 size = %d，振幅位元 %s。'
          % (v1, s1, HK3_sec06_amp_bits(v1, s1), v2, s2, HK3_sec06_amp_bits(v2, s2), format(9, '04b'), HK3_sec06_amp_bits(v2, s2), dcd, s3, HK3_sec06_amp_bits(dcd, s3)))
    dcf, acf, amp = HK3_symbol_freq(R['dct'][50]['rles'][:1])
    dl = HK3_huffman_lengths(dcf)
    al = HK3_huffman_lengths(acf)
    nb = int(r0['nb'])
    HK3_P(doc, '兩個特殊符號：')
    HK3_BUL(doc, '**EOB = 0x00**：「這個區塊剩下的係數全是 0」。Q = 50 的亮度中，%s 個區塊裡有 %s 個以 EOB 結束（%.1f%%）。' % (HK3_fmt_int(nb), HK3_fmt_int(acf[0]), 100.0 * acf[0] / nb))
    HK3_BUL(doc, '**ZRL = 0xF0**：run 只有 4 個位元，最多表示 15 個 0。若連續 0 超過 15 個，每 16 個 0 先寫一個 ZRL（代表 16 個 0），剩下的再用一般的 (run, size)。'
                 '這張圖 Q = 50 的亮度只出現 %s 次 ZRL。' % HK3_fmt_int(acf[0xF0]))

    # ------------------------------------------------------------------
    HK3_H(doc, '6.5 Huffman 編碼', 2)
    HK3_P(doc, '**直覺**：像摩斯電碼，最常用的字母（E）用最短的碼（一點）。如果符號出現的機率不同，固定長度的碼就浪費了：頻繁出現的符號用短碼、很少出現的用長碼，平均下來更短。'
              '條件是任何一個碼都不能是另一個碼的開頭（**前綴碼**），這樣位元流不需要分隔符號就能唯一解開。Huffman 演算法保證在這個條件下平均長度最短：')
    HK3_BUL(doc, '把所有符號依出現次數排好；每次拿出 **次數最小的兩個**，合併成一個新節點（次數相加）。')
    HK3_BUL(doc, '重複到只剩一個根節點，形成一棵二元樹；左枝記 0、右枝記 1，從根走到葉子經過的位元就是這個符號的碼。次數小的符號離根較遠，碼較長。')
    probs = [0.4, 0.3, 0.2, 0.1]
    tl = HK3_huffman_lengths([int(round(p * 10)) for p in probs])
    avg_toy = float(sum(p * l for p, l in zip(probs, tl)))
    ent_toy = float(-sum(p * np.log2(p) for p in probs))
    HK3_P(doc, '玩具範例：四個符號 A、B、C、D，機率 0.4、0.3、0.2、0.1。先合併最小的 D 與 C（0.3），再與 B 合併（0.6），最後與 A 合併。碼長是 %s，平均長度 %.2f 位元，'
              '比固定長度 2 位元短；機率的熵（理論下界）是 %.3f 位元。' % ('、'.join(str(int(l)) for l in tl), avg_toy, ent_toy))
    HK3_FIG(doc, HK3_sec06_fig_tree(tl, probs), width=4.4, caption=FC('Huffman 樹的玩具範例（左 0、右 1）'))
    HK3_P(doc, '真實的 JPEG 分別為「亮度 DC、亮度 AC、色度 DC、色度 AC」各建一張 Huffman 表（共 4 張）。下面是本圖亮度 AC 在 Q = 50 的實際統計（huff_top），共出現了 %d 種 AC 符號：'
          % R['huff_nsym'])
    tot_ac = float(acf.sum())
    codes = HK3_sec06_canon(al)
    rows = []
    for s, f, l in R['huff_top']:
        if s == 0:
            mean = 'EOB（剩下全是 0）'
        elif s == 0xF0:
            mean = 'ZRL（16 個 0）'
        else:
            lo_, hi_ = 1 << ((s & 15) - 1), (1 << (s & 15)) - 1
            mean = 'run=%d, size=%d（|值| %s）' % (s >> 4, s & 15, ('= %d' % lo_) if lo_ == hi_ else ('%d~%d' % (lo_, hi_)))
        rows.append(['0x%02X' % s, mean, HK3_fmt_int(f), '%.1f%%' % (100.0 * f / tot_ac), str(l), codes.get(s, '?')])
    HK3_TBL(doc, ['符號', '意義', '出現次數', '占比', '碼長', 'Huffman 碼'], rows, widths=[0.6, 2.2, 0.9, 0.7, 0.55, 1.1], size=9,
            caption=TC('亮度 AC、Q = 50 最常出現的 10 個符號與它們的 Huffman 碼（canonical 形式）'))
    pH = acf[acf > 0] / tot_ac
    ent = float(-(pH * np.log2(pH)).sum())
    state.update(acf=acf, al=al, codes=codes, dcd=dcd)
    state.update(dl=dl, ent=ent, rows=rows, s3=s3)


def HK3_sec06_step4(doc, R, state):
    FC, TC, acf, al = state['FC'], state['TC'], state['acf'], state['al']
    blk, codes, dcd, dl = state['blk'], state['codes'], state['dcd'], state['dl']
    ent, pairs, pil_gap, r_ = state['ent'], state['pairs'], state['pil_gap'], state['r_']
    rows, s3, v_ = state['rows'], state['s3'], state['v_']
    HK3_P(doc, '**怎麼讀**：最常見的符號 0x%02X（run=0、size=1，也就是「緊接著一個 ±1」）只要 %d 位元；出現得少的符號碼長可以到 %d 位元。所有符號的 **平均碼長 = %.3f 位元**（huff_avg_len），'
              '而這組機率的熵（理論下界）是 %.3f 位元；Huffman 保證平均碼長小於 熵 + 1。右圖顯示每個符號的碼長大致等於它的資訊量 −log2(p)：機率 1/4 的符號碼長約 2，1/8 約 3。'
              '（這裡的碼是 canonical 形式，只由碼長決定；真實 JPEG 另外規定最長 16 位元且不能用全 1 的碼，對位元數的影響極小。）'
          % (R['huff_top'][0][0], R['huff_top'][0][2], int(al.max()), R['huff_avg_len'], ent))
    HK3_FIG(doc, HK3_sec06_fig_huff(acf, al, R['huff_top']), width=6.3,
            caption=FC('左：最常出現的 AC 符號與碼長。右：每個符號的碼長 vs. 資訊量 −log2(p)（點貼近虛線表示 Huffman 接近最佳）'))

    # ------------------------------------------------------------------
    HK3_H(doc, '6.6 位元組數怎麼算', 2)
    HK3_P(doc, '一個區塊最後變成多少位元？以 6.2 的範例區塊為例，用 Q = 50 亮度的 Huffman 表（上面統計的 DC 表與 AC 表）逐個符號寫出：')
    dcc = HK3_sec06_canon(dl)
    rows = []
    tot_bits = 0
    cat = s3
    c = dcc.get(cat, '?')
    ab = HK3_sec06_amp_bits(dcd, cat)
    rows.append(['DC 差值 %d' % dcd, 'size=%d' % cat, c, ab, str(len(c) + len(ab))])
    tot_bits += len(c) + len(ab)
    for r_, v_ in pairs:
        sz = int(HK3_bitlen(np.array([abs(v_)]))[0])
        zr = r_ // 16
        sym = ((r_ % 16) << 4) | sz
        c = codes.get(sym, '?')
        ab = HK3_sec06_amp_bits(v_, sz)
        nbit = len(c) + len(ab) + zr * len(codes.get(0xF0, ''))
        tot_bits += nbit
        rows.append(['(%d,%d)' % (r_, v_), '0x%02X' % sym, c, ab, str(nbit)])
    if blk['eob']:
        c = codes.get(0, '?')
        rows.append(['EOB', '0x00', c, '', str(len(c))])
        tot_bits += len(c)
    rows.append(['合計', '', '', '', str(tot_bits)])
    HK3_TBL(doc, ['符號', 'DC: size；AC: 符號(hex)', 'Huffman 碼', '振幅位元', '位元數'], rows, widths=[1.2, 1.5, 1.4, 1.1, 0.8], size=8.5,
            caption=TC('範例區塊（亮度，Q = 50）實際輸出的位元'))
    HK3_P(doc, '這個區塊總共 **%d 位元**（約 %.1f 位元組）；未壓縮時 64 個像素 × 8 位元 = 512 位元，壓縮了約 %.1f 倍。這還只是亮度；彩色圖還有 Cb、Cr。'
          % (tot_bits, tot_bits / 8.0, 512.0 / tot_bits))
    HK3_P(doc, '整張圖的位元組數就是把所有區塊、三個通道的位元加起來，再加檔頭。寫成算式（f_s 是符號 s 出現的次數，L_s 是它的 Huffman 碼長，N_amp 是所有振幅位元的總數）：')
    HK3_sec04_eq(doc, ['$N_{@mathrm{bits}} = @sum_{s @in @mathrm{DC}} f_s L_s + @sum_{s @in @mathrm{AC}} f_s L_s + N_{@mathrm{amp}}$',
                 '$N_{@mathrm{bytes}} = @lceil N_{@mathrm{bits}} / 8 @rceil + N_{@mathrm{header}}$'], fontsize=15, dy=0.65, width=5.6)
    HK3_P(doc, '程式（HK3_symbol_bits）就是這樣算：統計 DC size 與 AC (run, size) 符號的次數，用 Huffman 演算法求碼長，再乘起來；'
              '亮度與色度各用自己的 DC / AC 表。這是在記憶體裡直接算位元數，並沒有真的寫出一個 .jpg 檔，但與 PIL（libjpeg）真正輸出的檔案比較（第 8 章），各 Q 的位元組數差距最大約 %.1f%%。' % pil_gap)
    parts = {}
    rows = []
    for Q in R['sweep_Qs']:
        d = R['dct'][Q]
        a, b, c_, e_ = HK3_sec06_breakdown(d)
        hdr_b = HK3_header_bytes(3, d['nsym'])
        parts[Q] = (a / 8.0, b / 8.0, c_ / 8.0, e_ / 8.0, float(hdr_b))
        rows.append([str(Q), HK3_fmt_int(d['bits_payload']), HK3_fmt_int(int(np.ceil(d['bits_payload'] / 8.0))), HK3_fmt_int(hdr_b),
                     HK3_fmt_int(d['bytes']), HK3_fmt_int(d['bytes_zlib']), '+%.0f%%' % (100.0 * (d['bytes_zlib'] / float(d['bytes']) - 1.0))])
    HK3_TBL(doc, ['Q', 'Huffman + 振幅位元數', '⌈位元/8⌉ bytes', '檔頭估計 bytes', '合計 bytes', 'zlib 對照 bytes', 'zlib 比 Huffman 大'], rows,
            widths=[0.4, 1.2, 0.95, 0.9, 0.85, 0.9, 0.95], size=8.5, caption=TC('各 Q 的位元組數計算（三個通道合計）'))
    HK3_FIG(doc, HK3_sec06_fig_break(R, parts), width=6.2,
            caption=FC('檔案大小的組成（各 Q 的百分比）：AC 的 Huffman 碼是最大宗，Q 愈大，AC 振幅位元的比例愈高'))
    pc = {}
    for Q in R['sweep_Qs']:
        tt = float(sum(parts[Q]))
        pc[Q] = [100.0 * x / tt for x in parts[Q]]
    state.update(Q=Q, parts=parts, pc=pc, rows=rows)


def HK3_sec06_step5(doc, R, state):
    Q, TC, parts, pc = state['Q'], state['TC'], state['parts'], state['pc']
    rows = state['rows']
    qa, qb = R['sweep_Qs'][0], R['sweep_Qs'][-1]
    acs = [pc[Q][2] for Q in R['sweep_Qs']]
    HK3_P(doc, '**怎麼讀這張圖**：AC 的 Huffman 碼（含 EOB 與 ZRL）是最大宗，各 Q 都占 %.0f%% 到 %.0f%%。Q 愈大，剩下的非零係數愈大、愈多，需要的 **振幅位元** 愈多，'
              'AC 振幅位元的比例從 Q = %d 的 %.0f%% 增加到 Q = %d 的 %.0f%%。相反地，DC（碼加振幅）只從 %s 增加到 %s bytes（%.1f 倍），整個檔案卻增加了 %.1f 倍，所以 DC 的比例從 %.0f%% 降到 %.0f%%。'
          % (min(acs), max(acs), qa, pc[qa][3], qb, pc[qb][3], HK3_fmt_int(parts[qa][0] + parts[qa][1]), HK3_fmt_int(parts[qb][0] + parts[qb][1]),
             (parts[qb][0] + parts[qb][1]) / (parts[qa][0] + parts[qa][1]), sum(parts[qb]) / sum(parts[qa]),
             pc[qa][0] + pc[qa][1], pc[qb][0] + pc[qb][1]))
    z50 = R['dct'][50]
    HK3_P(doc, '**zlib 對照**：把同樣的 RLE 符號（DC 差值、每區塊符號數、run、value）直接交給 zlib（通用的 LZ77 + Huffman 壓縮）壓縮，Q = 50 得到 %s bytes，比我們針對 JPEG 符號量身訂做的 Huffman 多 %.0f%%。'
              '原因是這個對照只是把符號陣列（值用 16 位元整數存放）交給 zlib 的位元組層級壓縮，沒有利用「run 與 size 合成一個符號」「振幅只需 size 個位元」這類 JPEG 的結構；'
              '專用的熵編碼直接對 (run, size) 符號做 Huffman，再只附上必要的振幅位元，所以比較省。這也是 JPEG 自己訂了一組符號格式與 Huffman 表的原因（zlib 數字只是對照，不是 JPEG 的一部分）。'
          % (HK3_fmt_int(z50['bytes_zlib']), 100.0 * (z50['bytes_zlib'] / float(z50['bytes']) - 1.0)))

    # ------------------------------------------------------------------
    HK3_H(doc, '6.7 JPEG 檔頭', 2)
    fixed = HK3_header_bytes(3, [0, 0, 0, 0], huff=False)
    nsym = z50['nsym']
    dht = sum(21 + n for n in nsym[:4])
    HK3_P(doc, '一個 JPEG 檔除了壓縮資料，還要放解碼需要的資訊（解碼端沒有原圖，也不知道我們用了哪張量化表、哪張 Huffman 表）。彩色 JPEG 的檔頭估計如下（位元組數，Q = 50）：')
    rows = [['SOI（檔案開始）', '2'], ['APP0（JFIF 標記）', '18'], ['DQT（2 張量化表：亮度、色度）', '134'], ['SOF0（影像尺寸、3 個通道、子取樣）', '19'],
            ['SOS（掃描開始，指定各通道用哪張表）', '14'], ['EOI（檔案結束）', '2'], ['固定部分小計', str(fixed)],
            ['DHT × 4（每張 21 + 符號數）：符號數 %s' % ', '.join(str(n) for n in nsym[:4]), str(dht)],
            ['檔頭合計', str(fixed + dht)]]
    HK3_TBL(doc, ['區段', 'bytes'], rows, widths=[4.2, 0.9], size=9, caption=TC('JPEG 檔頭的估計（HK3_header_bytes）'))
    HK3_P(doc, '說明：每張 DQT 的長度欄是 67（1 + 64 + 2），再加上 2 位元組的標記實際是 69 位元組，程式估計用 67，兩張共差 4 位元組，可忽略；其餘各段大小與標準一致。', size=10)
    HK3_P(doc, '檔頭是固定成本：Q = 5 時檔頭約占總檔案的 %.1f%%，Q = 90 時只占 %.1f%%。熵編碼資料中的 0xFF 位元組補 0x00（byte stuffing）等小細節沒有計入，影響很小。'
          % (100.0 * parts[5][4] / R['dct'][5]['bytes'] if 5 in parts else 0.0, 100.0 * parts[90][4] / R['dct'][90]['bytes'] if 90 in parts else 0.0))
    HK3_P(doc, '**小結**：量化把係數變成少數的小整數與大量的 0；zigzag + RLE 把 0 縮短；DC 差值讓平均亮度便宜；Huffman 讓常見符號變短。把這些位元寫進檔案，就是壓縮檔；'
              '下一章看解碼端如何由這些位元一步步還原影像，並用 PSNR 評量還原得多好。')


def HK3_docsec_06(doc, R):
    state = {}
    HK3_sec06_step1(doc, R, state)
    HK3_sec06_step2(doc, R, state)
    HK3_sec06_step3(doc, R, state)
    HK3_sec06_step4(doc, R, state)
    HK3_sec06_step5(doc, R, state)
