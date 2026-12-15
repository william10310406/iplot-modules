"""科學計算 作業 1：三體／二體重力模擬（Euler 與 RK4）。

「互動頁面」類型的作業檔：只寫 Python，畫面由外殼（作業類型/互動頁面/shell.py）負責。
第 1 段（計算）、第 2 段（畫圖）和 mkNOTE 的說明文字照原本交出去的 HK1.txt；
原本 tkinter 的畫面換成第 3 段的 CONTROLS、ACTIONS，FuncAnimation 換成「先把每一格畫好再播」。"""
import numpy as np
from matplotlib.figure import Figure
from matplotlib.lines import Line2D


class HK1_Var:
    """代替原本 tkinter 的 StringVar／IntVar：只留 get、set。計算與畫圖的程式照原本的寫法讀它。"""

    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


optionValue = HK1_Var('case-1')          # 原本上排的 case 選單
HK1_viewValue = HK1_Var('視野 Auto')     # 原本的視野選單


# ---------------- 1. 計算（照原檔） ----------------
HK1_SOFTENING = 0.05   # 軟化長度 eps：距離用 |r|+eps，避免太近時加速度爆掉

def HK1_acceleration(pos, mass, G, eps=HK1_SOFTENING):
    # N 體重力加速度（向量化）：a_i = sum_j G*m_j*(x_j-x_i)/(|x_j-x_i|+eps)^3
    r = pos[None, :, :] - pos[:, None, :]          # r[i,j] = pos[j]-pos[i]
    dist = np.linalg.norm(r, axis=2) + eps
    w = G * mass[None, :] / dist**3
    np.fill_diagonal(w, 0.0)                        # 自己不吸自己
    return (w[:, :, None] * r).sum(axis=1)

def HK1_total_energy(pos, vel, mass, G, eps=HK1_SOFTENING):
    # 動能 + 位能。位能用「軟化力」積分出來的精確位能
    #   U(r) = -G*mi*mj*(2r+eps)/(2*(r+eps)^2)，dU/dr = G*mi*mj*r/(r+eps)^3 正好等於程式用的力
    # 所以真正的解應該讓這個總能量守恆，可用來檢查數值方法的誤差
    ke = 0.5 * np.sum(mass * np.sum(vel**2, axis=1))
    pe = 0.0
    N = len(mass)
    for i in range(N):
        for j in range(i+1, N):
            r = np.linalg.norm(pos[j] - pos[i])
            pe -= G * mass[i] * mass[j] * (2*r + eps) / (2*(r + eps)**2)
    return ke + pe

def HK1_case4_state():
    print('optionValue=',optionValue.get())
    # 二體運行：恆星 M=1.0 與行星 m=0.05（類似太陽-行星），相距 r=1.0，繞共同質心做圓周運動
    M = 1.0
    m = 0.05
    r = 1.0
    G = 1.0
    eps = HK1_SOFTENING
    # 相對運動可化成約化質量 mu=M*m/(M+m) 的單體問題：mu*v_rel^2/r = 兩體間吸引力
    # 本程式的力有軟化：F = G*M*m*r/(r+eps)^3（不是 G*M*m/r^2），代入得
    #   v_rel = sqrt(G*(M+m)*r^2/(r+eps)^3)     （eps=0 時就是課本的 sqrt(G*(M+m)/r)）
    # 若直接用 sqrt(G*M/r)，因為軟化讓引力變弱，軌道會變成橢圓（實測距離在 1.00~1.32 間擺動）
    v_rel = np.sqrt(G*(M+m)*r**2/(r+eps)**3)
    # 質心放在原點：x_M = -m/(M+m)*r，x_m = +M/(M+m)*r
    # 速度依質量反比分配：M*v_M + m*v_m = 0，總動量為零 -> 質心不動，軌道不會整個飄走
    pos = np.array([
        [-m/(M+m)*r, 0.0, 0.0],
        [ M/(M+m)*r, 0.0, 0.0]
    ], dtype=float)
    vel = np.array([
        [ 0.0, -m/(M+m)*v_rel, 0.0],
        [ 0.0,  M/(M+m)*v_rel, 0.0]
    ], dtype=float)
    mass = [M, m]
    names = ['Star M=%g' % M, 'Planet m=%g' % m]
    return pos, vel, mass, G, names


def HK1_initial_state():
    # Initial positions and velocities for 3 bodies
    pos = np.array([
        [-1.0, -1.0, 0.0],
        [ 1.0, -1.0, 0.0],
        [ 0.0,  1.0, 0.0]
    ], dtype=float)
    vel = np.array([
        [ 0.3,  0.3, -0.1],
        [-0.3,  0.3,  0.1],
        [ 0.0, -0.4,  0.0]
    ], dtype=float)
    mass = [1.0, 1.0, 1.0]
    G = 1.0
    names = None
    ###
    if optionValue.get()=='case-1':
       print('optionValue=',optionValue.get())
       # Initial positions and velocities for 3 bodies
       pos = np.array([
           [-1.0, -1.0, 0.0],
           [ 1.0, -1.0, 0.0],
           [ 0.0,  1.0, 0.0]
       ], dtype=float)
       vel = np.array([
           [ 0.3,  0.3, -0.1],
           [-0.3,  0.3,  0.1],
           [ 0.0, -0.4,  0.0]
       ], dtype=float)
       mass = [1.0, 1.0, 1.0]
       G = 1.0
    ###
    if optionValue.get()=='case-2':
       print('optionValue=',optionValue.get())
       # Initial positions and velocities for 3 bodies
       pos = np.array([
           [-1.0, -1.0, 0.0],
           [ 1.0, -1.0, 0.0],
           [ 0.0,  1.0, 0.0]
       ], dtype=float)
       vel = np.array([
           [ 0.3,  0.3, -0.1],
           [-0.3,  0.3,  0.1],
           [ 0.0, -0.4,  0.0]
       ], dtype=float)
       mass = [1.0, 5.0, 3.0]
       G = 1.0
    ###
    if optionValue.get()=='case-3':
       print('optionValue=',optionValue.get())
       # Initial positions and velocities for 3 bodies
       pos = np.array([
           [-1.325626981682458, 0.0, 0.0],
           [ 1.0,  0.0, 0.0],
           [ 0.0,  0.0, 0.0]
       ], dtype=float)
       vel = np.array([
           [ 0.0,  -0.8933877752879044, 0.0],
           [ 0.0,  -0.2885702941263346, 0.0],
           [ 0.0,   1.181958069414239,  0.0]
       ], dtype=float)
       mass = [1.0, 1.0, 1.0]
       G = 1.0
    ###
    if optionValue.get()=='case-4':
        pos, vel, mass, G, names = HK1_case4_state()
    return pos, vel, mass, G, names


def HK1_integrate(trajectory, energy, pos, vel, mass, G, method, dt):
    for s in range(len(energy)):
        trajectory[s] = pos
        energy[s] = HK1_total_energy(pos, vel, mass, G)
        if method == 'RK4':
            # 4 階 Runge-Kutta：狀態 y=(x,v)，dy/dt=(v, a(x))
            k1x = vel
            k1v = HK1_acceleration(pos, mass, G)
            k2x = vel + 0.5*dt*k1v
            k2v = HK1_acceleration(pos + 0.5*dt*k1x, mass, G)
            k3x = vel + 0.5*dt*k2v
            k3v = HK1_acceleration(pos + 0.5*dt*k2x, mass, G)
            k4x = vel + dt*k3v
            k4v = HK1_acceleration(pos + dt*k3x, mass, G)
            pos = pos + dt/6.0*(k1x + 2*k2x + 2*k3x + k4x)
            vel = vel + dt/6.0*(k1v + 2*k2v + 2*k3v + k4v)
        else:
            # 原本的 (前向) Euler：用舊的 x、v 往前走一步
            acc = HK1_acceleration(pos, mass, G)
            pos = pos + vel * dt
            vel = vel + acc * dt


# 3-body / 2-body gravitational simulation generator (Euler or RK4)
def compute_orbit(steps=600, method='Euler', dt=0.02):
    pos, vel, mass, G, names = HK1_initial_state()

    # 以下對任意 N 個天體通用（N=2 二體、N=3 三體）
    mass = np.array(mass, dtype=float)
    N = len(mass)
    if names is None:
        names = ['Body%d m=%g' % (i+1, mass[i]) for i in range(N)]
    pos = pos.copy()
    vel = vel.copy()
    trajectory = np.zeros((steps, N, 3))
    energy = np.zeros(steps)

    HK1_integrate(trajectory, energy, pos, vel, mass, G, method, dt)

    return trajectory, energy, mass, names

# ---------------- 2. 畫圖（照原檔的 ThreeBodyApp） ----------------
class ThreeBodyApp:
    def __init__(self, case, method, dt, steps):
        # 原本從 tkinter 的選單、滑桿讀；現在由 run 傳進來
        self.case = case
        self.method = method
        self.dt = dt
        self.steps = steps
        # 'Euler+RK4' 模式兩種方法都算，RK4 畫實線、Euler 畫虛線
        methods = ['RK4', 'Euler'] if self.method == 'Euler+RK4' else [self.method]
        self.runs = []
        for m in methods:
            traj, energy, mass, names = compute_orbit(self.steps, m, self.dt)
            E0 = energy[0]
            if abs(E0) > 1e-12:
                rel = (energy - E0) / abs(E0) * 100.0
            else:
                rel = energy - E0
            self.runs.append({'method': m, 'traj': traj, 'energy': energy, 'rel': rel})
        self.mass = mass
        self.names = names
        self.N = len(mass)
        self.time = np.arange(self.steps) * self.dt
        # 自動視野：到目前為止天體離原點最遠距離（累積最大值）
        reach = np.max([np.abs(r['traj']).max(axis=(1, 2)) for r in self.runs], axis=0)
        self.reach = np.maximum.accumulate(reach)

    def view_limit(self, k):
        choice = HK1_viewValue.get()
        if 'Auto' in choice:
            return max(1.2, 1.15 * self.reach[k])
        return float(choice.split('±')[1])

    def view_limits(self, ks):
        # 原本每一幀呼叫 set_view(view_limit(k))：跟目前的視野差不到 1% 就不動。照原本播放經過的步數走一遍，回每一幀的視野
        lims = []
        lim = None
        for k in ks:
            new = self.view_limit(k)
            if not (lim is not None and abs(new - lim) < 0.01 * lim):
                lim = new
            lims.append(lim)
        return lims

    def setup(self):
        # 圖只建一次（原本 __init__ 的後半）：上面 3D 軌道、下面能量誤差
        self.fig = Figure(figsize=HK1_FIGSIZE, dpi=HK1_DPI)
        gs = self.fig.add_gridspec(2, 1, height_ratios=[3.2, 1.0], hspace=0.28,
                                   left=0.10, right=0.97, top=0.97, bottom=0.08)
        self.ax = self.fig.add_subplot(gs[0], projection='3d')
        self.axE = self.fig.add_subplot(gs[1])
        self.ax.set_xlabel('x')
        self.ax.set_ylabel('y')
        self.ax.set_zlabel('z')
        if self.case == 'case-4':
            colors = ['#ff9f1c', '#1f77b4']
        else:
            colors = ['#d62728', '#1f77b4', '#2ca02c', '#9467bd', '#8c564b']
        msize = [5 + 6*(mi/self.mass.max())**(1/3.) for mi in self.mass]

        # Initialize plot lines：每個天體一條軌跡尾巴 + 一個目前位置的圓點
        for k, run in enumerate(self.runs):
            dashed = (k > 0)
            run['lines'] = []
            run['heads'] = []
            for i in range(self.N):
                ln = self.ax.plot([], [], [], '--' if dashed else '-', color=colors[i % len(colors)],
                                  lw=1.0 if dashed else 1.3, alpha=0.6 if dashed else 0.9)[0]
                hd = self.ax.plot([], [], [], 'o', color=colors[i % len(colors)], ms=msize[i],
                                  mfc='none' if dashed else colors[i % len(colors)], label=self.names[i])[0]
                run['lines'].append(ln)
                run['heads'].append(hd)
        handles = list(self.runs[0]['heads'])
        if len(self.runs) > 1:
            handles += [Line2D([], [], color='k', ls='-', label='RK4 (solid)'),
                        Line2D([], [], color='k', ls='--', label='Euler (dashed)')]
        self.ax.legend(handles=handles, loc='upper right', fontsize=7)

        # 能量誤差圖：ΔE/|E0| (%)
        ecolor = {'Euler': '#d62728', 'RK4': '#1f77b4'}
        self.axE.axhline(0.0, color='gray', lw=0.8)
        for run in self.runs:
            run['eline'] = self.axE.plot([], [], color=ecolor[run['method']], lw=1.4, label=run['method'])[0]
        allrel = np.concatenate([r['rel'] for r in self.runs])
        lo = min(allrel.min(), -0.01)
        hi = max(allrel.max(), 0.01)
        pad = 0.08 * (hi - lo)
        self.axE.set_xlim(0, self.time[-1] if self.steps > 1 else 1)
        self.axE.set_ylim(lo - pad, hi + pad)
        self.axE.set_xlabel('time t', fontsize=8)
        self.axE.set_ylabel('dE/|E0| (%)', fontsize=8)
        self.axE.set_title('Total energy error (KE+PE): Euler drifts, RK4 conserves', fontsize=8)
        self.axE.tick_params(labelsize=7)
        self.axE.legend(loc='upper left', fontsize=7)

        # 即時資訊：時間步、時間、總能量
        self.info = self.fig.text(0.01, 0.985, '', ha='left', va='top', fontsize=8, family='monospace')

    def update(self, k, trail, lim):
        # 原本 update() 在第 k 步做的事：只改線條的資料、視野和文字
        self.ax.set_xlim(-lim, lim)
        self.ax.set_ylim(-lim, lim)
        self.ax.set_zlim(-lim, lim)
        start_idx = max(0, k - trail)
        # Show trailing path up to current frame
        for run in self.runs:
            for i in range(self.N):
                seg = run['traj'][start_idx:k+1, i]
                run['lines'][i].set_data(seg[:, 0], seg[:, 1])
                run['lines'][i].set_3d_properties(seg[:, 2])
                p = run['traj'][k, i]
                run['heads'][i].set_data([p[0]], [p[1]])
                run['heads'][i].set_3d_properties([p[2]])
            run['eline'].set_data(self.time[:k+1], run['rel'][:k+1])
        txt = '%s  N=%d bodies  %s  dt=%g\n' % (self.case, self.N, self.method, self.dt)
        txt += 'step %4d/%d   t=%7.3f' % (k+1, self.steps, self.time[k])
        for run in self.runs:
            E = run['energy']
            txt += '\n%-5s E(t)=%+.6f  E(0)=%+.6f  dE/|E0|=%+.4f%%' % (run['method'], E[k], E[0], run['rel'][k])
        if k >= self.steps - 1:
            txt += '\n[Done] press Replay to watch again'
        self.info.set_text(txt)


# ---------------- 3. 畫面（外殼照這裡畫） ----------------
NAME = "HK1 三體 / 二體模擬 (Euler vs RK4)"
DOC = {"doc1": "https://en.wikipedia.org/wiki/Three-body_problem",
       "doc2": "https://towardsdatascience.com/use-python-to-create-three-body-orbits-329ffb5b2627/"}
REFS = [   # 「參考資料」分頁；上排同 id 的按鈕滑鼠停著也會顯示
    dict(id="doc1", kind="網頁", title="維基百科：三體問題（Three-body problem）", url=DOC["doc1"],
         note="三體問題的定義、為什麼一般沒有公式解，以及幾種已知的特殊週期解。看完再按 RUN，比較 case-1～3 的軌道。"),
    dict(id="doc2", kind="網頁", title="Use Python to Create Three-Body Orbits（Towards Data Science）", url=DOC["doc2"],
         note="用 Python 一步一步寫三體軌道模擬的教學文章；模板 compute_orbit 的寫法與它相近。"),
]
HK1_MAX_FRAMES = 120     # 動畫最多畫幾格（每一格是一張 PNG）；原本的幀數比這多就等間隔取樣
HK1_FIGSIZE, HK1_DPI = (6.4, 5.6), 80   # 原本 figsize=(8, 7)，同樣的長寬比
HK1_INTERVAL = 15        # 原本 FuncAnimation 的 interval（毫秒／幀）
HK1_state = {'last': None}          # 上一次 RUN 算好的 ThreeBodyApp；改速度、尾巴、視野時重用，不重算
CONTROLS = [
    dict(id="case", kind="select", label="Case", value="case-1", auto=False,
         options=[('case-1', 'case-1 三體'), ('case-2', 'case-2 三體'), ('case-3', 'case-3 三體'), ('case-4', 'case-4 二體（新增）')]),
    dict(id="method", kind="select", label="方法", value="Euler", auto=False,
         options=[('Euler', '方法：Euler'), ('RK4', '方法：RK4'), ('Euler+RK4', '方法：兩者比較')]),
    dict(id="dt", kind="select", label="dt", value="dt=0.02", auto=False,
         options=[(c, '時間步長 ' + c[3:]) for c in ('dt=0.02', 'dt=0.01', 'dt=0.005', 'dt=0.002')]),
    dict(id="view", kind="select", label="視野", value="視野 Auto",
         options=[(c, c.replace(' Auto', '：自動').replace(' ±', '：±')) for c in ('視野 Auto', '視野 ±2', '視野 ±5', '視野 ±20')]),
    dict(id="speed", kind="slider", label="速度 Speed（步/幀）", value=2, min=1, max=50, step=1),
    dict(id="trail", kind="slider", label="尾巴 Trail（步）", value=50, min=5, max=2000, step=5),
    dict(id="steps", kind="slider", label="總步數 Steps（按 RUN 生效）", value=600, min=100, max=6000, step=100, auto=False),
]
# 上排沿用原本兩排按鈕、選單的名稱和順序（Edit-HK1、SAVE 是改作業檔本身用的，這裡是給人看的成品，沒有放）
ACTIONS = [
    dict(id="doc1", label="Doc1 Wiki", tip="維基百科 三體問題"),
    dict(id="doc2", label="Doc2 文章", tip="用 Python 畫三體軌道的文章"),
    dict(id="mknote", label="作業說明", tip="看作業說明"),
    dict(id="space", label="開啟存檔資料夾", tip="列出 HK1Space 裡的檔案"),
    dict(id="run", label="▶ 開始模擬", main=True, tip="依目前的 case、方法、dt、總步數計算並播放動畫"),
    dict(id="pause", label="暫停動畫", alt="繼續動畫", player="pause"),
    dict(id="replay", label="從頭重播", player="replay", tip="不重算，從第 0 步重新播放"),
]
TOP = ["mknote", "space", "run", "pause", "replay", "case", "method", "dt", "view"]   # 參考網頁只放在「參考資料」分頁
ON_CHANGE = "view"   # 速度、尾巴、視野一改就用上一次 RUN 的結果重畫（原本是播放中即時生效）
HINT = '三體 / 二體重力模擬\n\n1. 選 Case（case-4 為新增的二體運行）\n2. 選數值方法 Euler / RK4 / 兩者比較，與時間步長\n3. 按「▶ 開始模擬」\n\n按「作業說明」看完整作業說明；參考網頁在「參考資料」分頁'
NOTE = """【操作】
1. 上排選 case（case-4 是新增的二體運行）、方法 Euler / RK4 / 兩者比較、時間步長，按「▶ 開始模擬」。左邊會出現三條滑桿。
2. case、方法、時間步長、總步數：改完按「▶ 開始模擬」重新計算。
3. 速度、尾巴、視野：一改就用同一次計算的結果重畫動畫（不重算軌道）。
4. 「暫停動畫／繼續動畫」同一顆按鈕切換；「從頭重播」不重算，從第 0 步重新播放。圖下面也有「暫停／重播」。
5. 作業說明：看完整的作業說明。開啟存檔資料夾：列出 HK1Space 裡的檔案。參考網頁在「參考資料」分頁。

【動畫】
先把整條軌道算完，再把原本動畫會經過的畫面畫成最多 120 格來播；原本的幀數超過 120 就等間隔取樣，
每一格的軌跡、目前位置、能量文字與能量誤差曲線都是那一個時間步的內容。物理的步數與步長不變。

【做法】
運動方程 dx/dt = v，dv/dt = a(x)；Euler 每步算一次加速度，RK4 每步算四次斜率再加權平均。
總能量 = 動能 + 軟化位能，畫 dE/|E0| 看數值方法的誤差：Euler 會一直飄，RK4 幾乎守恆。
"""

HK1_NOTE_TEXT = """<title>
作業一：三體問題模擬 —— GUI 改進、Case 4 二體運行、Euler 與 RK4 比較
</title>

<content>
【零、助教快速操作（全部用滑鼠）】
1. 第二排下拉選單選 case-4，方法選 Euler+RK4，按「RUN 執行」。
   上圖：實線是 RK4、虛線是 Euler；RK4 的行星維持正圓，Euler 的行星一圈一圈往外螺旋。
   下圖：能量誤差，紅線 (Euler) 一直往上飄，藍線 (RK4) 貼在 0。
2. 拖「速度 Speed」滑桿可即時加快或放慢；按「暫停 Pause / 繼續 Resume」、「重跑 Replay」。
3. 換 case-1 ~ case-3、換 dt（例如 dt=0.005）再按 RUN，比較能量誤差的變化。
4. 按 mkNOTE 回到本說明。

【一、GUI 改進】
介面分成上方「控制區」與下方「繪圖區」兩個 Frame，RUN 與 mkNOTE 只清除繪圖區，按鈕與滑桿不會被刪掉。
第一排（文件與檔案）
- Doc1 Wiki：開啟維基百科三體問題頁面（改用 webbrowser，不需要安裝 Chrome）。
- Doc2 文章：開啟 Python 三體軌道參考文章。
- Edit-HK1 編輯：開啟 t2026fscEdit 編輯器並載入 HK1.txt。
- mkNOTE 說明：顯示本說明（右側有可用的捲軸）。
- SAVE 存說明：把說明框裡的文字存回 HK1.txt 並重新載入。
- Space 資料夾：列出 HK1Space 內的檔案；資料夾不存在時跳出提示（原本會直接出錯）。
第二排（模擬控制）
- RUN 執行：依目前的 case、方法、dt、總步數重新計算並播放動畫。
- 暫停 Pause / 繼續 Resume：同一顆按鈕切換，按鈕文字會跟著變。
- 重跑 Replay：不重算，把目前這次的結果從第 0 步重新播放（播完後也可以按）。
- Case 下拉：case-1、case-2、case-3（原本的三體）、case-4（新增的二體）。
- 方法下拉：Euler、RK4、Euler+RK4（兩種同時算，疊在同一張圖比較）。
- dt 下拉：dt=0.02（原始值）、0.01、0.005、0.002。
- 視野下拉：視野 Auto（依天體跑多遠自動放大，只放大不縮小）、視野 ±2（原本的固定範圍）、±5、±20。
第三排（滑桿）
- 速度 Speed：每一幀前進幾個時間步（1~50），播放中拖動立即生效。
- 尾巴 Trail：軌跡尾巴保留幾步（5~2000），播放中拖動立即生效（原本固定 50）。
- 總步數 Steps：要模擬幾步（100~6000，預設 600），改完按 RUN 生效。
繪圖區
- 上圖 3D 軌道：每個天體不同顏色，加上 x/y/z 軸標籤與 legend（含質量）；軌跡尾巴加上代表目前位置的圓點，圓點大小依質量。
- 左上角即時文字：目前時間步 step、時間 t、總能量 E(t)、初始能量 E(0)、相對能量誤差 dE/|E0|。
- 下圖：相對能量誤差隨時間的曲線，Euler 紅色、RK4 藍色。
- 連按 RUN 不會疊兩個動畫：每次 RUN 前先 event_source.stop() 停掉舊的 FuncAnimation，再 destroy 舊的 canvas；
  畫布被刪除（按 mkNOTE、切到別的 HK）時也會自動停掉計時器。

【二、Case 4：二體運行】
物理設定：恆星 M=1.0、行星 m=0.05（類似太陽與行星），相距 r=1.0，G=1，軌道在 xy 平面。
初始條件的推導：
1. 兩體問題可以化成「約化質量 mu=M*m/(M+m)」繞固定中心的單體問題，圓周運動需要 mu*v^2/r = 兩體間引力。
2. 本程式為了避免距離太近時加速度發散，用了軟化長度 eps=0.05：距離改成 |r|+eps，
   所以兩體間的引力是 F = G*M*m*r/(r+eps)^3，而不是課本的 G*M*m/r^2。
3. 代入得相對速度 v_rel = sqrt( G*(M+m)*r^2/(r+eps)^3 ) = 1/1.05 約 0.9524。
   （eps=0 時就回到課本的 sqrt(G*(M+m)/r)。）
4. 質心放在原點：恆星 x=-m/(M+m)*r 約 -0.0476，行星 x=+M/(M+m)*r 約 +0.9524。
5. 速度依質量反比分配：恆星 vy=-m/(M+m)*v_rel，行星 vy=+M/(M+m)*v_rel，所以總動量 M*vM+m*vm=0。
為什麼穩定、不會飄走：
- 總動量為零，質心固定在原點，整個系統不會往某個方向漂移。
- 速度剛好等於「軟化後」的圓軌道速度，向心力與引力平衡，所以是正圓。
  我實際測過：用 RK4、dt=0.02 跑 600 步，兩體距離一直是 1.000，能量誤差小於 0.001%。
  若直接用課本的 sqrt(G*(M+m)/r)=1.0247，因為軟化讓引力變弱，距離會在 1.00 到 1.32 之間擺動，變成橢圓。
- 週期 T = 2*pi*r/v_rel 約 6.60，dt=0.02 時一圈約 330 步，預設 600 步約繞 1.8 圈；拉高總步數可看更多圈。
- 用 Euler 時軌道會一圈一圈往外螺旋、能量一直增加，正好示範 Euler 的缺點。

【三、數值方法（Euler 與 RK4）】
運動方程：dx/dt = v，dv/dt = a(x)，a_i = sum_j G*m_j*(x_j-x_i)/(|x_j-x_i|+eps)^3。
- Euler（原本的方法）：x(n+1)=x(n)+v(n)*dt，v(n+1)=v(n)+a(x(n))*dt。
  每步只算一次加速度，速度快但是一階方法，整體誤差與 dt 成正比；對軌道問題能量會系統性地增加，軌道往外飄。
- RK4（新增）：每步算四次斜率 k1~k4（起點、兩次中點、終點），再以 (k1+2k2+2k3+k4)/6 加權平均。
  四階方法，整體誤差與 dt^4 成正比，dt 減半誤差約變成 1/16，能量幾乎守恆。代價是每步要算 4 次加速度。
- 能量怎麼算：總能量 = 動能 0.5*sum m*v^2 + 位能。位能用軟化力精確積分得到
  U(r) = -G*mi*mj*(2r+eps)/(2*(r+eps)^2)，它的微分剛好等於程式用的力，所以真正的解這個能量要守恆，
  畫出 dE/|E0| 就能看出數值方法的誤差。
- dt 與步數：原始 dt=0.02、600 步（模擬到 t=12）。實測 600 步後的能量誤差：
  case-4：Euler 約 +23%，RK4 約 0.000%。
  case-3：Euler 約 +19%，RK4 約 0.000%。
  case-1：dt=0.02 時 Euler +906%、RK4 +179%；dt=0.005 時 Euler +288%、RK4 只剩 +0.02%。
  case-1、case-2 有非常近的近距離交會，dt=0.02 時連 RK4 也會失準；把 dt 改小（並把總步數拉大）RK4 很快收斂，
  Euler 卻只會慢慢改善，這就是一階與四階方法的差別。

【四、程式架構改了哪些函數】
- 新增 HK1_acceleration：向量化計算 N 個天體的重力加速度。
- 新增 HK1_total_energy：計算總能量（動能＋軟化位能）。
- compute_orbit(steps, method, dt)：新增 case-4 分支；改成依 mass 長度 N 通用（陣列大小 (steps,N,3)），
  加入 RK4；同時回傳軌跡、每一步的總能量、質量、天體名稱。case-1~3 的初始條件完全沒改。
- ThreeBodyApp：改成 N 體通用（線條數依 N），加入能量誤差子圖、即時資訊文字、legend、軸標籤、
  自動視野、可調尾巴長度與速度、暫停/繼續/重跑；畫布刪除時自動停止動畫。
- 新增 HK1_stop_animation、HK1_clear、cmdHK1_PAUSE、cmdHK1_REPLAY；cmdRUN 先停舊動畫再建立新的。
- HK1()：重新排版成三排控制區＋繪圖區，按鈕改成中英對照，新增方法、dt、視野下拉選單與三條滑桿。
- cmdHK1_NOTE：只清繪圖區，捲軸接上 Text，可以捲動。
- cmdHK1_SAVEB：檔案存檔格式不變；另外修正每存一次就多出空白行的問題，
  並自動跳脫說明裡的反斜線與雙引號，避免存檔後 HK1.txt 無法執行；說明框不存在時改成提示。
- cmdHK1_SpaceB：HK1Space 資料夾不存在或是空的時候跳出提示，不再出錯。
- 只用到主程式已安裝的 numpy、matplotlib、tkinter，不需要另外安裝套件。
</content>
"""


def HK1_frames(app, v, out):
    # 原本 update() 每一幀前進 speed 步：0, speed, 2*speed, …, steps-1。照這個順序算每一幀的視野，再等間隔取樣來畫
    speed = int(v["speed"])
    trail = int(v["trail"])
    HK1_viewValue.set(v["view"])
    ks = list(range(0, app.steps - 1, speed)) + [app.steps - 1]
    lims = app.view_limits(ks)
    if len(ks) > HK1_MAX_FRAMES:
        pick = sorted(set(np.linspace(0, len(ks) - 1, HK1_MAX_FRAMES).round().astype(int).tolist()))
    else:
        pick = list(range(len(ks)))
    app.setup()
    for n, j in enumerate(pick):
        if out.stopped:
            break
        if n % 10 == 0:
            out.progress('畫動畫 %d / %d 格' % (n, len(pick)))
        app.update(ks[j], trail, lims[j])
        out.frame(app.fig)
    # 原本 len(ks) 幀、每幀 15 毫秒；取樣後每格的間隔照比例拉長，播完的時間跟原本差不多（單格最多 250 毫秒）
    out.animate(interval=min(250, int(round(HK1_INTERVAL * len(ks) / len(pick)))))
    out.status('%s  %s  dt=%g  %d 步；原本 %d 幀，這裡播 %d 格'
               % (app.case, app.method, app.dt, app.steps, len(ks), len(pick)))


def run(v, out):
    out.side(True)
    out.progress('計算軌道…')
    optionValue.set(v["case"])
    HK1_state['last'] = ThreeBodyApp(v["case"], v["method"], float(v["dt"].split('=')[1]), int(v["steps"]))
    HK1_frames(HK1_state['last'], v, out)


def view(v, out):
    if HK1_state['last'] is None:                         # 還沒按過 RUN：沒有東西可以重畫
        out.keep()
        return
    HK1_frames(HK1_state['last'], v, out)


def mknote(v, out):
    out.side(False)
    out.text(HK1_NOTE_TEXT)                      # 原本 mkNOTE 顯示的那段說明


def space(v, out):
    files = sorted(f.name for f in out.space.iterdir() if f.is_file() and not f.name.startswith('.'))
    out.side(False)
    if not files:
        out.text('HK1Space 資料夾是空的。')
        return
    out.text('HK1Space 裡的檔案，按檔名打開：')
    out.files(files)


def doc1(v, out):
    HK1_browse('doc1', out)


def doc2(v, out):
    HK1_browse('doc2', out)


def HK1_browse(name, out):
    out.browse(DOC[name])
    out.status('已交給瀏覽器打開 ' + DOC[name])
    out.keep()
