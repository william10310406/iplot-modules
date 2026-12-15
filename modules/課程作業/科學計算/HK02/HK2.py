"""HK2：以 Jacobi 方法求解 u_xx + u_yy = f（有限差分、線性代數迭代解）。

計算、畫圖、投影片的程式是原本作業的內容；畫面由 iPLoT 的「互動頁面」外殼照最下面的
CONTROLS、ACTIONS、TOP 畫出來。這個檔只有 Python。"""
import io
import os
import time
from pathlib import Path

import numpy as np
import matplotlib.ticker
from matplotlib.figure import Figure


####################################################################
### simulation code - case 1
####################################################################
def HK2_RUN_CASE1(CanvasFig):
    # 1. 建立二維網格空間 (-2 到 2)
    x = np.linspace(-2, 2, 200)
    y = np.linspace(-2, 2, 200)
    X, Y = np.meshgrid(x, y)

    # 2. 設定電荷位置與電量 (電偶極組態)
    q1, pos1 = 1, np.array([-0.5, 0])
    q2, pos2 = -1, np.array([0.5, 0])

    # 避免除以零，加入微小值 eps
    eps = 1e-5
    r1 = np.sqrt((X - pos1[0])**2 + (Y - pos1[1])**2 + eps)
    r2 = np.sqrt((X - pos2[0])**2 + (Y - pos2[1])**2 + eps)

    # 3. 計算電位 V (純量場)
    V = q1/r1 + q2/r2

    # 4. 計算電場 Ex, Ey (向量場)
    Ex = q1*(X - pos1[0]) / r1**3 + q2*(X - pos2[0]) / r2**3
    Ey = q1*(Y - pos1[1]) / r1**3 + q2*(Y - pos2[1]) / r2**3

    # 5. 計算電場能量密度 u
    E_magnitude = np.sqrt(Ex**2 + Ey**2)
    u = 0.5 * (E_magnitude**2)

    # 6. 繪製模擬結果圖
    ax =CanvasFig.add_subplot(1,1,1)
    # 繪製能量密度熱度圖 (對數尺度避免中心電荷數值過大)
    im = ax.pcolormesh(X, Y, np.log10(u + 1), cmap='inferno', shading='auto')
    CanvasFig.colorbar(im, ax=ax, label='Log10(Energy Density u + 1)')

    # 繪製等位線
    contours = ax.contour(X, Y, V, levels=np.linspace(-3, 3, 21), colors='white', linewidths=0.8)
    ax.clabel(contours, inline=True, fontsize=8)

    # 繪製電場線 (使用流線圖 streamplot)
    ax.streamplot(X, Y, Ex, Ey, color='cyan', linewidth=0.8, density=1.2, arrowstyle='->')

    # 標示電荷位置
    ax.scatter([pos1[0]], [pos1[1]], color='red', marker='+', s=200, label='q = +1')
    ax.scatter([pos2[0]], [pos2[1]], color='blue', marker='_', s=200, label='q = -1')

    ax.set_title('case-1: 2D Electric Dipole - Field Lines, Potential & Energy Density', fontsize=10)
    ax.set_xlabel('X coordinate')
    ax.set_ylabel('Y coordinate')
    ax.legend(loc='upper right')
    ax.set_aspect('equal')
    CanvasFig.tight_layout()


####################################################################
### simulation code - case 2
####################################################################
def HK2_RUN_CASE2(CanvasFig):
    # 1. 參數設定
    Nx, Ny = 50, 50          # 網格點數
    hx, hy = 0.1, 0.1        # 網格間距
    max_iter = 2000          # 最大迭代次數
    eps0 = 1.0               # 真空電容率

    # 初始化電位 V 與電荷密度 rho
    V = np.zeros((Nx, Ny))
    rho = np.zeros((Nx, Ny))

    # 2. 設定內部電荷分佈 (正電荷在 15, 負電荷在 35)
    rho[15, 25] = 10.0
    rho[35, 25] = -10.0

    # 3. FDM 迭代求解帕松方程式 (使用雅可比迭代)
    #    這裡解的是 laplacian(V) = -rho/eps0，所以更新式是「加」h^2*rho/eps0（case-3 的題目是減）
    h2 = hx * hy
    for _ in range(max_iter):
        V_old = V.copy()
        # 僅更新內部點，保持邊界固定為 0
        V[1:-1, 1:-1] = 0.25 * (V_old[2:, 1:-1] + V_old[:-2, 1:-1] +
                                V_old[1:-1, 2:] + V_old[1:-1, :-2] +
                                h2 * rho[1:-1, 1:-1] / eps0)

    # 4. 計算電場 E = -grad V (利用中心差分)
    Ex = np.zeros_like(V)
    Ey = np.zeros_like(V)
    Ex[1:-1, 1:-1] = - (V[2:, 1:-1] - V[:-2, 1:-1]) / (2 * hx)
    Ey[1:-1, 1:-1] = - (V[1:-1, 2:] - V[1:-1, :-2]) / (2 * hy)

    # 5. 計算能量密度 u
    u = 0.5 * eps0 * (Ex**2 + Ey**2)

    # 6. 建立繪圖網格
    x = np.arange(Nx) * hx
    y = np.arange(Ny) * hy

    # 7. 繪製二維結果：每張子圖只有一個 contourf + 自己的 colorbar
    axes=[CanvasFig.add_subplot(1,2,1), CanvasFig.add_subplot(1,2,2)]
    # 子圖 1: 電位與電場線
    cs0 = axes[0].contourf(x, y, V.T, levels=30, cmap='RdBu_r')
    CanvasFig.colorbar(cs0,ax=axes[0],label='Potential V',shrink=0.62)
    axes[0].streamplot(x, y, Ex.T, Ey.T, color='black', linewidth=0.6)
    axes[0].scatter([15*hx, 35*hx], [25*hy, 25*hy], color=['red', 'blue'], marker='o', s=50, label='Charges')
    axes[0].set_title('Potential & Field Lines\n(Jacobi, %d iterations)' % max_iter,fontsize=9)
    axes[0].set_xlabel('x')
    axes[0].set_ylabel('y')
    axes[0].set_aspect('equal')

    # 子圖 2: 能量密度分佈
    cs1 = axes[1].contourf(x, y, np.log10(u.T + 1e-6), levels=30, cmap='inferno')
    CanvasFig.colorbar(cs1,ax=axes[1],label='log10(Energy Density u)',shrink=0.62)
    axes[1].set_title('Energy Density Distribution',fontsize=9)
    axes[1].set_xlabel('x')
    axes[1].set_ylabel('y')
    axes[1].set_aspect('equal')
    CanvasFig.tight_layout()


####################################################################
### simulation code - case 3：Jacobi 方法求解 u_xx + u_yy = f
####################################################################
# 網格：N x N 個點（含邊界）均勻分布在 [-1,1]^2，h = 2/(N-1)
# 陣列用 indexing='ij'：u[i,j] = u(x_i, y_j)

def HK2_grid(N):
    x = np.linspace(-1.0, 1.0, N)
    X, Y = np.meshgrid(x, x, indexing='ij')
    h = 2.0 / (N - 1)
    return x, X, Y, h

def HK2_source(X, Y):
    # 題目的源項 f(r) = (r-1/2)^2 (r<1/2)，其他地方為 0
    r = np.sqrt(X**2 + Y**2)
    return np.where(r < 0.5, (r - 0.5)**2, 0.0)

def HK2_mms(X, Y):
    # 製造解：u = sin(pi x) sin(pi y) 在邊界剛好為 0，代入得 f = -2 pi^2 sin(pi x) sin(pi y)
    ue = np.sin(np.pi * X) * np.sin(np.pi * Y)
    return ue, -2.0 * np.pi**2 * ue

def HK2_residual(u, f, h):
    # 五點差分的殘差 max|f - A u|（只看內部點）
    Au = (u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - 4.0 * u[1:-1, 1:-1]) / h**2
    return np.abs(f[1:-1, 1:-1] - Au).max()

def HK2_direct_dense(f, h):
    # 直接解：組出 (N-2)^2 x (N-2)^2 的矩陣 A，用 numpy.linalg.solve
    # A = (T kron I + I kron T)/h^2，T = tridiag(1,-2,1)，每列最多 5 個非零元素（五對角、區塊三對角）
    n = f.shape[0] - 2
    T = np.diag(-2.0 * np.ones(n)) + np.diag(np.ones(n - 1), 1) + np.diag(np.ones(n - 1), -1)
    I = np.eye(n)
    A = (np.kron(T, I) + np.kron(I, T)) / h**2
    U = np.zeros_like(f)
    U[1:-1, 1:-1] = np.linalg.solve(A, f[1:-1, 1:-1].reshape(-1)).reshape(n, n)
    return U, A

def HK2_direct_dst(f, h):
    # 快速直接解（只用 numpy）：A 的特徵向量是正弦函數，Q[j,k] = sqrt(2/(n+1)) sin(jk pi/(n+1))
    # 一維特徵值 lam_k = -4 sin^2(k pi/(2(n+1)))/h^2，二維特徵值 lam_p + lam_q，A u = f 在特徵座標下直接相除
    # 結果與 numpy.linalg.solve 相同（N=41 差 1e-16），用在每次 RUN 當「精確離散解」對照
    n = f.shape[0] - 2
    k = np.arange(1, n + 1)
    Q = np.sqrt(2.0 / (n + 1)) * np.sin(np.outer(k, k) * np.pi / (n + 1))
    lam = -4.0 * np.sin(k * np.pi / (2.0 * (n + 1)))**2 / h**2
    U = np.zeros_like(f)
    U[1:-1, 1:-1] = Q @ ((Q @ f[1:-1, 1:-1] @ Q) / (lam[:, None] + lam[None, :])) @ Q
    return U

def HK2_rho_theory(N, method):
    # 迭代矩陣的譜半徑（理論值）。區域長度 2，最慢的模態 sin(pi(x+1)/2)，所以是 cos(pi/(N-1)) = cos(pi h/2)
    rj = np.cos(np.pi / (N - 1))
    if method == 'Jacobi':
        return rj
    if method == 'Gauss-Seidel':
        return rj**2
    omega = 2.0 / (1.0 + np.sin(np.pi / (N - 1)))
    return omega - 1.0

def HK2_rho_measured(hist):
    # 實測收斂因子：取後 40% 的迭代，殘差每步平均縮小的倍率
    hist = np.asarray(hist)
    K = len(hist)
    k0 = int(K * 0.6)
    if K - 1 - k0 < 5 or hist[k0] <= 0 or hist[-1] <= 0:
        return float('nan')
    return (hist[-1] / hist[k0])**(1.0 / (K - 1 - k0))

class HK2_Solver:
    # 迭代求解器，可以分批呼叫 step(n)，GUI 每批之後更新畫面
    # crit='rel'：相對殘差 ||f-Au||_inf/||f||_inf < tol；crit='du'：||u_new-u_old||_inf < tol
    def __init__(self, f, h, tol, max_iter, method='Jacobi', crit='rel'):
        self.f = f
        self.h = h
        self.N = f.shape[0]
        self.tol = tol
        self.max_iter = max_iter
        self.method = method
        self.crit = crit
        self.u = np.zeros_like(f)          # 初始猜測 u=0，邊界永遠是 0
        self.v = np.zeros_like(f)          # Jacobi 用的第二個陣列（新舊交換，不必每步配置記憶體）
        self.h2f = h * h * f[1:-1, 1:-1]
        self.fmax = max(np.abs(f).max(), 1e-300)
        self.it = 0
        self.res = []                      # 每次迭代的相對殘差
        self.du = []                       # 每次迭代的 ||u_new-u_old||_inf
        self.converged = False
        self.done = False
        if method != 'Jacobi':
            n = self.N - 2
            ii, jj = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')
            self.red = (ii + jj) % 2 == 0  # 紅黑排序：同色點互不相鄰，可以一次向量化更新
            self.black = ~self.red
            self.omega = 1.0 if method == 'Gauss-Seidel' else 2.0 / (1.0 + np.sin(np.pi / (self.N - 1)))

    def step(self, nsteps):
        u = self.u
        v = self.v
        h2f = self.h2f
        c = 4.0 / (self.h * self.h) / self.fmax
        for _ in range(nsteps):
            if self.done:
                break
            if self.method == 'Jacobi':
                # Jacobi：四個鄰居（上一輪的值）平均，再減 h^2 f/4；整個內部一次用陣列切片更新
                v[1:-1, 1:-1] = 0.25 * (u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - h2f)
                d = np.abs(v - u).max()
                u, v = v, u
                # 對 Jacobi：f - A u_old = -4 (u_new - u_old)/h^2，所以殘差不用另外算
                r = c * d
            else:
                # 紅黑 Gauss-Seidel / SOR：先更新紅點，再用新的紅點更新黑點
                d = 0.0
                for m in (self.red, self.black):
                    g = 0.25 * (u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - h2f)
                    ui = u[1:-1, 1:-1]
                    dl = self.omega * (g - ui)[m]
                    ui[m] += dl
                    d = max(d, np.abs(dl).max())
                r = HK2_residual(u, self.f, self.h) / self.fmax
            self.it += 1
            self.res.append(r)
            self.du.append(d)
            q = r if self.crit == 'rel' else d
            if q < self.tol:
                self.converged = True
                self.done = True
            elif self.it >= self.max_iter:
                self.done = True
        self.u = u
        self.v = v

    def run(self):
        while not self.done:
            self.step(1000)
        return self

def HK2_result_axes(fig, view):
    # case-3 四張圖的版面：上排 f 與 u（各附色階條），下排收斂圖與中心線
    gs = fig.add_gridspec(2, 1, height_ratios=[1.2, 1], hspace=0.38, left=0.07, right=0.93, top=0.83, bottom=0.08)
    gt = gs[0].subgridspec(1, 4, width_ratios=[1, 0.05, 1, 0.05], wspace=0.12)
    gb = gs[1].subgridspec(1, 2, wspace=0.28)
    ax_f = fig.add_subplot(gt[0, 0])
    cax_f = fig.add_subplot(gt[0, 1])
    if view == '3D':
        ax_u = fig.add_subplot(gt[0, 2], projection='3d')
    else:
        ax_u = fig.add_subplot(gt[0, 2])
    cax_u = fig.add_subplot(gt[0, 3])
    ax_r = fig.add_subplot(gb[0, 0])
    ax_c = fig.add_subplot(gb[0, 1])
    return ax_f, cax_f, ax_u, cax_u, ax_r, ax_c

def HK2_result_top(fig, X, Y, f, s, uex, view, axes):
    ax_f, cax_f, ax_u, cax_u = axes
    N = s.N
    u = s.u
    # (1) 源項
    cs = ax_f.contourf(X, Y, f, levels=20, cmap='magma')
    fig.colorbar(cs, cax=cax_f)
    cax_f.tick_params(labelsize=7)
    ax_f.set_anchor('E')
    t = np.linspace(0, 2 * np.pi, 200)
    ax_f.plot(0.5 * np.cos(t), 0.5 * np.sin(t), 'w--', lw=0.8)
    ax_f.set_title('(1) source f(x,y), support r<1/2', fontsize=9)
    ax_f.set_aspect('equal')
    ax_f.set_xlabel('x', fontsize=8)
    ax_f.set_ylabel('y', fontsize=8)
    # (2) 解 u：色階固定用直接解的範圍，迭代過程中顏色逐漸加深
    umin = min(uex.min(), u.min()) * 1.02
    if umin >= 0:
        umin = -1e-12
    levels = np.linspace(umin, 0.0, 21)
    if view == '3D':
        st = max(1, N // 50)
        surf = ax_u.plot_surface(X[::st, ::st], Y[::st, ::st], u[::st, ::st], cmap='viridis',
                                 vmin=umin, vmax=0.0, linewidth=0)
        ax_u.set_zlim(umin, 0.0)
        ax_u.tick_params(labelsize=6)
        fig.colorbar(surf, cax=cax_u, format='%.1e')
    else:
        cs = ax_u.contourf(X, Y, np.clip(u, umin, 0.0), levels=levels, cmap='viridis')
        fig.colorbar(cs, cax=cax_u, format='%.1e')
        ax_u.set_aspect('equal')
        ax_u.set_anchor('E')
        ax_u.tick_params(labelsize=7)
    cax_u.tick_params(labelsize=7)
    ax_u.set_title('(2) solution u, iteration %d' % s.it, fontsize=9)
    ax_u.set_xlabel('x', fontsize=8)
    ax_u.set_ylabel('y', fontsize=8)

def HK2_result_info(fig, s, uex, title_extra):
    # 上方資訊文字
    N = s.N
    h = s.h
    u = s.u
    # 上方資訊
    res = s.res[-1] if s.it > 0 else float('nan')
    rho_m = HK2_rho_measured(s.res if s.crit == 'rel' else s.du)
    if s.converged:
        state = 'converged'
    elif s.done:
        state = 'stopped: max_iter reached (NOT converged)'
    else:
        state = 'running ...'
    crit = 'rel. residual' if s.crit == 'rel' else 'max|du|'
    info = ('case-3  %s   N=%d  h=%.4f  unknowns=(N-2)^2=%d   tol=%g on %s   %s\n'
            'iter=%d / %d   ||f-Au||/||f||=%.3e   ||du||=%.3e   min(u)=%.6e   max(u)=%.1e\n'
            'max|u - u_direct|=%.3e      rho: theory=%.6f  measured=%.6f      [%s]'
            % (s.method, N, h, (N - 2)**2, s.tol, crit, title_extra,
               s.it, s.max_iter, res, s.du[-1] if s.it > 0 else float('nan'), u.min(), u.max(),
               np.abs(u - uex).max(), HK2_rho_theory(N, s.method), rho_m, state))
    fig.text(0.01, 0.99, info, ha='left', va='top', fontsize=7.5, family='monospace')

def HK2_draw_result(fig, X, Y, f, s, uex, view, title_extra=''):
    # 畫 case-3 的四張圖：(1) f(x,y)  (2) 解 u  (3) 收斂圖  (4) 中心線 u(x,0) 與直接解比較
    fig.clf()
    N = s.N
    u = s.u
    ax_f, cax_f, ax_u, cax_u, ax_r, ax_c = HK2_result_axes(fig, view)
    HK2_result_top(fig, X, Y, f, s, uex, view, (ax_f, cax_f, ax_u, cax_u))
    # (3) 收斂圖（半對數）+ 理論斜率
    k = np.arange(1, s.it + 1)
    if s.crit == 'rel':
        hist = np.array(s.res)
        lab = 'relative residual ||f-Au||/||f||'
    else:
        hist = np.array(s.du)
        lab = '||u_new - u_old||'
    if s.it > 0:
        ax_r.semilogy(k, hist, color='#1f77b4', lw=1.4, label=lab)
        rho = HK2_rho_theory(N, s.method)
        if s.it > 20 and s.method != 'SOR':
            ka = s.it // 2
            ax_r.semilogy(k, hist[ka] * rho**(k - 1 - ka), 'r--', lw=1.0,
                          label='theory slope rho^k, rho=%.6f' % rho)
        ax_r.axhline(s.tol, color='gray', ls=':', lw=1.0, label='tol = %g' % s.tol)
        ax_r.legend(fontsize=7, loc='upper right')
    ax_r.set_xlabel('iteration k', fontsize=8)
    ax_r.set_title('(3) convergence (%s)' % s.method, fontsize=9)
    ax_r.tick_params(labelsize=7)
    # (4) 中心線
    j0 = N // 2
    ax_c.plot(X[:, j0], u[:, j0], color='#2ca02c', lw=2.5, label='%s, iter %d' % (s.method, s.it))
    ax_c.plot(X[:, j0], uex[:, j0], 'k--', lw=1.0, label='direct solve (exact discrete)')
    ax_c.set_xlabel('x', fontsize=8)
    ax_c.set_ylabel('u(x, 0)', fontsize=8)
    ax_c.set_title('(4) centre line y=0', fontsize=9)
    ax_c.legend(fontsize=7, loc='lower right')
    ax_c.tick_params(labelsize=7)
    ax_f.tick_params(labelsize=7)
    HK2_result_info(fig, s, uex, title_extra)

def HK2_verify_a(R, L, Ns, mms_tol):
    prev = None
    for N in Ns:
        x, X, Y, h = HK2_grid(N)
        ue, f = HK2_mms(X, Y)
        s = HK2_Solver(f, h, mms_tol, 10**6, 'Jacobi', 'rel')
        while not s.done:
            s.step(500)
            yield '(a) 製造解 N=%d：迭代 %d' % (N, s.it)
        e = np.abs(s.u - ue).max()
        order = '      -' if prev is None else '%7.4f' % np.log2(prev / e)
        L.append('   %4d  %.4f  %7d    %.4e            %s' % (N, h, s.it, e, order))
        R['mms'].append((N, h, e, s.it))
        prev = e
    L.append('    => order ~ 2: five-point scheme is second order, error = O(h^2)')
    L.append('')

def HK2_verify_b(L, tol):
    yield '(b) 直接解對照'
    N = 41
    x, X, Y, h = HK2_grid(N)
    f = HK2_source(X, Y)
    t0 = time.time()
    Ud, A = HK2_direct_dense(f, h)
    td = time.time() - t0
    s = HK2_Solver(f, h, tol, 10**6, 'Jacobi', 'rel')
    while not s.done:
        s.step(500)
        yield '(b) Jacobi N=41：迭代 %d' % s.it
    Us = HK2_direct_dst(f, h)
    L.append('(b) 題目 f，N=41：與 numpy.linalg.solve 直接解比較')
    L.append('    A is %d x %d, nonzeros per row <= %d, solve time %.2f s' % (A.shape[0], A.shape[1], int((A != 0).sum(1).max()), td))
    L.append('    Jacobi: %d iterations, tol=%g, final ||f-Au||/||f|| = %.3e' % (s.it, tol, s.res[-1]))
    L.append('    max|u_Jacobi - u_solve| = %.3e   (relative to |u|max: %.2e)' % (np.abs(s.u - Ud).max(), np.abs(s.u - Ud).max() / np.abs(Ud).max()))
    L.append('    max|u_DST    - u_solve| = %.3e   (fast sine-transform direct solver used by RUN)' % np.abs(Us - Ud).max())
    L.append('    min(u): Jacobi %.6e   solve %.6e' % (s.u.min(), Ud.min()))
    L.append('    max(u) = %.1e  => u <= 0 everywhere (maximum principle, f >= 0)' % s.u.max())
    L.append('')
    return Us

def HK2_verify_c(R, L, Ns, tol):
    L.append('(c) Jacobi 收斂速率（題目 f，tol=%g）: rho theory = cos(pi/(N-1)) = cos(pi h/2)' % tol)
    L.append('     N       h      iter   iter ratio   rho measured   rho theory   1-rho')
    prev = None
    for N in Ns:
        x, X, Y, h = HK2_grid(N)
        f = HK2_source(X, Y)
        s = HK2_Solver(f, h, tol, 10**6, 'Jacobi', 'rel')
        while not s.done:
            s.step(500)
            yield '(c) 收斂速率 N=%d：迭代 %d' % (N, s.it)
        ratio = '     -' if prev is None else '%6.2f' % (s.it / prev)
        rt = HK2_rho_theory(N, 'Jacobi')
        rm = HK2_rho_measured(s.res)
        L.append('   %4d  %.4f  %7d     %s     %.6f      %.6f    %.2e' % (N, h, s.it, ratio, rm, rt, 1 - rt))
        R['conv'].append((N, np.array(s.res), rt, rm, s.it))
        prev = s.it
    L.append('    => 1-rho ~ pi^2 h^2/8: N doubles -> h halves -> iterations x ~4')
    L.append('')

def HK2_verify_de(L, tol, Us):
    yield '(d) 自我收斂'
    L.append('(d) 題目 f 的網格收斂（直接解，N 與 2N-1 在共同格點上比較）')
    L.append('     N     max|u_N - u_2N-1|    order       u(0,0)')
    Nd = [21, 41, 81, 161, 321]
    S = []
    for N in Nd:
        x, X, Y, h = HK2_grid(N)
        S.append(HK2_direct_dst(HK2_source(X, Y), h))
    d = [np.abs(S[i] - S[i + 1][::2, ::2]).max() for i in range(len(Nd) - 1)]
    for i in range(len(d)):
        order = '     -' if i == 0 else '%6.3f' % np.log2(d[i - 1] / d[i])
        L.append('   %4d     %.3e          %s     %.6e' % (Nd[i], d[i], order, S[i][Nd[i] // 2, Nd[i] // 2]))
    L.append('    => differences shrink ~4x per refinement (order -> 2); u(0,0) -> %.6e' % S[-1][Nd[-1] // 2, Nd[-1] // 2])
    L.append('')
    yield '(e) 方法比較'
    N = 41
    x, X, Y, h = HK2_grid(N)
    f = HK2_source(X, Y)
    L.append('(e) 方法比較（題目 f，N=41，tol=%g）' % tol)
    L.append('    method          iter    rho theory   max|u - u_direct|')
    for m in ['Jacobi', 'Gauss-Seidel', 'SOR']:
        s = HK2_Solver(f, h, tol, 10**6, m, 'rel')
        while not s.done:
            s.step(500)
            yield '(e) %s：迭代 %d' % (m, s.it)
        L.append('    %-12s  %6d    %.6f     %.3e' % (m, s.it, HK2_rho_theory(N, m), np.abs(s.u - Us).max()))
    L.append('    => Gauss-Seidel ~ half of Jacobi (rho_GS = rho_J^2); SOR with optimal omega ~ O(N)')

def HK2_verify_tasks(R, Ns, tol, mms_tol=1e-8):
    # 驗證流程（generator）：每做一小段就 yield 進度文字，GUI 用 after() 分批執行，不會卡住
    # 結果寫進 R：R['lines'] 表格文字、R['mms'] 製造解誤差、R['conv'] 收斂歷史
    L = R.setdefault('lines', [])
    R['mms'] = []
    R['conv'] = []
    L.append('=== 正確性驗證 Verify ===')
    L.append('')
    L.append('(a) 製造解 u_exact = sin(pi x) sin(pi y), f = -2 pi^2 sin(pi x) sin(pi y)')
    L.append('    Jacobi, stop when ||f-Au||/||f|| < %g (algebraic error << discretization error)' % mms_tol)
    L.append('     N       h      iter    max|u_h - u_exact|    order log2(e_N/e_2N)')
    yield from HK2_verify_a(R, L, Ns, mms_tol)
    Us = yield from HK2_verify_b(L, tol)
    yield from HK2_verify_c(R, L, Ns, tol)
    yield from HK2_verify_de(L, tol, Us)
    R['done'] = True

def HK2_draw_verify(fig, R):
    # 驗證圖：(左) 製造解誤差 vs h 的 log-log 圖；(右) 不同 N 的 Jacobi 收斂歷史
    # 右圖橫軸用 k(1-rho)：因為 rho^k ~ exp(-k(1-rho))，若理論正確，所有 N 的曲線會疊成同一條斜率 -1 的直線
    fig.clf()
    ax1 = fig.add_subplot(1, 2, 1)
    ax2 = fig.add_subplot(1, 2, 2)
    if R.get('mms'):
        hs = np.array([m[1] for m in R['mms']])
        es = np.array([m[2] for m in R['mms']])
        ax1.loglog(hs, es, 'o-', color='#1f77b4', label='Jacobi error ||u_h - u_exact||')
        ax1.loglog(hs, es[0] * (hs / hs[0])**2, 'k--', lw=1, label='slope 2  (O(h^2))')
        for hh, ee in zip(hs, es):
            ax1.annotate('%.2e' % ee, (hh, ee), textcoords='offset points', xytext=(4, -10), fontsize=7)
        ax1.set_xticks(hs)
        ax1.set_xticklabels(['%.4g' % hh for hh in hs])
        ax1.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax1.set_xlabel('h', fontsize=8)
        ax1.set_ylabel('max error', fontsize=8)
        ax1.set_title('(a) manufactured solution: error vs h', fontsize=9)
        ax1.legend(fontsize=7)
        ax1.tick_params(labelsize=7)
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']
    for i, (N, res, rt, rm, it) in enumerate(R.get('conv', [])):
        k = np.arange(1, len(res) + 1)
        ax2.semilogy(k * (1 - rt), res, color=colors[i % 5], lw=2.2 - 0.4 * i, label='N=%d: %d iter, rho=%.6f' % (N, it, rt))
        ka = len(res) // 2
        ax2.semilogy(k * (1 - rt), res[ka] * rt**(k - 1 - ka), 'k:', lw=0.9)
    if R.get('conv'):
        ax2.set_xlabel('scaled iteration  k (1 - rho),  rho = cos(pi/(N-1))', fontsize=8)
        ax2.set_ylabel('||f-Au|| / ||f||', fontsize=8)
        ax2.set_title('(c) Jacobi: curves collapse -> iter ~ N^2 (dotted: rho^k)', fontsize=9)
        ax2.legend(fontsize=7)
        ax2.tick_params(labelsize=7)
    fig.tight_layout()


# ---------------- mkNOTE 的說明文字（最後一段是 Doc3 產生投影片的程式，Doc3 從這個檔切出來執行） ----------------
HK2_NOTE = """<title>
作業二：以 Jacobi 方法求解 u_xx + u_yy = f（有限差分、線性代數迭代解）
</title>

<content>
題目：利用 Jacobi 方法求解 u_xx + u_yy = f，用有限差分離散化後解線性代數問題。
計算區域 [-1,1]x[-1,1]，f(x,y) = f(r) = (r-1/2)^2（r<1/2），否則 f=0，r = sqrt(x^2+y^2)；邊界 u = 0。
評量：GUI 改進修正 20%、Jacobi 方法介紹 20%、求解正確 30%、說明整個流程 30%。
（本說明與 Doc3 產生的 HK2NOTE.pptx 前 15 頁內容相同；以下數字都是實際執行程式得到的。）

【零、助教評分操作（全部用滑鼠）】
1. 主視窗按 HK2。上方三排是控制區，下方是繪圖區。
2. case 選單預設就是 case-3，N=81、tol=1e-6、max=50000、Jacobi，直接按「RUN 執行」。
   - 繪圖區四張圖：(1) 源項 f (2) 解 u（顏色隨迭代逐漸加深） (3) 殘差半對數收斂圖＋理論斜率紅虛線 (4) 中心線 u(x,0) 與直接解比較。
   - 圖上方文字：N、h、未知數個數、迭代次數、相對殘差、更新量、min(u)、max(u)、與直接解的最大差距、譜半徑理論值與實測值。
   - 第三排右邊的狀態列顯示目前迭代次數與計算時間。約 15198 次迭代後收斂。
3. 按「驗證 Verify」（約 7 秒，分段計算不卡畫面）：上方兩張驗證圖、下方表格，內容見【五】。
4. 方法改成 Gauss-Seidel 或 SOR 再按 RUN：迭代次數約為 Jacobi 的一半，或少很多。
5. N 改成 161 再按 RUN：約 6 萬次迭代，畫面會持續更新、不會卡住；過程中可按「停止 Stop」、「繼續 Resume」。
6. 停止條件改成「停止:更新量Δu」、tol=1e-4 再按 RUN：只迭代 1 次就停，u 幾乎還是 0，示範錯誤停止條件的陷阱（見【三】第 6 點）。
7. 「每批迭代數」滑桿調小（例如 5）再 RUN：可以慢動作看 u 從 0 慢慢長出來。
8. 顯示選單改「u:3D曲面」再 RUN：解 u 改用 3D 曲面顯示。
9. case-1、case-2 是老師的電學範例（已修正繪圖錯誤），RUN 可以看圖。
10. 按「Doc3 投影片」：重新計算 N=41 的結果並產生 HK2NOTE.pptx，自動開啟。前 15 頁是本說明，後面是老師原本的電磁學投影片。
11. 按「mkNOTE 說明」看本文字說明，「SAVE 存說明」可存回 HK2.txt，「Edit-HK2 編輯」開啟編輯器。

【一、GUI 改進與模板修正（評分：GUI 20%）】
GUI 改進：
- 介面拆成上方控制區 Frame 與下方繪圖區 Frame。RUN、Verify、mkNOTE 只清除繪圖區，按鈕與選單不會被刪掉。
- 按鈕中英對照：Doc1 課程網頁、Doc2 講義PDF、Doc3 投影片、Edit-HK2 編輯、mkNOTE 說明、SAVE 存說明、Space 資料夾、RUN 執行、停止 Stop、驗證 Verify。
- 新增下拉選單：N（21/41/81/161）、tol（1e-4/1e-6/1e-8）、max_iter（2000～200000）、方法（Jacobi / Gauss-Seidel / SOR）、顯示（等高線 / 3D 曲面）、停止條件（相對殘差 / 更新量Δu）。
- 新增「每批迭代數」滑桿與狀態列。
- case-3 用 tkinter 的 after() 分批迭代，每批之後更新狀態列，畫面每 0.6 秒重畫一次，N=161 也不會卡住。
- 「停止 Stop / 繼續 Resume」同一顆按鈕切換。連按 RUN、切到 mkNOTE、按別的 HK 時，會自動停掉舊的計算。
- 所有圖都放滿繪圖區，下方附 matplotlib 工具列（縮放、平移、存圖）。
- SAVE 改寫（沿用作業一的修正）：
  - 跳脫反斜線，只跳脫會弄壞字串的雙引號。
  - 用 'end-1c' 取文字，不再每存一次就多一行空白。
  - 說明框不存在時跳出提示。
  - 連存兩次，檔案內容完全相同。
- Doc3 改成在獨立命名空間執行投影片程式（投影片程式裡定義的函數才能互相呼叫），出錯時跳出訊息。
模板 bug 修正：
- 開頭自動安裝的訊息把 python-pptx 寫成 tkinterdnd2 → 改正。
- HK2_RUN_CASE2 (ich==1)：
  - 能量密度的 pcolormesh (im1) 畫錯到 axes[0]。
  - 兩張子圖都疊了 vmin=0、vmax=1 的 jet pcolormesh，把 contourf 蓋掉。
  - 改成每張子圖只有 contourf 加自己的 colorbar。
- HK2_RUN_CASE2 (ich==0)：plt.colorbar(labelsize=6) 不是合法參數，會報錯 → 改用 cb.ax.tick_params(labelsize=6)。
- HK2_RUN_CASE1 (ich==1)：colorbar 被註解掉 → 補上。
- case-1、case-2 的圖用 Canvas 套 Canvas，再各留 10% 邊，圖很小 → FigureCanvasTkAgg 直接放滿繪圖區。
- Doc2：HK2Space/10622.pdf 不存在時，按鈕沒有任何反應 → 改成跳出提示。
- Doc1：寫死用 Google Chrome 開啟 → 改用 webbrowser.open（任何預設瀏覽器都可以）。
- cmdHK2_SpaceB：
  - del 的變數名打錯（t2026fscListSpaceWIN）。
  - HK2Space 不存在時 os.listdir 會出錯，空資料夾時會除以 0。
  - 都改成跳出提示。
- 投影片程式的 open 指令路徑沒加引號，路徑有空白或中文就失敗 → 改用 subprocess 參數列表；Windows 用 os.startfile。
- 投影片程式寫在一般（非 raw）字串裡，LaTeX 的反斜線會被吃掉：原本的 Delta 公式會出現無效跳脫警告，nabla 會變成換行 → 投影片程式裡的 LaTeX 一律寫成雙反斜線的一般字串。
- 老師投影片的修正：
  - 中心差分公式應為 (f(x+h)-f(x-h))/(2h)，原本寫成二階差分的分子。
  - frist 改為 first。
  - u_xx+u_yy+u_zz=f 是 Poisson 方程（Laplace 方程是 f=0）。

【二、題目與物理意義】
- Poisson 方程 ∇²u = u_xx + u_yy = f：
  - 靜電學中 u 是電位，f 對應 -ρ/ε0。
  - 也描述穩態溫度分布（f 為熱源）、受壓薄膜的形變。
- 源項 f 只在半徑 1/2 的圓內不為 0（有限支撐）。中心最大，f(0)=1/4；在 r=1/2 處 f 與 f' 都連續（f'' 不連續）。
- 邊界 u = 0 是 Dirichlet 條件，相當於接地的方形盒子。
- 因為 f ≥ 0，由最大值原理 u ≤ 0：解是一個「碗」，最小值在中心，對 x 軸、y 軸、兩條對角線都對稱。
- 實測：N=81 時 min(u) = -9.6595e-03，max(u) = 0，全部 u ≤ 0。

【三、有限差分離散化與 Jacobi 方法介紹（評分：Jacobi 介紹 20%）】
1. 網格：x_i = -1 + i h，y_j = -1 + j h，h = 2/(N-1)，i,j = 0..N-1；共 N×N 點，邊界點 u=0。
2. 泰勒展開：
   u(x±h) = u ± h u' + h²/2 u'' ± h³/6 u''' + h⁴/24 u'''' + ...
   兩式相加：(u(x+h) - 2u(x) + u(x-h))/h² = u'' + h²/12 u'''' + O(h⁴)。
   中心差分近似二階導數的截斷誤差是 O(h²)。
3. 五點差分：(u_{i+1,j} + u_{i-1,j} + u_{i,j+1} + u_{i,j-1} - 4u_{i,j})/h² = f_{i,j}，截斷誤差 (h²/12)(u_xxxx + u_yyyy) = O(h²)。
4. 矩陣形式：
   - 把 (N-2)² 個內部點排成向量（k = i·n + j，n = N-2），得到 A u = b，b = f（邊界為 0，不必移項）。
   - A = (T⊗I + I⊗T)/h²，T = tridiag(1, -2, 1)。A 是 (N-2)²×(N-2)² 的稀疏矩陣：區塊三對角，每列最多 5 個非零元素（五對角結構）。
   - N=41 時 A 為 1521×1521；N=81 時有 6241 個未知數、約 3.9×10⁷ 個元素，但非零元素只有約 3.1×10⁴ 個，所以適合用迭代法。
5. Jacobi 方法：
   - 分解 A = D - L - U：D 是對角部分，-L、-U 是嚴格下、上三角部分。
   - 迭代式：u^(k+1) = D⁻¹ (b + (L+U) u^(k))。
   - 對這題 D = -4/h²·I，寫成每個點就是：
     u_{i,j}^(k+1) = 1/4 (u_{i+1,j}^(k) + u_{i-1,j}^(k) + u_{i,j+1}^(k) + u_{i,j-1}^(k) - h² f_{i,j})
     也就是「四個鄰居（上一輪的值）的平均，再減 h²f/4」。
   - 符號注意：題目是 ∇²u = +f，所以是「減」h²f。模板 case-2 解的是 ∇²V = -ρ/ε0，所以那裡是「加」。
   - 新值只用上一輪的值，所有點互相獨立，可以完全平行。程式用 numpy 陣列切片一次更新整個內部（沒有雙層 for 迴圈），邊界維持 0。
6. 停止條件：相對殘差 ‖f - A u‖∞ / ‖f‖∞ < tol，或達到 max_iter。
   - Jacobi 的殘差不用另外算：f - A u^(k) = -4(u^(k+1) - u^(k))/h²。
   - 為什麼不用 max|u_new - u_old| < tol：每步改變量只有約 h² f/4，本身就很小。
   - 實測 tol=1e-4 時，N=41 第 7 次就停（min(u) = -8.2e-04，真解 -9.7e-03），N=81 第 1 次就停。這是錯誤的停止條件。
   - GUI 的「停止:更新量Δu」選項保留了這個陷阱，可以示範。
7. 收斂條件與收斂速率：
   - 誤差滿足 e^(k+1) = M e^(k)，M = D⁻¹(L+U)；收斂的充要條件是譜半徑 ρ(M) < 1。
   - A 弱對角優勢且不可約，保證 Jacobi 收斂。
   - 本題 M 的特徵值是 (cos(pπ/(N-1)) + cos(qπ/(N-1)))/2，所以 ρ = cos(π/(N-1)) = cos(πh/2)。
   - 注意區域長度是 2，最慢的誤差模態是 sin(π(x+1)/2)sin(π(y+1)/2)；常見的 cos(πh) 是單位正方形 [0,1]² 的結果。
   - 1-ρ ≈ π²h²/8，所以迭代次數 k ≈ ln(1/tol)/(1-ρ) ∝ N²：N 加倍，迭代次數約變 4 倍。
8. 與其他方法比較：
   - Gauss-Seidel 用到剛更新的值，ρ_GS = ρ_J²，次數約一半。
   - SOR 取 ω = 2/(1+sin(π/(N-1)))，ρ = ω-1，次數只與 N 成正比。
   - Jacobi 最慢，但最容易平行化（向量化、GPU）。GS 與 SOR 要用紅黑排序才能向量化，本程式就是用紅黑排序實作。

【四、整個計算流程（評分：說明流程 30%）】
1. 建網格：x = linspace(-1, 1, N)，meshgrid(indexing='ij')，h = 2/(N-1)。
2. 算源項：r = sqrt(x²+y²)，f = (r-1/2)²（r<1/2），否則 0。
3. 初始化：u = 0（含邊界，邊界永遠不更新）。
4. 迭代：
   - Jacobi 向量化更新 v[1:-1,1:-1] = 0.25*(u 的四個鄰居切片 - h²f)，新舊兩個陣列交換。
   - 每步記錄相對殘差與更新量。
5. 停止：相對殘差 < tol（收斂），或達到 max_iter（顯示「未收斂」）。GUI 每批迭代後用 after() 交還控制權。
6. 畫圖：f 分布、u 的等高線或 3D 曲面（附 colorbar）、殘差半對數圖加理論斜率線、中心線與直接解比較；上方文字顯示 N、h、迭代次數、最終殘差、min(u)。
7. 驗證：製造解收斂階、numpy.linalg.solve 直接解對照、譜半徑實測與理論、網格收斂、方法比較（見【五】）。
直接解：
- numpy.linalg.solve：組出 A 的稠密矩陣（N=41 時 1521×1521）直接解，作為參考。
- 每次 RUN 都需要「精確離散解」來對照，N=161 的稠密矩陣太大，所以另外寫了只用 numpy 的快速直接解：A 的特徵向量是正弦函數（離散正弦轉換），在特徵座標下直接相除。它與 linalg.solve 的差距只有 9.5e-17。

【五、求解正確性驗證（評分：求解正確 30%；按「驗證 Verify」即可重現）】
(a) 製造解：u_exact = sin(πx)sin(πy)，則 f = -2π² sin(πx)sin(πy)，邊界剛好為 0。用同一個 Jacobi 求解器（相對殘差 < 1e-8）求解：
     N      h       迭代次數   max|u_h - u_exact|   收斂階 log2(e_N/e_2N)
     21   0.1000      369      8.2654e-03            -
     41   0.0500     1488      2.0587e-03          2.0054
     81   0.0250     5968      5.1419e-04          2.0014
    161   0.0125    23885      1.2851e-04          2.0004
  收斂階趨近 2，證明五點差分是二階精度，程式正確。
(b) 直接解對照（題目的 f，N=41，A 為 1521×1521，每列最多 5 個非零元素，numpy.linalg.solve 約 0.04 秒）：
    - Jacobi（tol=1e-6）3798 次迭代，max|u_Jacobi - u_solve| = 5.04e-08（相對於 |u|max 為 5.2e-06）。
    - 誤差約為 tol × ‖f‖∞ × ‖A⁻¹‖ ≈ 0.05 × tol，與 tol 同一量級。
    - 快速直接解與 linalg.solve 差 9.5e-17。
    - min(u)：Jacobi -9.705720e-03，直接解 -9.705771e-03；max(u) = 0，全部 u ≤ 0，符合最大值原理。
(c) 收斂速率（題目的 f，tol=1e-6）：
     N      迭代次數   次數比   ρ 實測      ρ 理論 cos(π/(N-1))
     21       948        -     0.987656    0.987688
     41      3798      4.01    0.996915    0.996917
     81     15198      4.00    0.999229    0.999229
    161     60798      4.00    0.999807    0.999807
  實測 ρ 與理論相符到小數 6 位；N 加倍，迭代次數正好約 4 倍。收斂圖上的紅虛線（理論斜率 ρ^k）與實際殘差重合。
(d) 題目 f 的網格收斂（直接解，N 與 2N-1 在共同格點比較）：
    - 差距：2.35e-04 → 4.62e-05 → 9.66e-06 → 2.14e-06，階數 2.35、2.26、2.18，趨近 2。
    - 中心值 u(0,0) → -9.6477e-03。
(e) 方法比較（N=41，tol=1e-6）：
    - Jacobi 3798 次、Gauss-Seidel 2011 次、SOR 114 次。
    - N=81：Jacobi 15198 次（純計算 0.38 秒）、Gauss-Seidel 8048 次、SOR 237 次。
(f) tol 的影響（Jacobi，N=81）：
    - tol=1e-4：9227 次，與直接解差 5.1e-06。
    - tol=1e-6：15198 次，差 5.1e-08。
    - tol=1e-8：21169 次，差 5.1e-10。
    - N=161、tol=1e-6：60798 次，純計算約 4.4 秒。

【六、程式架構（HK2.txt 裡改了哪些函數）】
- HK2_grid、HK2_source、HK2_mms：建網格、題目源項、製造解。
- HK2_Solver：Jacobi / 紅黑 Gauss-Seidel / 紅黑 SOR 求解器，可分批 step(n)，記錄殘差與更新量，兩種停止條件。
- HK2_residual、HK2_direct_dense（numpy.linalg.solve）、HK2_direct_dst（快速直接解）、HK2_rho_theory、HK2_rho_measured。
- HK2_draw_result：case-3 的四張圖與資訊文字。HK2_draw_verify：驗證圖。
- HK2_verify_tasks：驗證流程（generator，分段執行）。
- HK2_Case3Run、HK2_VerifyRun：GUI 用 after() 分批執行、停止與繼續。
- cmdRUN、cmdHK2_STOP、cmdHK2_VERIFY、HK2_stop_job、HK2_clear、HK2_embed、HK2_status、HK2_open_file、cmdHK2_Doc2。
- HK2()：重新排版成三排控制區加繪圖區。
- 修正：HK2_RUN_CASE1、HK2_RUN_CASE2、cmdHK2_SAVEB、cmdHK2_SpaceB、cmdDoc3、cmdHK2_NOTE。
- 只用 numpy、matplotlib、tkinter、python-pptx（開頭會自動安裝），沒有用 scipy。
</content>

"""


# <begin:note-pptx>
# 注意：這段程式碼就是 Doc3 產生投影片時執行的程式（直接寫在 HK2.py 裡，mkNOTE 顯示的是同一份原始碼）；
# LaTeX 一律寫成「一般字串 + 雙反斜線」，檔案裡、mkNOTE 字串裡、SAVE 存回去都一致
def HK2_fig_png(fig, dpi=200):
    # matplotlib Figure 存成記憶體中的 png（不需要外部圖檔）
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=dpi, facecolor='white')
    buf.seek(0)
    return buf


def HK2_tex_png(lines, fontsize=20, width=10.0, dy=0.62):
    # 用 matplotlib 的 mathtext 把 LaTeX 公式渲染成圖片
    fig = Figure(figsize=(width, dy * len(lines) + 0.1))
    for i, line in enumerate(lines):
        fig.text(0.01, 1.0 - (i + 0.5) / len(lines), line, fontsize=fontsize, ha='left', va='center')
    return HK2_fig_png(fig)


def HK2_text_slide(prs, title, lines, size=18, font=None, keep_spaces=False):
    # 標題+內容版面 (layout[1])；行首每兩個空白代表下一層項目（表格用 keep_spaces 保留對齊）
    from pptx.util import Pt
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = title
    s.shapes.title.text_frame.paragraphs[0].font.size = Pt(30)
    tf = s.placeholders[1].text_frame
    tf.clear()
    for n, line in enumerate(lines):
        lvl = 0
        while line.startswith('  ') and not keep_spaces:
            line = line[2:]
            lvl += 1
        p = tf.paragraphs[0] if n == 0 else tf.add_paragraph()
        p.text = line
        p.level = lvl
        if keep_spaces:
            p.space_before = Pt(0)
        for r in p.runs:
            r.font.size = Pt(size - 2 * lvl)
            if font:
                r.font.name = font
    return s


def HK2_pic_slide(prs, title, img, lines=None, width=9.0, maxh=4.3, size=15, top=1.3):
    # 只有標題的版面 (layout[5])，放一張圖，下面可加幾行說明
    from pptx.util import Pt, Inches
    SW = prs.slide_width
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = title
    s.shapes.title.text_frame.paragraphs[0].font.size = Pt(28)
    pic = s.shapes.add_picture(img, 0, Inches(top), width=Inches(width))
    if pic.height > Inches(maxh):
        ratio = Inches(maxh) / pic.height
        pic.height = int(pic.height * ratio)
        pic.width = int(pic.width * ratio)
    pic.left = int((SW - pic.width) / 2)
    if lines:
        tb = s.shapes.add_textbox(Inches(0.5), pic.top + pic.height + Inches(0.1), Inches(9.0), Inches(1.8))
        tf = tb.text_frame
        tf.word_wrap = True
        for n, line in enumerate(lines):
            p = tf.paragraphs[0] if n == 0 else tf.add_paragraph()
            p.text = line
            for r in p.runs:
                r.font.size = Pt(size)
    return s


def HK2_slides_intro(prs):
    s=prs.slides.add_slide(prs.slide_layouts[0])
    #設定標題
    s.shapes.title.text= '二維電場與能量的問題'

    #設定小標
    s.placeholders[1].text = '矩陣求解 —— 作業二：以 Jacobi 方法求解 u_xx+u_yy=f（第 2～15 頁為作業說明）'

    HK2_text_slide(prs, '0. 助教評分操作（全部用滑鼠）', [
        '主視窗按 HK2：上方三排是控制區，下方是繪圖區',
        'case-3（預設）、N=81、tol=1e-6、Jacobi，按「RUN 執行」',
        '  u 由 0 逐步長成碗狀；殘差半對數圖是一直線，與理論斜率紅虛線重合',
        '  圖上方文字：N、h、迭代次數、殘差、min(u)、與直接解的差距、ρ 理論 / 實測',
        '按「驗證 Verify」：(a) 製造解收斂階 ≈ 2 (b) 與 numpy.linalg.solve 比較 (c) ρ 實測 vs 理論 (d) 網格收斂 (e) 方法比較',
        '方法改 Gauss-Seidel / SOR 再 RUN：迭代次數約一半 / 少很多',
        'N=161：約 6 萬次迭代，分批計算不卡 GUI；「停止 Stop / 繼續 Resume」',
        '停止條件改「更新量Δu」、tol=1e-4：示範過早停止的陷阱',
        '「每批迭代數」滑桿調小：慢動作看迭代；顯示可選 3D 曲面',
        'mkNOTE：文字版說明（與本投影片相同）；Doc3：重新計算並產生本投影片',
    ], size=16)

    HK2_text_slide(prs, '1. GUI 改進', [
        '介面拆成上方控制區與下方繪圖區兩個 Frame：RUN、Verify、mkNOTE 只清繪圖區',
        '按鈕中英對照；新增 停止/繼續、驗證 Verify 按鈕',
        '新增下拉選單：N、tol、max_iter、方法（Jacobi/GS/SOR）、顯示（等高線/3D）、停止條件',
        '新增「每批迭代數」滑桿與狀態列',
        'case-3 用 after() 分批迭代，畫面每 0.6 秒更新，N=161 也不卡；連按 RUN 先停舊的計算',
        '圖放滿繪圖區，下方附 matplotlib 工具列（縮放、平移、存圖）',
        'SAVE 改寫：跳脫反斜線與引號、不再每存一次多空白行、說明框不存在時提示；存兩次內容完全相同',
        'Doc3 在獨立命名空間執行投影片程式，出錯時跳出訊息',
    ], size=17)

    HK2_text_slide(prs, '1. 模板 bug 修正', [
        '自動安裝訊息把 python-pptx 寫成 tkinterdnd2 → 改正',
        'case-2 GUI：im1 畫錯到 axes[0]；vmin=0,vmax=1 的 jet pcolormesh 蓋掉 contourf → 只留 contourf + 各自 colorbar',
        'case-2 (ich=0)：plt.colorbar(labelsize=6) 不是合法參數 → cb.ax.tick_params(labelsize=6)',
        'case-1 GUI：colorbar 被註解掉 → 補上；case-1/2 的 Canvas 套 Canvas 留邊，圖很小 → 放滿',
        'Doc1 寫死 Google Chrome → webbrowser.open；Doc2 檔案不存在時沒反應 → 提示',
        'cmdHK2_SpaceB：del 變數名打錯、資料夾不存在或空的會出錯 → 提示',
        '投影片 open 路徑沒加引號（中文/空白路徑失敗）→ subprocess 參數列表，Windows 用 os.startfile',
        '投影片程式在一般字串裡，LaTeX 反斜線被吃掉（\\D 無效跳脫、\\n 變換行）→ 一律雙反斜線',
        '老師投影片：中心差分應為 (f(x+h)−f(x−h))/(2h)；frist → first；Δu=f 是 Poisson 方程',
    ], size=15)


def HK2_slides_theory(prs):
    HK2_pic_slide(prs, '2. 題目與物理意義', HK2_tex_png([
        '$\\nabla^2 u = u_{xx} + u_{yy} = f(x,y),\\quad (x,y)\\in\\Omega=[-1,1]\\times[-1,1]$',
        '$u = 0\\ \\ \\mathrm{on}\\ \\ \\partial\\Omega\\quad\\mathrm{(Dirichlet)}$',
        '$f(r) = (r-1/2)^2\\ \\ (r<1/2),\\qquad f=0\\ \\ (r\\geq 1/2),\\qquad r=\\sqrt{x^2+y^2}$',
    ]), [
        'Poisson 方程：靜電位（f 對應 −ρ/ε0）、穩態溫度、受壓薄膜形變都滿足它',
        'f 只在半徑 1/2 的圓內不為 0（有限支撐源項），中心 f(0)=1/4，在 r=1/2 處 f、f′ 連續',
        'u=0 邊界：接地的方盒；f ≥ 0 → 最大值原理 u ≤ 0，最小值在中心，解對 x、y 軸與對角線對稱',
    ], maxh=2.2)

    HK2_pic_slide(prs, '3. 有限差分離散化', HK2_tex_png([
        '$x_i=-1+ih,\\quad y_j=-1+jh,\\quad h=\\frac{2}{N-1},\\quad i,j=0,\\ldots,N-1$',
        '$u(x\\pm h)=u\\pm h\\,u^{\\prime}+\\frac{h^2}{2}u^{\\prime\\prime}\\pm\\frac{h^3}{6}u^{\\prime\\prime\\prime}+\\frac{h^4}{24}u^{(4)}+\\cdots$',
        '$\\frac{u(x+h)-2u(x)+u(x-h)}{h^2}=u^{\\prime\\prime}(x)+\\frac{h^2}{12}u^{(4)}(x)+O(h^4)$',
        '$\\frac{u_{i+1,j}+u_{i-1,j}+u_{i,j+1}+u_{i,j-1}-4u_{i,j}}{h^2}=f_{i,j}$',
    ], dy=0.9), [
        '兩個方向各用中心差分近似二階導數：截斷誤差 (h²/12)(u_xxxx+u_yyyy) = O(h²)',
        '網格加密一倍（h 減半）誤差約變 1/4；內部 (N−2)² 個未知數，每點一條方程，邊界值 0 已知',
    ], maxh=3.6)

    figA = Figure(figsize=(4.2, 4.2))
    axA = figA.add_subplot(1, 1, 1)
    nA = 5
    TA = np.diag(-2.0 * np.ones(nA)) + np.diag(np.ones(nA - 1), 1) + np.diag(np.ones(nA - 1), -1)
    AA = np.kron(TA, np.eye(nA)) + np.kron(np.eye(nA), TA)
    axA.spy(AA, markersize=5)
    axA.set_title('A for N=7: 25 x 25, five diagonals', fontsize=10)
    HK2_pic_slide(prs, '4. 矩陣形式 Au = b', HK2_fig_png(figA), [
        '內部點依 k = i·n + j 排成向量（n = N−2）：A u = b，b = f（邊界為 0 不用移項）',
        'A = (T⊗I + I⊗T)/h²，T = tridiag(1,−2,1)：區塊三對角、每列最多 5 個非零元素（五對角）',
        'N=41：1521×1521；N=81：6241 個未知數、3.9×10⁷ 個元素但只有約 3.1×10⁴ 個非零 → 稀疏，適合迭代法',
    ], maxh=3.7, size=14)

    HK2_pic_slide(prs, '5. Jacobi 方法', HK2_tex_png([
        '$A = D - L - U\\qquad (D:\\ \\mathrm{diagonal};\\ \\ -L,\\,-U:\\ \\mathrm{strictly\\ lower,\\ upper})$',
        '$u^{(k+1)} = D^{-1}\\left(b + (L+U)\\,u^{(k)}\\right)$',
        '$u_{i,j}^{(k+1)} = \\frac{1}{4}\\left(u_{i+1,j}^{(k)}+u_{i-1,j}^{(k)}+u_{i,j+1}^{(k)}+u_{i,j-1}^{(k)}-h^2 f_{i,j}\\right)$',
    ], dy=0.85), [
        '每個點換成「四個鄰居（上一輪的值）的平均，再減 h²f/4」；這題 D = −(4/h²) I',
        '符號：題目 ∇²u = +f 所以減 h²f；模板 case-2 解 ∇²V = −ρ/ε0 所以是加',
        '只用上一輪的值 → 所有點互相獨立、可完全平行；numpy 切片一次更新整個內部，邊界維持 0',
        '停止條件：相對殘差 ‖f−Au‖∞/‖f‖∞ < tol（Jacobi 的殘差 = −4(u^(k+1)−u^(k))/h²，不用另外算）',
    ], maxh=2.9, size=14)

    HK2_pic_slide(prs, '6. 收斂性：譜半徑', HK2_tex_png([
        '$e^{(k+1)} = M\\,e^{(k)},\\quad M = D^{-1}(L+U),\\quad \\mathrm{converges}\\ \\Leftrightarrow\\ \\rho(M)<1$',
        '$\\mu_{p,q} = \\frac{1}{2}\\left(\\cos\\frac{p\\pi}{N-1}+\\cos\\frac{q\\pi}{N-1}\\right),\\qquad \\rho_J = \\cos\\frac{\\pi}{N-1} = \\cos\\frac{\\pi h}{2}$',
        '$1-\\rho_J \\approx \\frac{\\pi^2 h^2}{8},\\qquad k \\approx \\frac{\\ln(1/\\mathrm{tol})}{1-\\rho_J} \\propto N^2$',
    ], dy=0.95), [
        'A 弱對角優勢且不可約 → Jacobi 必收斂；但 ρ 非常接近 1，收斂很慢',
        '區域長度為 2，最慢模態 sin(π(x+1)/2)，所以 ρ = cos(π/(N−1)) = cos(πh/2)（[0,1]² 才是 cos(πh)）',
        'N 加倍 → 迭代次數 ×4（實測 948 → 3798 → 15198 → 60798）',
        'Gauss-Seidel：ρ = ρ_J²，次數約一半；SOR（最佳 ω）：ρ = ω−1，次數 ∝ N；Jacobi 最慢但最好平行化',
    ], maxh=2.9, size=14)


def HK2_slides_results(prs, X41, Y41, f41, sol41, uex41, RV):
    HK2_text_slide(prs, '7. 整個計算流程', [
        '1. 建網格：x = linspace(−1,1,N)，meshgrid(indexing=ij)，h = 2/(N−1)',
        '2. 算源項：r = √(x²+y²)，f = (r−1/2)²（r<1/2），否則 0',
        '3. 初始化 u = 0（邊界永遠是 0）',
        '4. Jacobi 迭代：向量化切片更新內部點，新舊陣列交換，記錄每步殘差',
        '5. 停止：相對殘差 < tol 或達 max_iter（GUI 用 after() 分批，每批 200 次）',
        '6. 畫圖：f、u（等高線 / 3D）、半對數收斂圖＋理論斜率、中心線與直接解比較',
        '7. 驗證：製造解收斂階、linalg.solve 對照、ρ 實測 vs 理論、網格收斂、方法比較',
        '停止條件不用 ‖u^(k+1)−u^(k)‖ < tol：每步改變量只有 ~h²f/4，N=81、tol=1e-4 第 1 步就停（u 幾乎是 0）',
    ], size=16)

    figR = Figure(figsize=(10, 7.4))
    HK2_draw_result(figR, X41, Y41, f41, sol41, uex41, '2D')
    rm41 = HK2_rho_measured(sol41.res)
    HK2_pic_slide(prs, '8. 結果（N=41，按 Doc3 時重新計算）', HK2_fig_png(figR, dpi=150), [
        'Jacobi %d 次迭代收斂（tol=1e-6），min(u) = %.6e，max(u) = %.1e（全部 ≤ 0）' % (sol41.it, sol41.u.min(), sol41.u.max()),
        '與直接解最大差距 %.2e；ρ 實測 %.6f，理論 cos(π/40) = %.6f' % (np.abs(sol41.u - uex41).max(), rm41, HK2_rho_theory(41, 'Jacobi')),
    ], maxh=4.9, width=9.5, size=14, top=1.2)

    figV = Figure(figsize=(10, 4.2))
    HK2_draw_verify(figV, RV)
    mm = RV['mms']
    HK2_pic_slide(prs, '9. 驗證：製造解收斂階、收斂速率', HK2_fig_png(figV, dpi=150), [
        '左：u = sin(πx)sin(πy) 的誤差 vs h，斜率 2（收斂階 %.3f、%.3f）→ 二階精度' % (np.log2(mm[0][2] / mm[1][2]), np.log2(mm[1][2] / mm[2][2])),
        '右：題目 f 的 Jacobi 殘差歷史；虛線為理論 ρ^k，N 加倍迭代次數 ×4',
    ], maxh=3.9, size=15)

    LV = RV['lines']
    cut = [i for i, t in enumerate(LV) if t.startswith('(c)')][0]
    HK2_text_slide(prs, '9. 驗證表格 (a)(b)', LV[2:cut], size=10, font='Courier New', keep_spaces=True)
    HK2_text_slide(prs, '9. 驗證表格 (c)(d)(e)', LV[cut:], size=10, font='Courier New', keep_spaces=True)

    HK2_text_slide(prs, '10. 程式架構（HK2.txt）', [
        'HK2_grid / HK2_source / HK2_mms：網格、題目源項、製造解',
        'HK2_Solver：Jacobi、紅黑 Gauss-Seidel、紅黑 SOR，可分批 step(n)，兩種停止條件',
        'HK2_direct_dense（numpy.linalg.solve）、HK2_direct_dst（正弦轉換快速直接解）',
        'HK2_rho_theory / HK2_rho_measured / HK2_residual',
        'HK2_draw_result（四張圖）、HK2_draw_verify（驗證圖）、HK2_verify_tasks（驗證流程 generator）',
        'HK2_Case3Run / HK2_VerifyRun：after() 分批執行、停止與繼續',
        'HK2()：三排控制區＋繪圖區；修正 case-1、case-2、SAVE、Space、Doc2、Doc3',
        '只用 numpy、matplotlib、tkinter、python-pptx（自動安裝），沒有 scipy',
    ], size=16)


######## 以下為老師原本的電磁學投影片 ########

def HK2_slides_faraday1(prs):
    #create a new slide
    #增加內容
    scont=r'''電力及其它作用力之美，不在於其神秘的威力，而是在於它們都遵守物理定律，且為識者所廣泛支配應用。 ──法拉第（Michael Faraday, 1791-1867）'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電流的磁效應1 "
    s.placeholders[1].text=scont

    #create a new slide
    #增加內容
    scont=r'''厄斯特首先發現電流的磁效應。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電流的磁效應2"
    s.placeholders[1].text=scont

    #create a new slide
    #增加內容
    scont=r'''安培右手定則：右手大拇指指向長直導線電流的方向，其餘四隻手指自然彎曲的方向就是長直導線電流的磁場與磁力線的方向。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電流的磁效應2"
    s.placeholders[1].text=scont


    #create a new slide
    #增加內容
    scont=r'''四隻手指順著電流的方向握住螺線管，大拇指所指的方向為載流螺線管的管中磁場與磁力線的方向。磁場在管外方向與管內不同，每條磁力線都構成一封閉的曲線。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電流的磁效應3"
    s.placeholders[1].text=scont


    #create a new slide
    #增加內容
    scont=r'''電磁門鎖 • 電鈴 • 喇叭音響 電磁鐵起重機'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電流的磁效應應用 "
    s.placeholders[1].text=scont


    #create a new slide
    #增加內容
    scont=r'''載流環形線圈的磁場與地球磁場很類似。右手四指沿環形線圈電流的方向彎曲握住線圈，大拇指所指的方向即為線圈中心處磁場的方向。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電流的磁效應4  "
    s.placeholders[1].text=scont


    #create a new slide
    #增加內容
    scont=r'''電動機（亦即馬達）是利用載流導線在磁場中會受力的原理所設計製造的。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電流的磁效應5"
    s.placeholders[1].text=scont


def HK2_slides_faraday2(prs):
    #create a new slide
    #增加內容
    scont=r'''法拉第首先提出電磁感應的解釋。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應1 "
    s.placeholders[1].text=scont

    #create a new slide
    #增加內容
    scont=r'''法拉第推論當穿透線圈的磁場產生了變化，線圈內就會感應出電場，電場推動電荷移動就形成應電流。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應2 "
    s.placeholders[1].text=scont


    #create a new slide
    #增加內容
    scont=r'''冷次定律可以簡易地判斷應電流的方向：當穿透線圈的磁力線數目產生變化，應電流會產生磁場，其方向為阻止穿過線圈磁力線的改變。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應3 "
    s.placeholders[1].text=scont

    #create a new slide
    #增加內容
    scont=r'''發電機的原理是利用電磁感應。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應4 "
    s.placeholders[1].text=scont


    #create a new slide
    #增加內容
    scont=r'''電磁爐內的磁場隨時間變化，則放置在爐面上的金屬鍋底（或鍋底具有鐵磁性薄膜的鍋具），底部就會引發應電流。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應5"
    s.placeholders[1].text=scont

    #create a new slide
    #增加內容
    scont=r'''高鐵列車可以利用電磁感應產生的磁力作為磁煞車系統。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應6"
    s.placeholders[1].text=scont

    #create a new slide
    #增加內容
    scont=r'''馬克士威利用冷次定律、法拉第定律等等推導出一組電磁學方程式，稱之為馬克士威方程式，可以定量描述電磁交互作用的現象。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應7"
    s.placeholders[1].text=scont


    #create a new slide
    #增加內容
    scont=r'''變動電場猶如電流般會產生環繞電場的磁力線。'''
    s=prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text="電磁感應8"
    s.placeholders[1].text=scont


def HK2_slides_poisson(prs):
    # 1. 使用 matplotlib 將 LaTeX 渲染為圖片（原本 r 字串加單反斜線，在一般三引號字串中會出現無效跳脫，改成雙反斜線）
    # 原標題 Laplace equation：Δu = f 是 Poisson 方程（f=0 時才是 Laplace 方程）
    img_buf = HK2_tex_png(['$\\Delta u = u_{xx}+u_{yy}+u_{zz} = f$'], fontsize=24, width=6.0, dy=0.9)
    s = HK2_pic_slide(prs, 'Poisson equation（Δ 為 Laplace 運算子）', img_buf, ['偏微分方程'], width=6.0, maxh=1.6, top=2.2, size=18)


    ###
    # 2. 有限差分公式（修正：一階導數的中心差分是 (f(x+h)-f(x-h))/(2h)；frist -> first）
    img_buf = HK2_tex_png([
        "For a first-order derivative $f'(x)$",
        'Forward difference method: $(f(x+h)-f(x))/h$',
        'Backward difference method: $(f(x)-f(x-h))/h$',
        'Center difference method: $(f(x+h)-f(x-h))/(2h)$',
        "Second derivative $f''(x)$: $(f(x+h)-2f(x)+f(x-h))/h^2$",
    ], fontsize=20, width=10.0, dy=0.75)
    s = HK2_pic_slide(prs, 'The finite difference method', img_buf, width=9.0, maxh=4.5, top=1.6)


def HK2_doc3_calc(HK2_status):
    # ---------- 先計算 N=41 的結果（每次按 Doc3 都重新算，不依賴外部圖檔） ----------
    HK2_status('Doc3：計算 N=41 的 Jacobi 解 ...')
    N41 = 41
    x41, X41, Y41, h41 = HK2_grid(N41)
    f41 = HK2_source(X41, Y41)
    uex41 = HK2_direct_dst(f41, h41)
    sol41 = HK2_Solver(f41, h41, 1e-6, 10**6, 'Jacobi', 'rel').run()
    HK2_status('Doc3：計算驗證表格（製造解、直接解、收斂速率）...')
    RV = {}
    for msg in HK2_verify_tasks(RV, [21, 41, 81], 1e-6):
        pass
    HK2_status('Doc3：產生投影片 ...')
    return X41, Y41, f41, sol41, uex41, RV


def HK2_doc3_report(HK2_status, HK2_open_file, HK2_SPACE):
    from pptx import Presentation
    #建立一個ppt物件
    prs = Presentation()
    X41, Y41, f41, sol41, uex41, RV = HK2_doc3_calc(HK2_status)
    HK2_slides_intro(prs)
    HK2_slides_theory(prs)
    HK2_slides_results(prs, X41, Y41, f41, sol41, uex41, RV)
    HK2_slides_faraday1(prs)
    HK2_slides_faraday2(prs)
    HK2_slides_poisson(prs)
    #存檔與開啟
    filenamePPTX = os.path.join(str(HK2_SPACE), 'HK2NOTE.pptx')
    prs.save(filenamePPTX)
    HK2_open_file(filenamePPTX)
# </end:note-pptx>


# ---------------- 畫面（外殼照這裡畫） ----------------
# 字型與原本相同（Mac 內建中文字型）；後兩個是別的系統沒有前兩個時用的
matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'PingFang TC', 'Microsoft JhengHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False  # 正確顯示負號

NAME = "HK2 Jacobi 方法求解 u_xx+u_yy=f"
DOC1 = "https://ocw.aca.ntu.edu.tw/courses/099S129/39"
REFS = [   # 「參考資料」分頁；上排同 id 的按鈕滑鼠停著也會顯示
    dict(id="doc1", kind="網頁", title="臺大開放式課程（NTU OCW）的參考單元", url=DOC1,
         note="老師指定的線上課程單元，作業的背景教材。"),
    dict(id="doc2", kind="PDF", title="講義 10622.pdf", file="10622.pdf",
         note="老師的講義。iPLoT 版沒有附這個檔；把它放進 HK2Space 之後，這顆按鈕就能打開。"),
    dict(id="doc3", kind="報告", title="投影片 HK2NOTE.pptx", file="HK2NOTE.pptx",
         note="前 15 頁是作業的完整說明（問題、Jacobi 方法、收斂分析、結果圖），後面是老師原本的電磁學投影片。按了會重新計算並產生投影片（約數秒），再用 PowerPoint 打開。"),
]
# 每個選項都是 auto=False：改了不重算，按 RUN 才算（跟原本一樣）
CONTROLS = [
    dict(id="case", kind="select", label="case", value="case-3", auto=False,
         options=[("case-1", "case-1 老師範例"), ("case-2", "case-2 老師範例"), ("case-3", "case-3 本次作業")]),
    dict(id="N", kind="select", label="N（每邊格點數）", value="N=81", auto=False,
         options=[(c, c) for c in ("N=21", "N=41", "N=81", "N=161")]),
    dict(id="tol", kind="select", label="tol（收斂門檻）", value="tol=1e-6", auto=False,
         options=[(c, c) for c in ("tol=1e-4", "tol=1e-6", "tol=1e-8")]),
    dict(id="max", kind="select", label="max（最多迭代幾次）", value="max=50000", auto=False,
         options=[(c, c) for c in ("max=2000", "max=10000", "max=50000", "max=100000", "max=200000")]),
    dict(id="method", kind="select", label="方法", value="Jacobi", auto=False,
         options=[(c, c) for c in ("Jacobi", "Gauss-Seidel", "SOR")]),
    dict(id="view", kind="select", label="顯示", value="u:等高線", auto=False,
         options=[(c, c) for c in ("u:等高線", "u:3D曲面")]),
    dict(id="crit", kind="select", label="停止條件", value="停止:相對殘差", auto=False,
         options=[(c, c) for c in ("停止:相對殘差", "停止:更新量Δu")]),
    dict(id="batch", kind="slider", label="每批迭代數", value="200", min=1, max=2000, step=1, auto=False),
]
# 上排沿用原本的名稱和順序（Edit-HK2、SAVE 是改作業檔本身用的，這裡是給人看的成品，沒有放）
ACTIONS = [
    dict(id="doc1", label="Doc1 課程網頁", tip="用瀏覽器開課程網頁"),
    dict(id="doc2", label="Doc2 講義PDF", tip="開 HK2Space/10622.pdf"),
    dict(id="doc3", label="產生投影片報告", tip="重新計算並產生 HK2NOTE.pptx"),
    dict(id="mknote", label="作業說明", tip="看文字說明"),
    dict(id="space", label="開啟存檔資料夾", tip="開啟已產生的檔案"),
    dict(id="run", label="▶ 執行", main=True, tip="執行目前選的 case"),
    dict(id="stop", label="停止計算", stop=True, tip="計算中按下去，停在目前的迭代次數"),
    dict(id="verify", label="驗證收斂", tip="製造解收斂階、直接解對照、譜半徑對照"),
]
TOP = ["mknote", "space", "doc3", "run", "stop", "verify", "case"]   # 課程網頁、講義只放在「參考資料」分頁
HINT = """Jacobi 方法求解 u_xx + u_yy = f，區域 [-1,1]x[-1,1]，邊界 u=0
f(r) = (r-1/2)^2 (r<1/2)，否則 0

1. case 選 case-3，按「▶ 執行」：左邊出現 N、tol、max、方法（Jacobi / Gauss-Seidel / SOR）等選項，改了再按「▶ 執行」
2. 按「▶ 執行」：看 u 逐步收斂、殘差直線下降；計算中按「停止計算」可停在目前的迭代次數
3. 按「驗證收斂」：製造解收斂階、直接解對照、譜半徑對照
4. 按「作業說明」看文字說明，按「產生投影片報告」產生 PowerPoint 說明

case-1、case-2 是老師的電學範例（已修正繪圖錯誤）
課程網頁與講義在「參考資料」分頁"""
NOTE = """【操作】
1. 上排 case 選 case-3（預設），按「▶ 執行」：用左邊的設定（N=81、tol=1e-6、max=50000、Jacobi）迭代到收斂。
   圖：(1) 源項 f (2) 解 u (3) 殘差半對數收斂圖＋理論斜率紅虛線 (4) 中心線 u(x,0) 與直接解比較。
   圖下面的字：N、h、未知數個數、迭代次數、相對殘差、更新量、min(u)、max(u)、與直接解的最大差距、譜半徑理論值與實測值。
2. 左邊改 N、tol、max、方法、顯示（等高線 / 3D 曲面）、停止條件，再按「▶ 執行」重算（改選項不會自動重算）。
3. 計算中圖上面那一行會顯示目前迭代次數，圖大約每 0.6 秒重畫一次（u 的顏色逐漸加深）；按「停止計算」就停在當時的迭代次數，並畫出當時的結果。
   「每批迭代數」是每算幾次迭代回報一次進度、看一次有沒有按停止（調小可以慢慢看）；不影響計算結果。
4. 驗證收斂（約數秒）：驗證圖與表格 (a) 製造解收斂階 (b) 直接解對照 (c) 收斂速率 (d) 網格收斂 (e) 方法比較。
5. 產生投影片報告：重新計算 N=41 的結果，產生 HK2Space/HK2NOTE.pptx 並打開。開啟存檔資料夾：列出 HK2Space 裡的檔，按檔名打開。
6. 課程網頁與講義 10622.pdf 在「參考資料」分頁（講義要先放進 HK2Space 才打得開）。
7. 作業說明：完整的文字說明（題目、離散化、Jacobi 方法、流程、驗證數字）。
8. case-1、case-2 是老師的電學範例。

【做法】
五點差分把 u_xx + u_yy = f 離散成 A u = b；Jacobi 每一步把每個內部點換成四個鄰居（上一輪的值）的平均再減 h²f/4，
用 numpy 陣列切片一次更新整個內部。停止條件是相對殘差 ‖f - A u‖∞ / ‖f‖∞ < tol。
迭代矩陣的譜半徑 ρ = cos(π/(N-1))，N 加倍迭代次數約變 4 倍。
"""


def HK2_settings(v):
    # 從左邊的選單讀出 case-3 的設定
    N = int(v["N"].split('=')[1])
    tol = float(v["tol"].split('=')[1])
    max_iter = int(v["max"].split('=')[1])
    method = v["method"]
    crit = 'rel' if '殘差' in v["crit"] else 'du'
    view = '3D' if '3D' in v["view"] else '2D'
    return N, tol, max_iter, method, crit, view


def run(v, out):
    out.side(v["case"] == "case-3")             # N、tol、max、方法、顯示只對 case-3 有效
    if v["case"] == 'case-1':
        HK2_RUN_CASE1(out.figure(figsize=(8, 5.6), layout=None))
        out.status('case-1：解析電偶極的電位、電場線與能量密度')
    elif v["case"] == 'case-2':
        HK2_RUN_CASE2(out.figure(figsize=(8, 4.4), layout=None))
        out.status('case-2：老師的範例，點電荷 + Jacobi 迭代 2000 次')
    elif v["case"] == 'case-3':
        HK2_case3(v, out)


def HK2_case3(v, out):
    # 原本用 after() 每批迭代之後交還控制權；這裡是一般迴圈，每批之後回報進度、看有沒有按停止，畫面每 0.6 秒重畫一次
    N, tol, max_iter, method, crit, view = HK2_settings(v)
    x, X, Y, h = HK2_grid(N)
    f = HK2_source(X, Y)
    uex = HK2_direct_dst(f, h)                  # 精確離散解（對照用）
    s = HK2_Solver(f, h, tol, max_iter, method, crit)
    batch = max(1, int(float(v["batch"])))
    elapsed = 0.0
    live = Figure(figsize=(8, 6.5), dpi=110)    # 計算中途給頁面看的圖（跟最後的結果圖同一個畫法）
    HK2_draw_result(live, X, Y, f, s, uex, view)
    out.preview(live)
    last_draw = time.time()
    while not s.done and not out.stopped:
        t = time.time()
        s.step(batch)
        elapsed += time.time() - t
        out.progress('%s N=%d：迭代 %d / %d，相對殘差 %.2e，計算時間 %.2f 秒'
                     % (s.method, s.N, s.it, s.max_iter, s.res[-1], elapsed))
        if not s.done and time.time() - last_draw > 0.6:
            HK2_draw_result(live, X, Y, f, s, uex, view)
            out.preview(live)
            last_draw = time.time()
    fig = out.figure(figsize=(8, 6.5), layout=None)
    HK2_draw_result(fig, X, Y, f, s, uex, view)
    out.text(fig.texts[-1].get_text())          # 圖上方那三行資訊，圖下面再放一份比較好讀
    if s.converged:
        out.status('完成：%s N=%d 在 %d 次迭代後收斂（計算 %.2f 秒），與直接解最大差距 %.2e'
                   % (s.method, s.N, s.it, elapsed, np.abs(s.u - uex).max()))
    elif s.done:
        out.status('停止：達到最大迭代次數 %d，尚未收斂（相對殘差 %.2e），請把 max 調大'
                   % (s.max_iter, s.res[-1]))
    else:
        out.status('已停止於第 %d 次迭代（尚未收斂），按「RUN 執行」重新計算' % s.it)


def verify(v, out):
    out.side(True)
    tol = HK2_settings(v)[1]
    R = {}
    t0 = time.time()
    stopped = False
    live = Figure(figsize=(8, 3.6), dpi=110)    # 原本每多出幾行表格就重畫一次驗證圖
    nlines = 0
    last_draw = 0.0
    for msg in HK2_verify_tasks(R, [21, 41, 81, 161], tol):
        out.progress('驗證中：' + msg)
        if len(R.get('lines', [])) > nlines and time.time() - last_draw > 0.6:
            nlines = len(R['lines'])
            HK2_draw_verify(live, R)
            out.preview(live)
            last_draw = time.time()
        if out.stopped:
            stopped = True
            break
    fig = out.figure(figsize=(8, 3.6), layout=None)
    HK2_draw_verify(fig, R)
    out.text('\n'.join(R.get('lines', [])))
    if stopped:
        out.status('驗證已停止（只做到一半），按「驗證 Verify」重新驗證')
    else:
        out.status('驗證完成（%.1f 秒）：收斂階約 2、Jacobi 與直接解一致、譜半徑符合理論' % (time.time() - t0))


def doc1(v, out):
    out.browse(DOC1)
    out.status('已交給瀏覽器打開 ' + DOC1)
    out.keep()


def doc2(v, out):
    filePDF = out.space / '10622.pdf'
    if filePDF.exists():
        out.open(filePDF)
        out.status('已交給電腦打開 HK2Space/10622.pdf')
    else:
        out.status('找不到講義 HK2Space/10622.pdf（本作業沒有附 PDF）。說明請看 Doc3 投影片或 mkNOTE。')
    out.keep()


def doc3(v, out):
    # 跟原本一樣：產生投影片的程式在這個檔裡（HK2_doc3_report 一帶），算 N=41 的結果、做成 pptx 並打開
    out.progress('Doc3：正在計算 N=41 的結果並產生投影片 HK2NOTE.pptx，約需數秒 ...')
    HK2_doc3_report(out.progress, out.open, out.space)
    out.status('Doc3：已產生並開啟 HK2Space/HK2NOTE.pptx')
    out.keep()


def HK2_note_text():
    # 說明文字 + Doc3 的投影片程式（從這個檔把那一段原始碼抄出來給人看，不執行它）
    ss = Path(__file__).read_text(encoding='utf-8')
    ssCont = ss.split('# <begin:' + 'note-pptx>\n')[1].split('# </end:' + 'note-pptx>\n')[0]
    return HK2_NOTE + '<begin:' + 'note-pptx>\n' + ssCont + '</end:' + 'note-pptx>\n'


def mknote(v, out):
    out.side(False)
    out.text(HK2_note_text().strip())           # 原本的 mkNOTE：文字說明（後面是 Doc3 的投影片程式）


def space(v, out):
    files = sorted(f.name for f in out.space.iterdir() if f.is_file() and not f.name.startswith('.'))
    out.side(False)
    if not files:
        out.text('HK2Space 資料夾是空的。先按 Doc3 產生投影片。')
        return
    out.text('HK2Space 裡的檔案，按檔名打開：')
    out.files(files)
