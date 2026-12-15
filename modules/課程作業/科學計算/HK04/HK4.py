"""HK4 小波轉換影像邊緣偵測（iPLoT 互動頁面版）。

計算與畫圖的函式（HK4_ 開頭）是從原本交出去的 HK4.txt 逐行搬過來的，沒有改；
只有原本 tkinter 的視窗換成最下面「畫面」那一段（CONTROLS、ACTIONS 與各個動作）。
PDF 報告（Doc3）已經先編好放在 HK4Space/HK4.pdf，這裡只負責打開它。"""
import os
import time
import types
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.figure import Figure

# 【關鍵】指定 Mac 內建支援中文的字型，避免 Mac 上出現方塊亂碼（圖裡的文字都用英文，不受影響）
matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'PingFang TC', 'Microsoft JhengHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False  # 正確顯示負號

HK4_SPACE = Path(__file__).resolve().parent / 'HK4Space'

# ---------------- 1. 計算（原檔照搬） ----------------
####################################################################
### 小波核心（只用 numpy）：濾波器、離散小波轉換、邊緣偵測與對照方法
####################################################################
# 約定（全檔一致）：
#  - 低通濾波器 h 取「正交正規化」：sum(h)=sqrt(2)、sum(h^2)=1；高通 g_k = (-1)^k h_{L-1-k}
#  - 兩尺度方程式用 c_k = sqrt(2) h_k（sum(c)=2）：phi(x) = sum c_k phi(2x-k)，psi(x) = sum d_k phi(2x-k)，d_k = sqrt(2) g_k
#  - 分析 a[n] = sum_k h_k x[2n+k]（相關），合成 x[m] = sum_n h_{m-2n} a[n] + g_{m-2n} d[n]
#  - 二維：LL 兩個方向都低通；LH = 水平方向低通、垂直方向高通 = 水平細節（對水平邊緣有反應，相當於 y 方向梯度）；
#          HL = 水平方向高通、垂直方向低通 = 垂直細節（對垂直邊緣有反應，相當於 x 方向梯度）；HH = 對角細節

def HK4_daub(N):
    # Daubechies 濾波器（N 個消失矩，長度 2N）：譜分解 —— P(y) = sum_k C(N-1+k,k) y^k，y = sin^2(w/2)，
    # 把 P 的根換成 z 平面（z + 1/z = 2 - 4y）取單位圓內的根，再乘上 (1+z^-1)^N
    from math import comb
    if N == 1:
        return np.array([1.0, 1.0]) / np.sqrt(2.0)
    p = [comb(N - 1 + k, k) for k in range(N)]
    ys = np.roots(p[::-1])
    a = np.array([1.0 + 0j])
    for _ in range(N):
        a = np.convolve(a, [1.0, 1.0])
    for y in ys:
        b = 2.0 - 4.0 * y
        d = np.sqrt(b * b - 4.0 + 0j)
        z1 = (b + d) / 2.0
        z2 = (b - d) / 2.0
        zj = z1 if abs(z1) < abs(z2) else z2
        a = np.convolve(a, [1.0, -zj])
    h = np.real(a)
    h = h * np.sqrt(2.0) / h.sum()
    return h.copy()                            # 與 Daubechies 原書的順序一致：db2 = [0.483, 0.837, 0.224, -0.129]

HK4_WAVELETS = ['Haar', 'db2', 'db3']

def HK4_wavelet(name):
    # 回傳 (h, g)：低通與高通濾波器（正交正規化）
    N = {'Haar': 1, 'db1': 1, 'db2': 2, 'db3': 3, 'db4': 4}[name]
    h = HK4_daub(N)
    L = len(h)
    g = np.array([(-1.0) ** k * h[L - 1 - k] for k in range(L)])
    return h, g

def HK4_shift_dot(a, b, s):
    # sum_k a_k b_{k+s}（超出範圍的項為 0）
    L = len(a)
    t = 0.0
    for k in range(L):
        if 0 <= k + s < len(b):
            t += a[k] * b[k + s]
    return t

def HK4_check_filters(h, g):
    # 正交條件與消失矩的檢查；回傳每一項的殘差（理論上都是 0）
    L = len(h)
    sh = max(abs(HK4_shift_dot(h, h, 2 * m) - (1.0 if m == 0 else 0.0)) for m in range(-L // 2, L // 2 + 1))
    sg = max(abs(HK4_shift_dot(g, g, 2 * m) - (1.0 if m == 0 else 0.0)) for m in range(-L // 2, L // 2 + 1))
    shg = max(abs(HK4_shift_dot(h, g, 2 * m)) for m in range(-L // 2, L // 2 + 1))
    k = np.arange(L)
    vm = 0
    for mm in range(L):
        if abs(np.sum(g * k ** mm)) < 1e-8 * max(1.0, np.sum(np.abs(g) * k ** mm)):
            vm += 1
        else:
            break
    return {'sum_h': float(h.sum()), 'sum_h_err': float(abs(h.sum() - np.sqrt(2.0))),
            'sum_h2_err': float(abs(np.sum(h * h) - 1.0)),
            'sum_hg': float(abs(np.sum(h * g))), 'sum_g': float(abs(g.sum())),
            'shift_hh': float(sh), 'shift_gg': float(sg), 'shift_hg': float(shg), 'vanishing_moments': int(vm)}

####################################################################
### 一維分析 / 合成（週期延伸）
####################################################################
def HK4_analysis_axis(x, f, axis):
    # a[n] = sum_k f_k x[(2n+k) mod M]：沿著 axis 做相關後降取樣（取偶數位置）
    M = x.shape[axis]
    idx = np.arange(0, M, 2)
    out = 0.0
    for k, fk in enumerate(f):
        out = out + fk * np.take(x, (idx + k) % M, axis=axis)
    return out

def HK4_synthesis_axis(a, f, axis):
    # 分析的轉置（逆運算）：升取樣（補 0）後用 f 做合成
    shape = list(a.shape)
    shape[axis] = 2 * shape[axis]
    up = np.zeros(shape)
    sl = [slice(None)] * a.ndim
    sl[axis] = slice(0, None, 2)
    up[tuple(sl)] = a
    out = 0.0
    for k, fk in enumerate(f):
        out = out + fk * np.roll(up, k, axis=axis)
    return out

def HK4_dwt2(x, h, g):
    # 二維可分離小波轉換一層：先沿水平方向、再沿垂直方向
    Lc = HK4_analysis_axis(x, h, 1)
    Hc = HK4_analysis_axis(x, g, 1)
    LL = HK4_analysis_axis(Lc, h, 0)
    LH = HK4_analysis_axis(Lc, g, 0)
    HL = HK4_analysis_axis(Hc, h, 0)
    HH = HK4_analysis_axis(Hc, g, 0)
    return LL, LH, HL, HH

def HK4_idwt2(LL, LH, HL, HH, h, g):
    Lc = HK4_synthesis_axis(LL, h, 0) + HK4_synthesis_axis(LH, g, 0)
    Hc = HK4_synthesis_axis(HL, h, 0) + HK4_synthesis_axis(HH, g, 0)
    return HK4_synthesis_axis(Lc, h, 1) + HK4_synthesis_axis(Hc, g, 1)

def HK4_wavedec2(x, h, g, J):
    # 多層分解（尺寸必須是 2^J 的倍數）。回傳 LL_J 與 [(LH_1,HL_1,HH_1), ..., (LH_J,HL_J,HH_J)]
    details = []
    a = x
    for _ in range(J):
        a, LH, HL, HH = HK4_dwt2(a, h, g)
        details.append((LH, HL, HH))
    return a, details

def HK4_waverec2(a, details, h, g):
    for LH, HL, HH in reversed(details):
        a = HK4_idwt2(a, LH, HL, HH, h, g)
    return a

def HK4_swt2_level(a, h, g, j):
    # 不降取樣的小波轉換（à trous）一層：濾波器每個係數之間插入 2^(j-1)-1 個 0，週期延伸
    step = 2 ** (j - 1)
    def corr(x, f, axis):
        out = 0.0
        for k, fk in enumerate(f):
            out = out + fk * np.roll(x, -k * step, axis=axis)
        return out
    Lc = corr(a, h, 1)
    Hc = corr(a, g, 1)
    return corr(Lc, h, 0), corr(Lc, g, 0), corr(Hc, h, 0), corr(Hc, g, 0)

####################################################################
### 補邊（對稱延伸）與裁回
####################################################################
def HK4_pad_symmetric(img, J, L, undecimated=False):
    # 先在四邊做對稱延伸（邊緣的鏡射），讓週期延伸造成的環繞假邊緣只出現在影像外面；
    # 再把右邊與下面補到 2^J 的倍數。回傳 (補邊後的陣列, (上邊界, 左邊界, 原高, 原寬))
    H, W = img.shape
    m = (L - 1) * (2 ** J if not undecimated else 2 ** J - 1)
    if not undecimated:
        m = int(np.ceil(m / 2.0 ** J)) * 2 ** J
    p = np.pad(img, ((m, m), (m, m)), mode='symmetric')
    if not undecimated:
        ph = (-p.shape[0]) % (2 ** J)
        pw = (-p.shape[1]) % (2 ** J)
        p = np.pad(p, ((0, ph), (0, pw)), mode='symmetric')
    return p, (m, m, H, W)

def HK4_pad_zero(img, J):
    # 只補 0 到 2^J 的倍數（驗證能量守恆用：補的 0 不增加能量）
    H, W = img.shape
    ph = (-H) % (2 ** J)
    pw = (-W) % (2 ** J)
    return np.pad(img, ((0, ph), (0, pw)), mode='constant')

def HK4_resize_bilinear(a, shape):
    # 雙線性放大（像素中心對齊）。用在把 DWT 各層的梯度放大回原尺寸
    H0, W0 = a.shape
    H1, W1 = shape
    def idx(n0, n1):
        s = (np.arange(n1) + 0.5) * n0 / float(n1) - 0.5
        s = np.clip(s, 0, n0 - 1)
        i0 = np.floor(s).astype(int)
        i1 = np.minimum(i0 + 1, n0 - 1)
        return i0, i1, s - i0
    r0, r1, rw = idx(H0, H1)
    c0, c1, cw = idx(W0, W1)
    top = a[r0][:, c0] * (1 - cw) + a[r0][:, c1] * cw
    bot = a[r1][:, c0] * (1 - cw) + a[r1][:, c1] * cw
    return top * (1 - rw)[:, None] + bot * rw[:, None]

####################################################################
### 小波模極大值邊緣偵測（Mallat）
####################################################################
HK4_FUSIONS = ['乘積 Product', '加權和 Weighted', '最細層 Finest']
HK4_TRANSFORMS = ['DWT 降取樣', 'SWT 不降取樣']

def HK4_nms(M, theta):
    # 非極大值抑制：沿梯度方向（量化成 4 個方向）只保留局部最大值，使邊緣變成 1 像素寬
    a = np.mod(theta, np.pi)
    sector = np.floor((a + np.pi / 8.0) / (np.pi / 4.0)).astype(int) % 4   # 0:水平梯度 1:45度 2:垂直梯度 3:135度
    Mp = np.pad(M, 1, mode='constant')
    c = Mp[1:-1, 1:-1]
    left, right = Mp[1:-1, :-2], Mp[1:-1, 2:]
    up, down = Mp[:-2, 1:-1], Mp[2:, 1:-1]
    ul, dr = Mp[:-2, :-2], Mp[2:, 2:]
    ur, dl = Mp[:-2, 2:], Mp[2:, :-2]
    n1 = np.where(sector == 0, left, np.where(sector == 1, ul, np.where(sector == 2, up, ur)))
    n2 = np.where(sector == 0, right, np.where(sector == 1, dr, np.where(sector == 2, down, dl)))
    keep = (c >= n1) & (c >= n2) & (c > 0)
    out = np.where(keep, c, 0.0)
    out[0, :] = 0
    out[-1, :] = 0
    out[:, 0] = 0
    out[:, -1] = 0
    return out

def HK4_hysteresis(N, hi, lo):
    # 雙門檻：>= hi*max 的是強邊緣；>= lo*max 的弱邊緣只有和強邊緣（8 連通）相連才保留
    mx = float(N.max())
    if mx <= 0:
        return np.zeros(N.shape, dtype=bool)
    lo = min(lo, hi)
    strong = N >= hi * mx
    weak = N >= lo * mx
    edge = strong.copy()
    for _ in range(N.shape[0] + N.shape[1]):
        p = np.pad(edge, 1, mode='constant')
        dil = np.zeros_like(edge)
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                dil |= p[dy:dy + edge.shape[0], dx:dx + edge.shape[1]]
        new = dil & weak
        if np.array_equal(new, edge):
            break
        edge = new
    return edge

def HK4_equiv_filters(h, g, J):
    # 第 j 層的等效濾波器（把前面各層的低通濾波器「補 0 放大」後串接起來）：
    # 第 j 層細節係數 d_j[n] = sum_i G_j[i] x[2^j n + i]，近似係數 a_j[n] = sum_i H_j[i] x[2^j n + i]
    Hs, Gs = [], []
    Hprev = np.array([1.0])
    for j in range(1, J + 1):
        up = 2 ** (j - 1)
        def upsample(f):
            o = np.zeros((len(f) - 1) * up + 1)
            o[::up] = f
            return o
        G = np.convolve(upsample(g), Hprev)
        Hn = np.convolve(upsample(h), Hprev)
        Gs.append(G)
        Hs.append(Hn)
        Hprev = Hn
    return Hs, Gs

def HK4_edge_delay(G):
    # 階躍邊緣（x[i]=1 當 i>=s）的響應是 T(s-m) = sum_{i>=s-m} G[i]；|T| 最大的位置 u* 就是「邊緣相對於視窗起點的位置」。
    # 對稱濾波器（Haar）u* 剛好在視窗中間；Daubechies 不對稱，u* 會偏，所以要補償
    T = np.array([G[u:].sum() for u in range(len(G))])
    return int(np.argmax(np.abs(T)))

def HK4_center_of_mass(H):
    i = np.arange(len(H))
    return float(np.sum(i * H * H) / np.sum(H * H))

def HK4_wavelet_maps(gray, name='db2', J=2, transform='DWT 降取樣', compensate=True):
    # 小波轉換並取出每一層的梯度分量（已放大回原尺寸、做過延遲補償並裁回影像範圍）。
    # 回傳字典：levels = [(gx_j, gy_j, M_j)]，coefs = 每層的子帶（拼貼圖用）
    h, g = HK4_wavelet(name)
    undec = transform.startswith('SWT')
    p, (t, l, H, W) = HK4_pad_symmetric(gray.astype(np.float64), J, len(h), undec)
    Hs, Gs = HK4_equiv_filters(h, g, J)
    levels = []
    coefs = []
    shifts = []
    a = p
    for j in range(1, J + 1):
        if undec:
            a2, LH, HL, HH = HK4_swt2_level(a, h, g, j)
            gx, gy = HL, LH                                   # 垂直細節 = x 方向梯度，水平細節 = y 方向梯度
            d0, c0 = 1, 0.0
        else:
            a2, LH, HL, HH = HK4_dwt2(a, h, g)
            gx = HK4_resize_bilinear(HL, p.shape)
            gy = HK4_resize_bilinear(LH, p.shape)
            d0, c0 = 2 ** (j - 1), 2 ** (j - 1) - 0.5
        coefs.append((a2, LH, HL, HH))
        a = a2
        dg = HK4_edge_delay(Gs[j - 1]) - d0                   # 沿著濾波（求導）方向要移回去幾個像素
        dh = int(round(HK4_center_of_mass(Hs[j - 1]) - c0))   # 垂直於它的平滑方向要移幾個像素
        if not compensate:
            dg, dh = 0, 0
        shifts.append((dg, dh))
        gx = np.roll(np.roll(gx, dg, axis=1), dh, axis=0)
        gy = np.roll(np.roll(gy, dg, axis=0), dh, axis=1)
        levels.append((gx[t:t + H, l:l + W], gy[t:t + H, l:l + W]))
    out = [(gx, gy, np.sqrt(gx * gx + gy * gy)) for gx, gy in levels]
    return {'levels': out, 'coefs': coefs, 'pad': (t, l, H, W), 'h': h, 'g': g, 'undec': undec, 'J': J, 'shifts': shifts}

def HK4_fuse(maps, fusion='乘積 Product'):
    # 把各層（已正規化）的梯度強度結合起來；方向用各層梯度向量（除以各層最大值）的和
    lv = maps['levels']
    J = len(lv)
    Mn = []
    gxs = 0.0
    gys = 0.0
    for gx, gy, M in lv:
        s = max(float(M.max()), 1e-12)
        Mn.append(M / s)
        gxs = gxs + gx / s
        gys = gys + gy / s
    if fusion.startswith('乘'):
        F = np.ones_like(Mn[0])
        for m in Mn:
            F = F * m
        F = F ** (1.0 / J)                         # 幾何平均：只有各層都有反應的地方才大
    elif fusion.startswith('加'):
        w = np.array([2.0 ** (-j) for j in range(J)])
        w = w / w.sum()
        F = sum(w[j] * Mn[j] for j in range(J))    # 越細的層權重越大
    else:
        F = Mn[0]
    return F, np.arctan2(gys, gxs), Mn

def HK4_edges_wavelet(gray, name='db2', J=2, transform='DWT 降取樣', fusion='乘積 Product', hi=0.30, lo=0.10, maps=None):
    # 完整流程：小波轉換 -> 各層梯度 -> 多尺度結合 -> 非極大值抑制 -> 雙門檻
    if maps is None:
        maps = HK4_wavelet_maps(gray, name, J, transform)
    F, theta, Mn = HK4_fuse(maps, fusion)
    N = HK4_nms(F, theta)
    E = HK4_hysteresis(N, hi, lo)
    return {'mag': F, 'theta': theta, 'nms': N, 'edges': E, 'levels': Mn, 'maps': maps}

####################################################################
### 子帶拼貼圖
####################################################################
def HK4_mosaic(maps, show_max_levels=3):
    # 把各層子帶拼成金字塔圖（左上 LL_J，其餘是各層的 LH / HL / HH 細節，取絕對值後拉伸）
    t, l, H, W = maps['pad']
    J = maps['J']
    coefs = maps['coefs']
    def stretch(a):
        a = np.abs(a)
        s = np.percentile(a, 99.0)
        return np.clip(a / max(s, 1e-12), 0, 1)
    if maps['undec']:
        tiles = []
        for j in range(J):
            a, LH, HL, HH = coefs[j]
            row = [a[t:t + H, l:l + W] / 255.0] + [stretch(x[t:t + H, l:l + W]) for x in (LH, HL, HH)]
            tiles.append(np.concatenate(row, axis=1))
        return np.clip(np.concatenate(tiles, axis=0), 0, 1)
    sizes = []
    for j in range(1, J + 1):
        sizes.append((int(np.ceil(H / 2.0 ** j)), int(np.ceil(W / 2.0 ** j))))
    h1, w1 = sizes[0]
    canvas = np.zeros((2 * h1 + 1, 2 * w1 + 1))
    for j in range(1, J + 1):
        a, LH, HL, HH = coefs[j - 1]
        hj, wj = sizes[j - 1]
        tj, lj = t // 2 ** j, l // 2 ** j
        def crop(x):
            return x[tj:tj + hj, lj:lj + wj]
        canvas[hj:hj + crop(LH).shape[0], 0:crop(LH).shape[1]] = stretch(crop(LH))
        canvas[0:crop(HL).shape[0], wj:wj + crop(HL).shape[1]] = stretch(crop(HL))
        canvas[hj:hj + crop(HH).shape[0], wj:wj + crop(HH).shape[1]] = stretch(crop(HH))
    aJ = coefs[J - 1][0]
    tj, lj = t // 2 ** J, l // 2 ** J
    aJc = aJ[tj:tj + sizes[J - 1][0], lj:lj + sizes[J - 1][1]]
    aJc = (aJc - aJc.min()) / max(aJc.max() - aJc.min(), 1e-12)
    canvas[0:aJc.shape[0], 0:aJc.shape[1]] = aJc
    return canvas

####################################################################
### 驗證：完美重建、能量守恆、濾波器條件
####################################################################
def HK4_verify(gray, name='db2', J=2):
    h, g = HK4_wavelet(name)
    gray = gray.astype(np.float64)
    out = {'name': name, 'J': J, 'filter': HK4_check_filters(h, g)}
    # (a) 對稱延伸補邊（實際邊緣偵測用的補法）：DWT 再 IDWT，裁回原尺寸
    p, (t, l, H, W) = HK4_pad_symmetric(gray, J, len(h))
    a, det = HK4_wavedec2(p, h, g, J)
    rec = HK4_waverec2(a, det, h, g)
    out['pr_err_sym'] = float(np.abs(rec[t:t + H, l:l + W] - gray).max())
    out['pad_shape'] = p.shape
    # (b) 只補 0（能量守恆用）：子帶能量總和 = 原圖能量
    z = HK4_pad_zero(gray, J)
    a, det = HK4_wavedec2(z, h, g, J)
    rec = HK4_waverec2(a, det, h, g)
    out['pr_err_zero'] = float(np.abs(rec[:H, :W] - gray).max())
    e_sub = float(np.sum(a * a)) + sum(float(np.sum(x * x)) for d in det for x in d)
    e_img = float(np.sum(gray * gray))
    out['energy_img'] = e_img
    out['energy_sub'] = e_sub
    out['energy_rel_err'] = abs(e_sub - e_img) / e_img
    out['energy_by_band'] = [float(np.sum(a * a))] + [float(np.sum(x * x)) for d in det for x in d]
    return out

####################################################################
### 小波的尺度函數 phi 與小波函數 psi（cascade 疊代）
####################################################################
def HK4_cascade_init(name, n=5):
    h, g = HK4_wavelet(name)
    c = np.sqrt(2.0) * h
    d = np.sqrt(2.0) * g
    L = len(c)
    S = L - 1                       # 支撐長度（支撐區間 [0, S]）
    N = 2 ** n
    x = np.arange(S * N) / float(N)
    phi = np.zeros(S * N)
    phi[:N] = 1.0                   # 起點：phi_0 = 區間 [0,1) 的特徵函數
    return {'c': c, 'd': d, 'L': L, 'S': S, 'N': N, 'x': x, 'phi': phi}

def HK4_cascade_step(st):
    # phi_{m+1}(x) = sum_k c_k phi_m(2x-k)（格點 x_i = i/N，所以 2x_i - k 對應的索引是 2i - kN）
    phi = st['phi']
    n = len(phi)
    i2 = 2 * np.arange(n)
    new = np.zeros(n)
    for k, ck in enumerate(st['c']):
        idx = i2 - k * st['N']
        ok = (idx >= 0) & (idx < n)
        new[ok] += ck * phi[idx[ok]]
    st['phi'] = new
    return new

def HK4_cascade_psi(st):
    phi = st['phi']
    n = len(phi)
    i2 = 2 * np.arange(n)
    psi = np.zeros(n)
    for k, dk in enumerate(st['d']):
        idx = i2 - k * st['N']
        ok = (idx >= 0) & (idx < n)
        psi[ok] += dk * phi[idx[ok]]
    return psi

####################################################################
### 影像工具：灰階、濾波、梯度
####################################################################
def HK4_to_gray(rgb):
    a = np.asarray(rgb, dtype=np.float64)
    if a.ndim == 2:
        return a
    return 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]

def HK4_corr2(x, k):
    # 2D 相關（對稱延伸邊界），k 是小的奇數尺寸核
    ky, kx = k.shape
    py, px = ky // 2, kx // 2
    p = np.pad(x, ((py, py), (px, px)), mode='symmetric')
    out = np.zeros_like(x, dtype=np.float64)
    for i in range(ky):
        for j in range(kx):
            out += k[i, j] * p[i:i + x.shape[0], j:j + x.shape[1]]
    return out

def HK4_gauss_kernel(sigma):
    r = max(int(np.ceil(3 * sigma)), 1)
    t = np.arange(-r, r + 1)
    k = np.exp(-t * t / (2.0 * sigma * sigma))
    return k / k.sum()

def HK4_gauss(x, sigma):
    k = HK4_gauss_kernel(sigma)
    r = len(k) // 2
    p = np.pad(x, ((r, r), (0, 0)), mode='symmetric')
    y = sum(k[i] * p[i:i + x.shape[0], :] for i in range(len(k)))
    p = np.pad(y, ((0, 0), (r, r)), mode='symmetric')
    return sum(k[i] * p[:, i:i + x.shape[1]] for i in range(len(k)))

HK4_SOBEL_X = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=float)
HK4_SOBEL_Y = HK4_SOBEL_X.T.copy()
HK4_PREWITT_X = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=float)
HK4_PREWITT_Y = HK4_PREWITT_X.T.copy()

####################################################################
### 對照方法（全部自己用 numpy 寫）：每個方法回傳 (強度圖 M, 非極大值抑制後 N)，再用同一組門檻做 hysteresis
####################################################################
HK4_METHODS = ['Wavelet 小波', 'Wavelet 另一轉換', 'Sobel', 'Prewitt', 'LoG', 'Canny', 'Haar-1 模板']

def HK4_method_par(method, par):
    # 'Wavelet 另一轉換'：同樣的小波與層數，但把 DWT 換成 SWT（或相反），方便比較降取樣的影響
    if method == 'Wavelet 另一轉換':
        other = 'SWT 不降取樣' if par['transform'].startswith('DWT') else 'DWT 降取樣'
        return dict(par, transform=other)
    return par

def HK4_is_wavelet(method):
    return method.startswith('Wavelet')

def HK4_grad_method(gray, kx, ky, sigma=0.0):
    x = gray.astype(np.float64)
    if sigma > 0:
        x = HK4_gauss(x, sigma)
    gx = HK4_corr2(x, kx)
    gy = HK4_corr2(x, ky)
    M = np.sqrt(gx * gx + gy * gy)
    return M, HK4_nms(M, np.arctan2(gy, gx))

def HK4_log_method(gray, sigma=1.4):
    # Laplacian of Gaussian：高斯平滑後取 Laplacian，邊緣在零交越處；強度用零交越兩側的差
    x = HK4_gauss(gray.astype(np.float64), sigma)
    lap = HK4_corr2(x, np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=float))
    S = np.zeros_like(lap)
    p = np.pad(lap, 1, mode='edge')
    for dy, dx in ((0, 1), (1, 0)):
        a = lap
        b = p[1 + dy:1 + dy + lap.shape[0], 1 + dx:1 + dx + lap.shape[1]]
        zc = (a * b) < 0
        strength = np.abs(a - b)
        S = np.maximum(S, np.where(zc, strength, 0.0))
    return S, S

def HK4_haar1_single(gray):
    # 模板的做法：單層 Haar、sqrt(LH^2+HL^2)、正規化、放大回原尺寸（case-2 與 Haar-1 方法共用；還沒做 clip）
    g = gray.astype(np.float64)
    H, W = g.shape
    g = g[:H - H % 2, :W - W % 2]                  # 奇數尺寸時丟掉最後一列/行
    A, B, C, D = g[0::2, 0::2], g[0::2, 1::2], g[1::2, 0::2], g[1::2, 1::2]
    LL = (A + B + C + D) / 2.0
    LH = (A + B - C - D) / 2.0                     # 水平細節（上下相減）
    HL = (A - B + C - D) / 2.0                     # 垂直細節（左右相減）
    HH = (A - B - C + D) / 2.0
    M = np.sqrt(LH * LH + HL * HL)
    M = (M - M.min()) / max(M.max() - M.min(), 1e-12) * 255.0     # 正規化到 0~255（原本 cv2.normalize）
    from PIL import Image
    big = np.array(Image.fromarray(M.astype(np.float32), mode='F').resize((W, H), Image.BICUBIC))   # 放大回原尺寸（原本 cv2.resize）
    return LL, LH, HL, HH, M, big

def HK4_haar1_method(gray):
    # 只做門檻，沒有非極大值抑制
    big = np.clip(HK4_haar1_single(gray)[5], 0, None)
    return big, big

def HK4_run_method(name, gray, par):
    # par：dict(wavelet=, J=, transform=, fusion=, hi=, lo=)；回傳 dict(mag, nms, edges)
    hi, lo = par['hi'], par['lo']
    if HK4_is_wavelet(name):
        par = HK4_method_par(name, par)
        r = HK4_edges_wavelet(gray, par['wavelet'], par['J'], par['transform'], par['fusion'], hi, lo)
        return {'mag': r['mag'], 'nms': r['nms'], 'edges': r['edges']}
    if name == 'Sobel':
        M, N = HK4_grad_method(gray, HK4_SOBEL_X, HK4_SOBEL_Y)
    elif name == 'Prewitt':
        M, N = HK4_grad_method(gray, HK4_PREWITT_X, HK4_PREWITT_Y)
    elif name == 'Canny':
        M, N = HK4_grad_method(gray, HK4_SOBEL_X, HK4_SOBEL_Y, sigma=par.get('canny_sigma', 1.4))
    elif name == 'LoG':
        M, N = HK4_log_method(gray, par.get('log_sigma', 1.4))
    else:
        M, N = HK4_haar1_method(gray)
        mx = float(N.max())
        return {'mag': M / max(mx, 1e-12), 'nms': N, 'edges': N >= hi * mx}
    mx = float(M.max())
    return {'mag': M / max(mx, 1e-12), 'nms': N, 'edges': HK4_hysteresis(N, hi, lo)}

####################################################################
### 合成測試圖、雜訊、定量評估（precision / recall / F1，容忍 1 像素）
####################################################################
def HK4_synth(n=128):
    # 已知邊緣位置的測試圖：圓 + 正方形 + 斜線（細長的斜條）。回傳 (影像 0~255, 邊緣真值 bool)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    disk = (xx - 0.31 * n) ** 2 + (yy - 0.35 * n) ** 2 <= (0.17 * n) ** 2
    square = (np.abs(xx - 0.72 * n) <= 0.15 * n) & (np.abs(yy - 0.30 * n) <= 0.15 * n)
    x0, y0, x1, y1 = 0.12 * n, 0.80 * n, 0.88 * n, 0.58 * n
    dx, dy = x1 - x0, y1 - y0
    ln = np.hypot(dx, dy)
    t = ((xx - x0) * dx + (yy - y0) * dy) / ln ** 2
    dist = np.abs((xx - x0) * dy - (yy - y0) * dx) / ln
    bar = (t >= 0) & (t <= 1) & (dist <= 2.5)
    img = np.full((n, n), 40.0)
    img[disk] = 200.0
    img[square] = 130.0
    img[bar] = 250.0
    img = HK4_gauss(img, 0.8)
    gt = np.zeros((n, n), dtype=bool)
    for m in (disk, square, bar):
        p = np.pad(m, 1, mode='constant')
        inner = m & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        gt |= inner
    return img, gt

def HK4_add_noise(img, sigma, seed=0):
    if sigma <= 0:
        return img.copy()
    rng = np.random.default_rng(seed)
    return img + sigma * rng.standard_normal(img.shape)

def HK4_dilate(b, tol=1):
    p = np.pad(b, tol, mode='constant')
    out = np.zeros_like(b)
    for dy in range(2 * tol + 1):
        for dx in range(2 * tol + 1):
            out |= p[dy:dy + b.shape[0], dx:dx + b.shape[1]]
    return out

def HK4_prf(edges, gt, tol=1):
    # precision = 偵測到的邊緣像素中，距離真值邊緣 <= tol 的比例；recall = 真值邊緣中，距離偵測結果 <= tol 的比例
    ne, ng = int(edges.sum()), int(gt.sum())
    if ne == 0:
        return 0.0, 0.0, 0.0
    prec = float((edges & HK4_dilate(gt, tol)).sum()) / ne
    rec = float((gt & HK4_dilate(edges, tol)).sum()) / max(ng, 1)
    f1 = 0.0 if prec + rec == 0 else 2 * prec * rec / (prec + rec)
    return prec, rec, f1

HK4_THR_GRID = [0.04, 0.07, 0.10, 0.15, 0.22, 0.32, 0.45, 0.65]

def HK4_best_f1(method, noisy, gt, par):
    # 這個方法在各個高門檻（低門檻 = 0.4 倍）下的最佳 F1：讓每個方法都有公平的機會
    best = (0.0, 0.0, 0.0, None)
    if HK4_is_wavelet(method):
        par = HK4_method_par(method, par)
        maps = HK4_wavelet_maps(noisy, par['wavelet'], par['J'], par['transform'])
        F, th, _ = HK4_fuse(maps, par['fusion'])
        M, N = F, HK4_nms(F, th)
    elif method == 'Sobel':
        M, N = HK4_grad_method(noisy, HK4_SOBEL_X, HK4_SOBEL_Y)
    elif method == 'Prewitt':
        M, N = HK4_grad_method(noisy, HK4_PREWITT_X, HK4_PREWITT_Y)
    elif method == 'Canny':
        M, N = HK4_grad_method(noisy, HK4_SOBEL_X, HK4_SOBEL_Y, sigma=par.get('canny_sigma', 1.4))
    elif method == 'LoG':
        M, N = HK4_log_method(noisy, par.get('log_sigma', 1.4))
    else:
        M, N = HK4_haar1_method(noisy)
    for hi in HK4_THR_GRID:
        if method.startswith('Haar-1'):
            E = N >= hi * float(N.max())
        else:
            E = HK4_hysteresis(N, hi, 0.4 * hi)
        p, r, f = HK4_prf(E, gt)
        if f > best[2]:
            best = (p, r, f, hi)
    return best

def HK4_noise_point(method, img, gt, sigma, par, seeds=(0, 1, 2)):
    # 一個方法在一個雜訊強度下：每個亂數種子取最佳門檻的 (precision, recall, F1)，再對種子平均
    P, Rr, F = [], [], []
    for sd in seeds:
        p, r, f, _ = HK4_best_f1(method, HK4_add_noise(img, sigma, sd), gt, par)
        P.append(p)
        Rr.append(r)
        F.append(f)
    return float(np.mean(P)), float(np.mean(Rr)), float(np.mean(F))

####################################################################
### 影像載入與報告資料（GUI 與 PDF 說明共用）
####################################################################
HK4_IMGNAME = 'input02.jpg'
if not 'HK4_IMG' in globals():
    HK4_IMG = {'path': None, 'arr': None}


def HK4_load_image():
    # 讀成 (H,W,3) uint8 的 RGB 陣列；讀過一次就快取。固定用 HK4Space/input02.jpg（原本找不到時會跳選檔視窗）
    if HK4_IMG['arr'] is not None and HK4_IMG['path'] and os.path.isfile(HK4_IMG['path']):
        return HK4_IMG['arr'], HK4_IMG['path']
    from PIL import Image
    p = str(HK4_SPACE / HK4_IMGNAME)
    if not os.path.isfile(p):
        return None, None
    arr = np.array(Image.open(p).convert('RGB'))
    HK4_IMG['arr'] = arr
    HK4_IMG['path'] = p
    return arr, p


HK4_SIGMAS = [0, 10, 20, 30, 40, 50, 60]


# ---------------- 2. 畫圖（原檔照搬） ----------------
def HK4_par_text(par, sigma):
    return '%s  J=%d  %s  %s  hi=%.2f lo=%.2f  sigma=%g' % (par['wavelet'], par['J'], par['transform'][:3], par['fusion'].split()[-1], par['hi'], par['lo'], sigma)

def HK4_noisy_gray(img, sigma):
    # 灰階（0.299R+0.587G+0.114B），雜訊強度 > 0 時加上 Gaussian 雜訊（固定亂數種子 0）
    return HK4_add_noise(HK4_to_gray(img), sigma, 0)

def HK4_show(ax, a, title, cmap='gray', vmin=None, vmax=None):
    # interpolation='nearest'：圖很小，不做平滑，才看得出每個像素
    ax.imshow(a, cmap=cmap, vmin=vmin, vmax=vmax, interpolation='nearest')
    ax.set_title(title, fontsize=7)
    ax.set_xticks([])
    ax.set_yticks([])

def HK4_overlay(gray, edges):
    # 灰階圖上把邊緣塗成紅色
    g = np.clip(gray, 0, 255) / 255.0
    rgb = np.stack([g, g, g], axis=2)
    rgb[edges] = [1.0, 0.0, 0.0]
    return rgb

####################################################################
### case-3：小波邊緣偵測
####################################################################
def HK4_verify_text(par, sigma, ver, nedge, ms, shape):
    f = ver['filter']
    lines = ['case-3  wavelet edge detection',
             '%s' % HK4_par_text(par, sigma),
             'image %dx%d (pad to %dx%d)   edge px = %d   %.0f ms' % (shape[1], shape[0], ver['pad_shape'][1], ver['pad_shape'][0], nedge, ms),
             '--- filter conditions (%s) ---' % par['wavelet'],
             'sum h        = %.7f   err %.1e (sqrt2)' % (f['sum_h'], f['sum_h_err']),
             'sum h^2 - 1  = %.1e' % f['sum_h2_err'],
             'sum h*g = %.1e   sum g = %.1e' % (f['sum_hg'], f['sum_g']),
             'double-shift orthogonality: %.1e' % max(f['shift_hh'], f['shift_gg'], f['shift_hg']),
             'vanishing moments of g: %d' % f['vanishing_moments'],
             '--- DWT checks (J=%d) ---' % par['J'],
             'perfect recon. (symmetric pad): %.1e' % ver['pr_err_sym'],
             'perfect recon. (zero pad)     : %.1e' % ver['pr_err_zero'],
             'energy: sum(bands^2)/sum(x^2) - 1 = %.1e' % ver['energy_rel_err']]
    return chr(10).join(lines)

def HK4_draw_case3(fig, gray, par, sigma, maps, r, ver, ms):
    fig.clf()
    gs = fig.add_gridspec(2, 4, left=0.015, right=0.995, top=0.94, bottom=0.025, wspace=0.05, hspace=0.16)
    axs = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[0, 2]), fig.add_subplot(gs[0, 3]),
           fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])]
    axt = fig.add_subplot(gs[1, 2:4])
    HK4_show(axs[0], np.clip(gray, 0, 255), '(1) input' + (' + noise' if sigma > 0 else ''), vmin=0, vmax=255)
    mos = HK4_mosaic(maps)
    HK4_show(axs[1], mos, '(2) subbands LL%d + LH/HL/HH' % par['J'] if not maps['undec'] else '(2) SWT bands (rows = levels)', vmin=0, vmax=1)
    HK4_show(axs[2], r['mag'], '(3) fused gradient magnitude', cmap='magma', vmin=0, vmax=1)
    mx = max(float(r['nms'].max()), 1e-12)
    HK4_show(axs[3], r['nms'] / mx, '(4) after non-maximum suppression', vmin=0, vmax=1)
    HK4_show(axs[4], r['edges'], '(5) hysteresis edges (n=%d)' % int(r['edges'].sum()), vmin=0, vmax=1)
    axs[5].imshow(HK4_overlay(gray, r['edges']), interpolation='nearest')
    axs[5].set_title('(6) edges in red on input', fontsize=7)
    axs[5].set_xticks([])
    axs[5].set_yticks([])
    axt.axis('off')
    axt.text(0.0, 1.0, HK4_verify_text(par, sigma, ver, int(r['edges'].sum()), ms, gray.shape), family='monospace', fontsize=6.6, va='top', ha='left', transform=axt.transAxes)
    axt.set_title('(7) verification and parameters', fontsize=7)

####################################################################
### case-1：小波的尺度函數 phi 與小波函數 psi（cascade 疊代動畫）
####################################################################
class HK4_Case1:
    # 原本用 after() 一步一步疊代、畫在同一張圖上；這裡每一格各畫一張圖，交給頁面照順序播
    NFRAMES = 20
    def __init__(self, name, fig):
        self.name = name
        self.fig = fig
        self.restart()

    def restart(self):
        self.st = HK4_cascade_init(self.name)
        self.frame_no = 0
        self.errs = []
        h, g = HK4_wavelet(self.name)
        self.chk = HK4_check_filters(h, g)
        self.h, self.g = h, g
        fig = self.fig
        fig.clf()
        gs = fig.add_gridspec(2, 2, left=0.07, right=0.98, top=0.93, bottom=0.08, wspace=0.22, hspace=0.38)
        self.ax_phi = fig.add_subplot(gs[0, 0])
        self.ax_psi = fig.add_subplot(gs[0, 1])
        self.ax_err = fig.add_subplot(gs[1, 0])
        self.ax_txt = fig.add_subplot(gs[1, 1])
        x = self.st['x']
        self.line_phi, = self.ax_phi.plot(x, self.st['phi'], color='#1f77b4')
        self.line_psi, = self.ax_psi.plot(x, np.zeros_like(x), color='#d62728')
        self.ax_phi.set_xlim(0, max(self.st['S'], 1))
        self.ax_psi.set_xlim(0, max(self.st['S'], 1))
        self.ax_phi.set_ylim(-1, 2)
        self.ax_psi.set_ylim(-2, 2)
        self.ax_phi.set_title('scaling function phi (iteration 0)', fontsize=8)
        self.ax_psi.set_title('wavelet psi', fontsize=8)
        self.ax_err.set_title('convergence: max|phi_{m+1} - phi_m|', fontsize=8)
        self.ax_err.set_xlabel('iteration m', fontsize=7)
        self.ax_err.set_yscale('log')
        self.ax_err.set_xlim(0, self.NFRAMES)
        self.ax_err.set_ylim(1e-6, 3)
        self.line_err, = self.ax_err.plot([], [], 'o-', ms=3, color='#2ca02c')
        for a in (self.ax_phi, self.ax_psi, self.ax_err):
            a.tick_params(labelsize=6)
            a.grid(True, alpha=0.3)
        self.ax_txt.axis('off')

    def text(self):
        st = self.st
        N = st['N']
        phi = st['phi']
        psi = HK4_cascade_psi(st)
        f = self.chk
        lines = ['case-1  %s  (L=%d taps, support [0,%d])' % (self.name, len(self.h), st['S']),
                 'h = ' + ' '.join('%.4f' % v for v in self.h),
                 'g = ' + ' '.join('%.4f' % v for v in self.g),
                 'c = sqrt2*h : sum = %.4f (two-scale eq.)' % (np.sqrt(2.0) * self.h.sum()),
                 'sum h = %.6f (sqrt2 err %.1e)' % (f['sum_h'], f['sum_h_err']),
                 'sum h^2 - 1 = %.1e' % f['sum_h2_err'],
                 'sum h*g = %.1e   sum g = %.1e' % (f['sum_hg'], f['sum_g']),
                 'vanishing moments: %d' % f['vanishing_moments'],
                 'iteration %d:' % self.frame_no,
                 ' int phi = %.5f   int phi^2 = %.5f' % (phi.sum() / N, (phi ** 2).sum() / N),
                 ' int psi = %.1e   int psi^2 = %.5f' % (psi.sum() / N, (psi ** 2).sum() / N),
                 ' int phi*psi = %.1e' % ((phi * psi).sum() / N)]
        return chr(10).join(lines)

    def step(self):
        prev = self.st['phi'].copy()
        cur = HK4_cascade_step(self.st)
        self.frame_no += 1
        self.errs.append(float(max(np.abs(cur - prev).max(), 1e-12)))
        psi = HK4_cascade_psi(self.st)
        self.line_phi.set_ydata(cur)
        self.line_psi.set_ydata(psi)
        self.ax_phi.set_title('scaling function phi (iteration %d)' % self.frame_no, fontsize=8)
        self.ax_psi.set_ylim(min(-0.5, psi.min() * 1.15), max(0.5, psi.max() * 1.15))
        self.ax_phi.set_ylim(min(-0.5, cur.min() * 1.15), max(1.3, cur.max() * 1.15))
        self.line_err.set_data(np.arange(1, len(self.errs) + 1), self.errs)
        for t in list(self.ax_txt.texts):
            t.remove()
        self.ax_txt.text(0.0, 1.0, self.text(), family='monospace', fontsize=6.4, va='top', ha='left', transform=self.ax_txt.transAxes)

####################################################################
### case-2：模板的單層 Haar 方法（改用 numpy + PIL 重寫，不再用 cv2）
####################################################################
def HK4_haar_template(gray, ratio):
    LL, LH, HL, HH, M, big = HK4_haar1_single(gray)
    big = np.clip(big, 0, 255)
    edges = big >= ratio * float(big.max())        # 門檻（原本寫死 0.45，現在是滑桿）
    return dict(LL=LL, LH=LH, HL=HL, HH=HH, M=M, big=big, edges=edges)

def HK4_draw_case2(fig, gray, par, sigma, r):
    fig.clf()
    gs = fig.add_gridspec(2, 3, left=0.015, right=0.995, top=0.94, bottom=0.02, wspace=0.05, hspace=0.16)
    ax = [fig.add_subplot(gs[i // 3, i % 3]) for i in range(6)]
    HK4_show(ax[0], np.clip(gray, 0, 255), 'Original (gray)' + (' + noise' if sigma > 0 else ''), vmin=0, vmax=255)
    HK4_show(ax[1], np.abs(r['LH']), 'LH (horizontal details)')
    HK4_show(ax[2], np.abs(r['HL']), 'HL (vertical details)')
    HK4_show(ax[3], r['big'], 'Combined edge magnitude', vmin=0, vmax=255)
    HK4_show(ax[4], r['edges'], 'Thresholded edges (ratio %.2f)' % par['hi'], vmin=0, vmax=1)
    ax[5].imshow(HK4_overlay(gray, r['edges']), interpolation='nearest')
    ax[5].set_title('edges in red', fontsize=7)
    ax[5].set_xticks([])
    ax[5].set_yticks([])

####################################################################
### 方法比較 Compare：所有方法並排
####################################################################
HK4_METHOD_LABELS = {'Wavelet 小波': 'Wavelet', 'Wavelet 另一轉換': 'Wavelet (other transform)', 'Sobel': 'Sobel', 'Prewitt': 'Prewitt',
                     'LoG': 'LoG', 'Canny': 'Canny', 'Haar-1 模板': 'Haar-1 (template)'}

HK4_METHOD_SHORT = {'Wavelet 小波': 'Wavelet', 'Wavelet 另一轉換': 'Wavelet-alt', 'Sobel': 'Sobel', 'Prewitt': 'Prewitt', 'LoG': 'LoG', 'Canny': 'Canny', 'Haar-1 模板': 'Haar-1'}

def HK4_compare_run(img, par, sigma):
    gray = HK4_noisy_gray(img, sigma)
    res = {}
    for m in HK4_METHODS:
        t0 = time.time()
        r = HK4_run_method(m, gray, par)
        r['ms'] = 1000 * (time.time() - t0)
        res[m] = r
    return gray, res

def HK4_draw_compare(fig, gray, res, par, sigma):
    fig.clf()
    gs = fig.add_gridspec(2, 4, left=0.015, right=0.995, top=0.94, bottom=0.02, wspace=0.05, hspace=0.16)
    ax = [fig.add_subplot(gs[i // 4, i % 4]) for i in range(8)]
    HK4_show(ax[0], np.clip(gray, 0, 255), 'input' + (' + noise sigma=%g' % sigma if sigma > 0 else ''), vmin=0, vmax=255)
    for k, m in enumerate(HK4_METHODS):
        r = res[m]
        lab = HK4_METHOD_LABELS[m]
        if m == 'Wavelet 小波':
            lab = '%s %s J%d %s' % (par['wavelet'], par['transform'][:3], par['J'], par['fusion'].split()[-1][:4])
        elif m == 'Wavelet 另一轉換':
            lab = '%s %s J%d' % (par['wavelet'], 'SWT' if par['transform'].startswith('DWT') else 'DWT', par['J'])
        HK4_show(ax[k + 1], r['edges'], '%s  n=%d  %.0fms' % (lab, int(r['edges'].sum()), r['ms']), vmin=0, vmax=1)

####################################################################
### 雜訊實驗 Noise Test：合成圖 + precision / recall / F1
####################################################################
HK4_LINE_STYLE = {'Wavelet 小波': ('#1f4fd8', '-', 2.4), 'Wavelet 另一轉換': ('#1f4fd8', '--', 1.6), 'Sobel': ('#ff7f0e', '-', 1.3),
                  'Prewitt': ('#2ca02c', '-', 1.3), 'LoG': ('#9467bd', '-', 1.3), 'Canny': ('#d62728', '-', 1.8), 'Haar-1 模板': ('#7f7f7f', ':', 1.6)}

def HK4_draw_noise(self, fig):
    fig.clf()
    gs = fig.add_gridspec(2, 3, left=0.06, right=0.985, top=0.93, bottom=0.11, wspace=0.28, hspace=0.50)
    a1, a2, af, ap, ar, at = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[0, 2]),
                              fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]), fig.add_subplot(gs[1, 2])]
    HK4_show(a1, np.clip(HK4_add_noise(self.simg, 30, 0), 0, 255), 'synthetic image + noise sigma=30', vmin=0, vmax=255)
    HK4_show(a2, self.sgt, 'ground-truth edges (%d px)' % int(self.sgt.sum()), vmin=0, vmax=1)
    for a, k, ttl in ((af, 2, 'F1 vs noise sigma'), (ap, 0, 'precision vs noise sigma'), (ar, 1, 'recall vs noise sigma')):
        for m in HK4_METHODS:
            xs = [s for s in self.sigmas if s in self.res[m]]
            if xs:
                c, ls, lw = HK4_LINE_STYLE[m]
                a.plot(xs, [self.res[m][s][k] for s in xs], color=c, ls=ls, lw=lw, marker='o', ms=2.5, label=HK4_METHOD_LABELS[m])
        a.set_title(ttl, fontsize=8)
        a.set_xlabel('noise sigma (gray levels)', fontsize=7)
        a.set_ylim(0, 1.03)
        a.tick_params(labelsize=6)
        a.grid(True, alpha=0.3)
    af.legend(fontsize=5.5, loc='lower left')
    at.axis('off')
    lines = ['best F1 over thresholds', '(mean of 3 noise seeds)', '%-12s %5s %5s %5s' % ('method', 's=0', 's=30', 's=60')]
    for m in HK4_METHODS:
        row = [self.res[m].get(s) for s in (0, 30, 60)]
        lines.append('%-12s %s' % (HK4_METHOD_SHORT[m], ' '.join('%5.2f' % r[2] if r else '  ...' for r in row)))
    lines += ['', 'tolerance: 1 pixel', 'wavelet: ' + self.par['wavelet'] + ' J=%d' % self.par['J'], '  ' + self.par['transform'][:3] + ' ' + self.par['fusion'].split()[-1]]
    at.text(0.0, 1.0, chr(10).join(lines), family='monospace', fontsize=6.4, va='top', ha='left', transform=at.transAxes)


# ---------------- 3. 畫面（外殼照這裡畫） ----------------
NAME = "HK4 小波轉換影像邊緣偵測"
DOC1 = 'https://www.youtube.com/watch?v=y7KLbd7n75g'
REFS = [   # 「參考資料」分頁；上排同 id 的按鈕滑鼠停著也會顯示
    dict(id="doc1", kind="影片", title="Wavelets and Multiresolution Analysis（YouTube）", url=DOC1,
         note="小波與多解析度分析的教學影片，對應 case-1 的尺度函數 φ、小波函數 ψ 疊代動畫。"),
    dict(id="doc2", kind="PDF", title="講義 An_Introduction_to_Wavelets.pdf", file="An_Introduction_to_Wavelets.pdf",
         note="老師的小波講義。iPLoT 版沒有附這個檔；把它放進 HK4Space 之後，這顆按鈕就能打開。"),
    dict(id="doc3", kind="報告", title="PDF 報告 HK4.pdf", file="HK4.pdf",
         note="作業的完整報告。原本按了會用 xelatex 重新編譯；iPLoT 不准模組另開程序，所以附的是事先編好的 PDF，按了直接打開。"),
]
CONTROLS = [
    dict(id="case", kind="select", label="case", value="case-3", auto=False,
         options=[("case-1", "case-1 小波函數動畫"), ("case-2", "case-2 老師的 Haar 方法"), ("case-3", "case-3 本次作業")]),
    dict(id="wavelet", kind="select", label="小波", value=HK4_WAVELETS[0], options=[(x, x) for x in HK4_WAVELETS]),
    dict(id="level", kind="select", label="層數", value="J=3", options=[(x, x) for x in ('J=1', 'J=2', 'J=3')]),
    dict(id="transform", kind="select", label="轉換", value=HK4_TRANSFORMS[0], options=[(x, x) for x in HK4_TRANSFORMS]),
    dict(id="fusion", kind="select", label="多尺度結合", value=HK4_FUSIONS[0], options=[(x, x) for x in HK4_FUSIONS]),
    dict(id="hi", kind="slider", label="高門檻 hi（相對最大值）", value=0.30, min=0.05, max=0.90, step=0.01),
    dict(id="lo", kind="slider", label="低門檻 lo", value=0.10, min=0.01, max=0.90, step=0.01),
    dict(id="sigma", kind="slider", label="雜訊強度 σ（灰階）", value=0, min=0, max=60, step=1),
]
# 上排沿用原本的名稱和順序（Edit-HK4、SAVE 存說明 是改作業檔本身用的，這裡是給人看的成品，沒有放）
ACTIONS = [
    dict(id="doc1", label="Doc1 影片", tip="小波的教學影片"),
    dict(id="doc2", label="Doc2 講義", tip="HK4Space 裡的講義 PDF（有才開）"),
    dict(id="doc3", label="打開 PDF 報告", tip="打開 HK4Space/HK4.pdf"),
    dict(id="mknote", label="作業說明", tip="看精簡的文字版說明"),
    dict(id="space", label="開啟存檔資料夾", tip="開啟已存的檔案"),
    dict(id="run", label="▶ 執行", main=True, tip="執行目前選的 case"),
    dict(id="compare", label="比較各種方法"),
    dict(id="noise", label="雜訊實驗"),
    dict(id="save", label="存下結果"),
]
# 原本三排：文件／執行與 case／四個參數選單；外殼的上排放不下會自己換行。三條滑桿在左欄
TOP = ["mknote", "space", "doc3",   # 影片、講義只放在「參考資料」分頁
       "run", "compare", "noise", "save", "case",
       "wavelet", "level", "transform", "fusion"]
ON_CHANGE = "view"   # 滑桿或下拉選單一改，正在看的畫面就重算（跟原本一樣）
HINT = (
    '預設 case-3：按「▶ 執行」做小波邊緣偵測；拖動滑桿或改下拉選單即時更新；「比較各種方法」「雜訊實驗」「存下結果」「打開 PDF 報告」見說明\n\n'
    '小波轉換影像邊緣偵測（影像 input02.jpg）\n\n'
    '1. case 選 case-3，選小波（Haar / db2 / db3）、層數 J、轉換（DWT 降取樣 / SWT 不降取樣）、多尺度結合方式\n'
    '2. 按「▶ 執行」：看子帶、梯度、非極大值抑制、雙門檻邊緣、紅色疊圖，以及完美重建與能量守恆的驗證數字\n'
    '3. 拖動「高門檻 / 低門檻 / 雜訊強度」滑桿，或改下拉選單，畫面約 0.15 秒後自動更新\n'
    '4. 「比較各種方法」：小波、Sobel、Prewitt、LoG、Canny、模板 Haar-1 並排\n'
    '5. 「雜訊實驗」：合成圖上的 precision / recall / F1 對雜訊強度\n'
    '6. 「存下結果」：把結果圖與數據存到 HK4Space（按「開啟存檔資料夾」可開啟）\n'
    '7. 「打開 PDF 報告」：打開事先編好的完整 PDF 說明；「作業說明」是精簡文字版\n\n'
    'case-1：小波的尺度函數 phi 與小波函數 psi 疊代動畫；case-2：模板的單層 Haar 方法（改用 numpy 重寫）\n'
    '教學影片與講義在「參考資料」分頁'
)
NOTE = """【操作】
1. 上排選 case，按「▶ 執行」。上排最後四個選單是小波、層數、轉換、多尺度結合；左邊會出現三條滑桿（高門檻、低門檻、雜訊強度）。
2. case-3：小波邊緣偵測。改選單或拖滑桿，右邊的圖和數字會重算。
3. case-1：尺度函數 phi 與小波函數 psi 的疊代動畫（改「小波」選單重新開始）；case-2：模板的單層 Haar 方法（門檻用「高門檻 hi」調）。
4. 「比較各種方法」：小波、Sobel、Prewitt、LoG、Canny、模板 Haar-1 並排。
5. 「雜訊實驗」：合成圖上的 precision / recall / F1 對雜訊強度。
6. 「存下結果」：結果圖與數據存到 HK4Space；「開啟存檔資料夾」列出裡面的檔，按檔名打開。
7. 「打開 PDF 報告」：打開 HK4Space/HK4.pdf（已經編好的 PDF 報告）。教學影片與講義在「參考資料」分頁。
8. 「作業說明」：精簡的文字版說明。

【跟原本不一樣的地方】
原本每次按 Doc3（報告）都重新計算並用 xelatex 編譯 PDF；iPLoT 不准模組另開程序，所以這裡的 PDF 是事先編好的，「打開 PDF 報告」只打開它。
影像固定用 HK4Space/input02.jpg。
"""

# 'job'：目前正在看的畫面（'case-1'、'case-2'、'case-3'、'compare'）；控制項一改就重畫它
# 'name'：case-1 動畫正在播的小波
HK4_state = {'job': None, 'name': None}
HK4_NOIMG = '找不到 HK4Space/input02.jpg，請把 input02.jpg 放回 HK4Space 資料夾。'
HK4_FIG = dict(figsize=(7.0, 4.6), dpi=130, layout=None)     # 原本的圖自己排版（gridspec），不用 tight


def HK4_params(v):
    par = dict(wavelet=v["wavelet"], J=int(v["level"].split('=')[1]),
               transform=v["transform"], fusion=v["fusion"],
               hi=float(v["hi"]), lo=float(v["lo"]))
    par['lo'] = min(par['lo'], par['hi'])         # 低門檻不能比高門檻大
    return par, float(v["sigma"])


def run(v, out):
    out.side(True)
    HK4_state['job'], HK4_state['name'] = v["case"], None
    HK4_show_job(v, out)


def view(v, out):
    # 滑桿或下拉選單改變：有互動畫面在看就重算重畫（雜訊實驗、說明、檔案清單不受影響）
    if HK4_state['job'] is None:
        return out.keep()
    if HK4_state['job'] == 'case-1' and v["wavelet"] == HK4_state['name']:
        return out.keep()                       # case-1 只跟「小波」有關，其他參數不重播
    HK4_show_job(v, out)


def HK4_show_job(v, out):
    if HK4_state['job'] == 'case-1':
        return HK4_view_case1(v, out)
    if HK4_state['job'] == 'case-2':
        return HK4_view_case2(v, out)
    if HK4_state['job'] == 'case-3':
        return HK4_view_case3(v, out)
    if HK4_state['job'] == 'compare':
        return HK4_view_compare(v, out)


def HK4_view_case3(v, out):
    t0 = time.time()
    img, path = HK4_load_image()
    if img is None:
        return out.text(HK4_NOIMG)
    par, sigma = HK4_params(v)
    gray = HK4_noisy_gray(img, sigma)
    maps = HK4_wavelet_maps(gray, par['wavelet'], par['J'], par['transform'])
    r = HK4_edges_wavelet(gray, par['wavelet'], par['J'], par['transform'], par['fusion'], par['hi'], par['lo'], maps=maps)
    ver = HK4_verify(gray, par['wavelet'], par['J'])
    ms = 1000 * (time.time() - t0)
    HK4_draw_case3(out.figure(**HK4_FIG), gray, par, sigma, maps, r, ver, ms)
    out.text('case-3 %s：邊緣像素 %d｜完美重建誤差 %.1e、能量守恆誤差 %.1e｜%.0f 毫秒｜影像 %s'
             % (HK4_par_text(par, sigma), int(r['edges'].sum()), ver['pr_err_sym'], ver['energy_rel_err'], 1000 * (time.time() - t0), path))
    out.text(HK4_verify_text(par, sigma, ver, int(r['edges'].sum()), ms, gray.shape))    # 圖右下角那段字，放大再列一次


def HK4_view_case1(v, out):
    # 原本每 100 毫秒疊代一步、共 20 步；這裡第 0～20 步各畫一格，頁面每格隔 100 毫秒播
    HK4_state['name'] = name = v["wavelet"]
    for n in range(HK4_Case1.NFRAMES + 1):
        job = HK4_Case1(name, out.figure(figsize=(6.4, 4.3), dpi=100, layout=None))
        for _ in range(n):
            job.step()
    out.animate(interval=100)
    out.text('case-1 %s：cascade 疊代 %d / %d，最大變化 %.1e（改小波下拉選單會重新開始）' % (job.name, job.frame_no, job.NFRAMES, job.errs[-1]))
    out.text(job.text())


def HK4_view_case2(v, out):
    t0 = time.time()
    img, _ = HK4_load_image()
    if img is None:
        return out.text(HK4_NOIMG)
    par, sigma = HK4_params(v)
    gray = HK4_noisy_gray(img, sigma)
    r = HK4_haar_template(gray, par['hi'])
    HK4_draw_case2(out.figure(**HK4_FIG), gray, par, sigma, r)
    out.text('case-2 模板的單層 Haar 方法（numpy 重寫）：門檻比例 %.2f（用高門檻滑桿調整）、雜訊 %g、邊緣像素 %d｜%.0f 毫秒'
             % (par['hi'], sigma, int(r['edges'].sum()), 1000 * (time.time() - t0)))


def HK4_view_compare(v, out):
    t0 = time.time()
    img, path = HK4_load_image()
    if img is None:
        return out.text(HK4_NOIMG)
    par, sigma = HK4_params(v)
    gray, res = HK4_compare_run(img, par, sigma)
    HK4_draw_compare(out.figure(**HK4_FIG), gray, res, par, sigma)
    out.text('方法比較：%s｜邊緣像素 %s｜共 %.0f 毫秒'
             % (HK4_par_text(par, sigma), '、'.join('%s %d' % (HK4_METHOD_SHORT[m], int(res[m]['edges'].sum())) for m in HK4_METHODS), 1000 * (time.time() - t0)))


def compare(v, out):
    out.side(True)
    HK4_state['job'] = 'compare'
    HK4_view_compare(v, out)


def noise(v, out):
    # 原本用 after() 一個雜訊強度算一批；這裡是一般的迴圈，每一批說一次做到哪（整輪不到 1 秒，跟原本一樣沒有停止鈕）
    out.side(True)
    HK4_state['job'] = None
    self = types.SimpleNamespace()
    self.par, _ = HK4_params(v)
    self.simg, self.sgt = HK4_synth(128)
    self.sigmas = list(HK4_SIGMAS)
    self.res = {m: {} for m in HK4_METHODS}
    self.t0 = time.time()
    for n, s in enumerate(self.sigmas):
        out.progress('雜訊實驗：雜訊強度 sigma=%d（%d / %d），%s' % (s, n + 1, len(self.sigmas), HK4_par_text(self.par, 0)))
        for m in HK4_METHODS:
            self.res[m][s] = HK4_noise_point(m, self.simg, self.sgt, s, self.par)
    HK4_draw_noise(self, out.figure(figsize=(7.2, 4.7), dpi=125, layout=None))
    sm = self.sigmas[-1]
    order = sorted(HK4_METHODS, key=lambda m: -self.res[m][sm][2])
    out.text('雜訊實驗完成（%.1f 秒）：sigma=%d 時 F1 由高到低：%s' % (time.time() - self.t0, sm, ' > '.join('%s %.2f' % (HK4_METHOD_SHORT[m], self.res[m][sm][2]) for m in order)))
    lines = ['best F1 over thresholds (mean of 3 noise seeds)', '%-12s %s' % ('method', ' '.join('%5s' % ('s=%d' % s) for s in self.sigmas))]
    for m in HK4_METHODS:
        lines.append('%-12s %s' % (HK4_METHOD_SHORT[m], ' '.join('%5.2f' % self.res[m][s][2] if s in self.res[m] else '  ...' for s in self.sigmas)))
    out.text(chr(10).join(lines))                 # 圖右下角那張表，放大再列一次（多列出中間的雜訊強度）


def save(v, out):
    from PIL import Image
    img, path = HK4_load_image()
    if img is None:
        return out.text('沒有影像可存。')
    par, sigma = HK4_params(v)
    d = str(out.space)
    gray = HK4_noisy_gray(img, sigma)
    t0 = time.time()
    maps = HK4_wavelet_maps(gray, par['wavelet'], par['J'], par['transform'])
    r = HK4_edges_wavelet(gray, par['wavelet'], par['J'], par['transform'], par['fusion'], par['hi'], par['lo'], maps=maps)
    ver = HK4_verify(gray, par['wavelet'], par['J'])
    files = []
    def put(name, arr01, scale):
        a = np.clip(np.asarray(arr01, dtype=np.float64), 0, 1)
        im = Image.fromarray((a * 255).astype(np.uint8))
        if im.size[0] * scale < 4000:
            im = im.resize((im.size[0] * scale, im.size[1] * scale), Image.NEAREST)
        im.save(os.path.join(d, name))
        files.append(name)
    put('result_edges_wavelet.png', r['edges'].astype(float), 4)
    put('result_subbands.png', HK4_mosaic(maps), 3)
    ov = HK4_overlay(gray, r['edges'])
    im = Image.fromarray((ov * 255).astype(np.uint8)).resize((ov.shape[1] * 4, ov.shape[0] * 4), Image.NEAREST)
    im.save(os.path.join(d, 'result_overlay.png'))
    files.append('result_overlay.png')
    g2, res = HK4_compare_run(img, par, sigma)
    fig = Figure(figsize=(13, 6.8))
    HK4_draw_compare(fig, g2, res, par, sigma)
    fig.savefig(os.path.join(d, 'result_comparison.png'), dpi=110, bbox_inches='tight', facecolor='white')
    files.append('result_comparison.png')
    # 合成圖的定量結果（目前的小波參數；sigma = 0, 30, 60）
    simg, sgt = HK4_synth(128)
    rows = []
    for m in HK4_METHODS:
        row = [m, int(res[m]['edges'].sum()), '%.1f' % res[m]['ms']]
        for s in (0, 30, 60):
            p, rc, f = HK4_noise_point(m, simg, sgt, s, par)
            row += ['%.4f' % p, '%.4f' % rc, '%.4f' % f]
        rows.append(row)
    head = ['method', 'edge_pixels_on_image', 'ms', 'P_s0', 'R_s0', 'F1_s0', 'P_s30', 'R_s30', 'F1_s30', 'P_s60', 'R_s60', 'F1_s60']
    with open(os.path.join(d, 'result_metrics.csv'), 'w', encoding='utf-8') as fo:
        fo.write(','.join(head) + chr(10))
        for row in rows:
            fo.write(','.join(str(x) for x in row) + chr(10))
    files.append('result_metrics.csv')
    f = ver['filter']
    L = ['HK4 result summary', 'image: %s  (%d x %d)' % (path, img.shape[1], img.shape[0]), 'parameters: ' + HK4_par_text(par, sigma), '',
         '[wavelet filter %s]' % par['wavelet'],
         'sum h = %.10f (error to sqrt2 %.2e)' % (f['sum_h'], f['sum_h_err']), 'sum h^2 - 1 = %.2e' % f['sum_h2_err'],
         'sum h*g = %.2e   sum g = %.2e' % (f['sum_hg'], f['sum_g']), 'double-shift orthogonality = %.2e' % max(f['shift_hh'], f['shift_gg'], f['shift_hg']),
         'vanishing moments of g = %d' % f['vanishing_moments'], '',
         '[DWT checks, J = %d]' % par['J'],
         'perfect reconstruction max error (symmetric padding) = %.2e' % ver['pr_err_sym'],
         'perfect reconstruction max error (zero padding) = %.2e' % ver['pr_err_zero'],
         'energy: image %.6e, subbands %.6e, relative error %.2e' % (ver['energy_img'], ver['energy_sub'], ver['energy_rel_err']), '',
         '[edge pixels on the image, each method]']
    for m in HK4_METHODS:
        L.append('%-18s %6d px  %.1f ms' % (m, int(res[m]['edges'].sum()), res[m]['ms']))
    L += ['', '[synthetic image: precision / recall / F1 (best threshold, 3 seeds, tolerance 1 px)]', '%-18s %s' % ('method', '  '.join('sigma=%d: P R F1' % s for s in (0, 30, 60)))]
    for row in rows:
        L.append('%-18s %s' % (row[0], '   '.join('%s %s %s' % tuple(row[3 + 3 * k:6 + 3 * k]) for k in range(3))))
    L += ['', 'files: ' + ', '.join(files) + ', result_params_metrics.txt, result_metrics.csv']
    with open(os.path.join(d, 'result_params_metrics.txt'), 'w', encoding='utf-8') as fo:
        fo.write(chr(10).join(L) + chr(10))
    files.append('result_params_metrics.txt')
    out.status('存結果完成（%.1f 秒）：已存 %d 個檔到 HK4Space：%s（可按 Space 資料夾 開啟）' % (time.time() - t0, len(files), '、'.join(files)))
    out.keep()                                  # 跟原本一樣：畫面上的圖不動，只在上面那一行說存了什麼


def doc1(v, out):
    out.browse(DOC1)
    out.status('已交給瀏覽器打開 ' + DOC1)
    out.keep()


def doc2(v, out):
    # 講義 PDF 不存在時原本跳提示視窗，這裡改成在頁面上說
    filePDF = out.space / 'An_Introduction_to_Wavelets.pdf'
    if filePDF.is_file():
        out.open(filePDF)
        out.status('已交給電腦打開 ' + filePDF.name)
    else:
        out.status('找不到講義 HK4Space/An_Introduction_to_Wavelets.pdf（本作業只繳交 HK4.txt，沒有附 PDF）。完整說明請按 Doc3（PDF 報告）或 mkNOTE。')
    out.keep()


def doc3(v, out):
    # 原本每次按都重新計算並用 xelatex 編譯；iPLoT 不准模組另開程序，所以 PDF 是事先編好的，這裡只打開
    filePDF = out.space / 'HK4.pdf'
    if filePDF.is_file():
        out.open(filePDF)
        out.status('Doc3：已開啟 HK4Space/HK4.pdf')
        return out.keep()
    HK4_state['job'] = None
    out.text('找不到 HK4Space/HK4.pdf（已經編好的 PDF 報告）。' + chr(10) +
             '原本的 Doc3 每次按都重新計算並用 xelatex 編譯 PDF；iPLoT 不准模組另開程序，所以這一頁只打開編好的檔。' + chr(10) +
             '沒有 PDF 也可以按 mkNOTE 看文字版說明。')


def space(v, out):
    files = sorted(f.name for f in out.space.iterdir() if f.is_file() and not f.name.startswith('.'))
    HK4_state['job'] = None
    if not files:
        out.text('HK4Space 資料夾是空的。')
        return
    out.text('HK4Space（%d 個檔案，點擊開啟）' % len(files))
    out.files(files)


def mknote(v, out):
    HK4_state['job'] = None
    out.text(HK4_NOTE_TEXT.strip())             # 原本的 mkNOTE：說明文字（只看，不能改）


HK4_NOTE_TEXT = r"""Wavelet Theory and Its Applications：小波轉換影像邊緣偵測
</title>

<content>
題目：用 wavelet 對 input02.jpg（153 x 148，寬 x 高）做影像邊緣偵測。
評量：邊緣偵測 30%、GUI 改進 20%、成果正確 20%、說明整個流程 20%、其他方法與加分 20%。
完整說明請按 Doc3 報告：每次按都會重新計算、存圖並用 xelatex 編譯 PDF（HK4Space/HK4_report.pdf）。下面是精簡版，數字是實測值。

【零、助教評分操作（全部用滑鼠）】
1. 主視窗按 HK4。預設 case-3、小波 Haar、J=3、DWT 降取樣、乘積結合、hi=0.30、lo=0.10、雜訊 0。
2. 按「RUN 執行」：8 格畫面 —— 輸入、子帶拼貼、結合後的梯度強度、非極大值抑制後、雙門檻邊緣、紅色疊圖，右下是驗證數字（濾波器正交條件、完美重建誤差、能量守恆）。
3. 拖動「高門檻 hi」「低門檻 lo」「雜訊強度 σ」滑桿，或改小波 / 層數 / 轉換 / 結合下拉選單：畫面約 0.15 秒後自動更新。
4. 按「方法比較 Compare」：小波（目前設定）、小波（另一種轉換）、Sobel、Prewitt、LoG、Canny、模板 Haar-1 並排。
5. 按「雜訊實驗 Noise Test」：合成圖（圓、方形、斜線，邊緣位置已知）在 σ=0~60 下各方法的 precision / recall / F1。
6. 按「存結果 Save Results」：邊緣圖、子帶拼貼圖、疊圖、比較圖（png）與參數數據（txt、csv）存到 HK4Space，狀態列列出檔名；按「Space 資料夾」可開啟。
7. case 選 case-1：φ 與 ψ 的疊代動畫（改小波下拉選單重新開始）；選 case-2：模板的單層 Haar 方法（numpy 重寫，門檻用滑鼠調）。
8. 「Doc3 報告」產生完整 PDF；「mkNOTE 說明」是本頁；「SAVE 存說明」存回 HK4.txt；「Edit-HK4」開編輯器。

【一、方法】
1. 灰階 = 0.299 R + 0.587 G + 0.114 B。小波轉換全部用 numpy 自己寫（filter bank：相關後降取樣），沒有用 cv2、pywt、scipy。
2. 濾波器：低通 h 正交正規化（Σh = √2、Σh² = 1），高通 g_k = (-1)^k h_{L-1-k}；兩尺度方程 φ(x) = Σ c_k φ(2x-k)、c = √2 h。Daubechies 濾波器用譜分解算出，不是手打係數。
3. 二維可分離轉換：LL、LH（水平細節 = y 方向梯度）、HL（垂直細節 = x 方向梯度）、HH。邊緣強度 M = √(LH² + HL²)，方向 θ = atan2(LH, HL)。
4. 補邊：153 是奇數、148 不是 8 的倍數，所以先對稱延伸（鏡射）再補到 2^J 的倍數，週期延伸做轉換，最後裁回原尺寸（週期延伸的環繞假邊緣只出現在被裁掉的區域）。
5. 小波模極大值的想法（簡化版：沒有做 Mallat 的極大值鏈結與去雜訊）：每層取 LH、HL 算梯度強度（DWT 時用雙線性插值放大回原尺寸）→ 延遲補償 → 多尺度結合（乘積 / 加權和 / 最細層）→ 非極大值抑制（沿梯度方向只保留局部最大）→ 雙門檻 hysteresis（弱邊緣要與強邊緣 8 連通）。
6. 延遲補償：Daubechies 濾波器不對稱，細節係數的極大值會偏離真正的邊緣；用各層等效濾波器對階躍邊緣的響應峰值位置，把梯度圖移回去。db2 在 SWT 的各層位移（沿濾波方向, 垂直方向）= J1 (2,1)、J2 (5,2)、J3 (12,6)；Haar 的 SWT 第 2、3 層也要位移（視窗往右延伸），Haar 的 DWT 位移為 0。
7. SWT（不降取樣的 à trous）是加分選項：平移不變、位置更準。

【二、正確性驗證（case-3 右下角、PDF 也有）】
- 完美重建：max|原圖 - IDWT(DWT(原圖))|，3 種小波 x 3 層，最大 7.7e-13（要求 1e-10 以下）。
- 能量守恆（正交小波）：Σ(子帶²) 與 Σ(原圖²) 的相對誤差，最大 1.9e-15。
- 濾波器正交條件（Σh = √2、Σh² = 1、雙移位正交、Σh_k g_k = 0、Σg = 0）殘差最大 4.4e-16；消失矩 Haar 1、db2 2、db3 3。
- 模板 db3 的 g 第 3 個係數 +0.19093442 的正負號是錯的：模板的 Σh_k g_k = 0.2484、Σg = 0.3819（應為 0）；用公式 g_k = (-1)^k h_{L-1-k} 得到 -0.19093442，驗證後 Σh_k g_k = 1.0e-17、Σg = 0.0e+00。
- 模板三種正規化不一致（Σh = 1、1.414、2）：統一成 Σh = √2。

【三、實驗結果（合成圖 128x128，已知邊緣；容忍 1 像素；每個方法取最佳門檻；3 個亂數種子平均）】
  方法                 σ=0    σ=30   σ=60   (best F1)
  Wavelet(DWT J3)    0.991  0.831  0.647
  Wavelet(SWT J3)    1.000  0.914  0.735
  Sobel              1.000  0.853  0.674
  Prewitt            1.000  0.901  0.707
  LoG                0.998  0.858  0.546
  Canny              1.000  1.000  0.958
  Haar-1 模板          0.934  0.536  0.254
結論（照數字寫）：σ=60 時 F1 最高的是 Canny（0.958）。小波法最好的組態是 Haar、3 層、SWT（F1 = 0.735），高於 Sobel（0.674）、高於 Prewitt（0.707），低於 Canny（0.958）。不降取樣（SWT）通常比降取樣（DWT）準：DWT 降取樣造成平移不變性喪失與位置誤差。Canny 的高斯平滑使它抗雜訊最強。
延遲補償的效果（合成圖、無雜訊、最佳門檻，沒補償 -> 有補償）：SWT J=3：db2 0.490 -> 0.875、db3 0.345 -> 0.975、Haar 0.827 -> 1.000；DWT J=2：db2 0.808 -> 0.698。補償對 SWT 幫助很大（Haar 的 SWT 也需要，因為視窗往右延伸），但對降取樣的 DWT 是整數像素位移，不一定有幫助。

【四、GUI 改進與模板修正】
- 介面分成控制區（5 排：文件 / 執行 / 參數 / 滑桿 / 狀態列）與繪圖區；RUN、比較、雜訊實驗、mkNOTE 只清繪圖區；連按 RUN 先停掉舊的計算；按鈕分組配色、圖放滿繪圖區並附工具列（可放大）。
- 新增：方法比較、雜訊實驗、存結果、4 個參數下拉選單、3 條滑桿（即時更新）、狀態列。
- 模板的問題與修正：
  1. case-1 的 FuncAnimation 是區域變數，動畫根本不會動 → 改成 after() 逐步疊代。
  2. db3 的 g 正負號錯 → 改用公式產生並用程式驗證。三種正規化不一致 → 統一 Σh = √2。
  3. case-1 的 global phi、h 同時代表濾波器與格距 → 整理成物件屬性與清楚的名稱。
  4. case-2 用 cv2（沒有自動安裝）→ 完全改用 numpy 加 PIL；門檻 0.45 寫死 → 滑桿；奇數尺寸丟資料 → case-3 對稱補邊。
  5. Doc1 寫死 Chrome → webbrowser；Doc2 找不到 PDF 沒反應 → 跳提示；Space 資料夾不存在會崩潰、變數名打錯 → 修正。
  6. cmdRUN 用「不是 Button 就 destroy」→ 控制區與繪圖區拆開；選單有 case-3 卻沒實作 → 完整實作。
  7. HK4HOMEDIR 只在單獨執行才有 → 補預設值；找不到影像 → 依序找 HK4Space、HK4HOMEDIR、上層資料夾，最後跳選檔視窗。
  8. SAVE：說明是 raw 字串，不能把反斜線加倍（LaTeX 會越存越壞）→ 保留 raw 寫法，用 end-1c、rstrip/lstrip，說明框不存在時提示，含三個連續雙引號或檔案標記字串時拒存。
  9. Doc3：exec 區域命名空間 → 獨立命名空間加錯誤處理；generate_pdf 跑 3 次 → 只產生一次 tex，xelatex 至少跑兩次（日誌說交叉引用還沒穩定就自動多跑，最多 4 次）；chdir 沒切回、open 路徑沒加引號 → 修正；找不到 xelatex 時跳訊息；拿掉測試用的 raw_style_text。
  10. 自動安裝失敗時 sys.exit 會關掉整個視窗 → 只印訊息；numpy、matplotlib、pillow、pylatex 都有自動安裝。

【五、程式架構】
小波核心：HK4_daub、HK4_wavelet、HK4_check_filters、HK4_dwt2 / HK4_idwt2、HK4_wavedec2 / HK4_waverec2、HK4_swt2_level、HK4_pad_symmetric、HK4_equiv_filters / HK4_edge_delay、HK4_wavelet_maps、HK4_fuse、HK4_nms、HK4_hysteresis、HK4_edges_wavelet、HK4_mosaic、HK4_verify、HK4_cascade。
對照與評估：HK4_grad_method（Sobel、Prewitt、Canny）、HK4_log_method、HK4_haar1_method、HK4_run_method、HK4_synth、HK4_add_noise、HK4_prf、HK4_best_f1、HK4_noise_point、HK4_report。
畫面：HK4()、cmdRUN、HK4_View、HK4_Case1 / 2 / 3、HK4_Compare、HK4_Noise、HK4_save_results、HK4_embed、HK4_status。
說明：cmdHK4_NOTE、cmdDoc3、cmdHK4_SAVEB、cmdHK4_SpaceB；pylatex 區塊（HK4_tsec_02 ~ 10 章節函數、HK4_compile、HK4_fig、HK4_table）。
</content>
"""
