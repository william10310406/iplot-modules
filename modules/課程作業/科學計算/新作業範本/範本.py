"""新作業的範本：整份只寫 Python。照著改就是一份新作業。

怎麼開始：
  1. 把「新作業範本」這個資料夾複製一份，改名成作業的名字（例如 HK06）。重開 iPLoT，面板上就多一格。
  2. 把這個檔改名（例如 HK6.py）。放檔案的資料夾 HK6Space 第一次按的時候會自己建，舊的「範本Space」可以刪掉。
  3. 題目寫在 要求.md；下面三段照自己的作業改。

三段：1. 計算　2. 畫面上有什麼　3. 每顆按鈕做什麼
"""
import numpy as np

# ---------------- 1. 計算（跟畫面無關的純 Python） ----------------
def wave(kind, freq, n=400):
    x = np.linspace(0, 2 * np.pi, n)
    y = np.sin(freq * x) if kind == "sin" else np.cos(freq * x)
    return x, y


# ---------------- 2. 畫面上有什麼（外殼照這裡畫，不用自己排版） ----------------
NAME = "新作業範本"                      # 視窗標題
CONTROLS = [                             # 選項。kind 可以是 radio、select、slider、check、number、text
    dict(id="case", kind="select", label="case", value="case-1", auto=False,   # auto=False：改了不重算，等按 RUN
         options=[("case-1", "case-1"), ("case-2", "case-2")]),
    dict(id="kind", kind="radio", label="函數", value="sin", options=[("sin", "sin"), ("cos", "cos")]),
    dict(id="freq", kind="slider", label="頻率", value=3, min=1, max=10, step=1),
]
ACTIONS = [                              # 按鈕。按下去會呼叫下面同名的函式
    dict(id="run", label="RUN", main=True, tip="執行目前選的 case"),
    dict(id="space", label="Space", tip="開啟已存的檔案"),
    dict(id="save", label="存結果"),
]
TOP = ["run", "case", "space"]           # 上排由左到右放哪些；沒列到的在左欄（選項在上、按鈕在下）
ON_CHANGE = "view"                       # 左欄的選項一改，就呼叫 view 重算
HINT = """按上排的 RUN 執行目前選的 case。

case-1：畫一條波
case-2：把 sin 和 cos 畫在一起"""          # 一打開先顯示這段；不寫 HINT 的話一打開就直接算
NOTE = """【操作】選 case 按 RUN；左邊改選項會立刻重畫；「存結果」把圖存到 Space。

【做法】這裡寫這份作業怎麼做的。"""         # 「說明」分頁的文字


# ---------------- 3. 每顆按鈕做什麼 ----------------
# v 是目前每個選項的值（都是字串），例如 v["freq"] == "3"
# out 是輸出：out.figure() 拿一張圖來畫、out.text("…") 圖下面的字、out.space 是放檔案的資料夾
# 其他：out.side(True/False) 開關左欄、out.files([...]) 列檔案、out.open(檔) 打開、out.status("一句話")、
#       out.animate(毫秒) 把這次的圖當動畫播、out.progress("做到哪")、out.stopped、out.browse(網址)
def run(v, out):
    if v["case"] == "case-1":
        out.side(True)                   # case-1 有左邊的選項
        view(v, out)
    else:
        out.side(False)
        ax = out.figure().subplots()
        for kind in ("sin", "cos"):
            ax.plot(*wave(kind, 2), label=kind)
        ax.legend()
        out.text("case-2：sin 與 cos，頻率 2")


def view(v, out):
    x, y = wave(v["kind"], int(v["freq"]))
    ax = out.figure().subplots()         # 就是 matplotlib 的 Figure，照平常的方式畫；不用 show、不用 savefig
    ax.plot(x, y)
    ax.set_title("%s(%s x)" % (v["kind"], v["freq"]))
    out.text("最大值 %.3f    最小值 %.3f" % (y.max(), y.min()))


def save(v, out):
    from matplotlib.figure import Figure
    x, y = wave(v["kind"], int(v["freq"]))
    fig = Figure(figsize=(6, 3), layout="tight")
    fig.subplots().plot(x, y)
    fig.savefig(out.space / "result.png")          # 存檔一律存到 out.space（這份作業自己的 Space 資料夾）
    out.status("已存到 Space/result.png，按上排的 Space 可以打開")
    out.keep()                                     # 不換掉畫面上原本的圖


def space(v, out):
    files = sorted(f.name for f in out.space.iterdir() if f.is_file() and not f.name.startswith("."))
    out.side(False)
    out.text("Space 裡的檔案，按檔名打開：" if files else "Space 還沒有檔案。先按「存結果」。")
    out.files(files)
