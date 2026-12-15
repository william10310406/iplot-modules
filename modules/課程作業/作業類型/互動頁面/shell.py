"""作業類型「互動頁面」的外殼：讀一份純 Python 的作業檔，開成 iPLoT 的頁面（app.page）。

作業檔（<代號>.py）只寫 Python，不寫 HTML、JS，不 import tkinter：
    NAME      頁面標題
    CONTROLS  左邊一欄的控制項，每個是 dict(id, kind, label, value, …)
              kind="radio"／"select"：options=[(值, 顯示的字), …]；kind="slider"：min、max、step
              kind="check"：打勾，值是 "1"／"0"；kind="number"／"text"：自己打字的格子（number 可給 min、max、step）
              inline=True 橫排；enabled=lambda v: …  回 False 時這一項變灰
              auto=False 改了不重算（等使用者按按鈕）
    ACTIONS   按鈕：dict(id, label)。按下去呼叫作業檔裡同名的函式 f(v, out)
              main=True 藍色；tip="滑鼠停著的說明"；stop=True 這顆是「停止」：計算中按它，out.stopped 變成 True（不呼叫函式）
              player="pause"／"replay"：這顆直接控制頁面上的動畫（暫停／繼續、重播），不呼叫函式；
              player="pause" 可以再給 alt="繼續 Resume"：暫停的時候按鈕上的字換成它
    TOP       上排由左到右放哪些（按鈕或控制項的 id）；沒列到的按鈕放左欄控制項下面，沒列到的控制項放左欄
    ON_CHANGE 控制項一改就執行哪個函式（不要就不寫；不必列在 ACTIONS）
    ON_CLICK  使用者在圖上點一下就執行哪個函式；函式裡 out.click 是點到的位置（見 Out.click）。不寫：點圖只是放大
    HINT      一開始顯示的說明。有寫的話：左欄先收起來、不自動計算，等使用者按按鈕（動作裡用 out.side(True) 打開左欄）
    NOTE      「說明」分頁的文字。【標題】開一段，「1.」「- 」是清單，縮排的行接在上一項後面
    REFS      「參考資料」分頁：[dict(id, kind, title, note, url= 或 file=), …]
              id 是按下去要呼叫的按鈕（ACTIONS 裡的 id）；kind 是 "網頁"、"影片"、"PDF"、"報告"；
              file= 是 Space 裡的檔名，沒有那個檔就標「未附檔」（kind="報告" 是按了才產生，不標）。上排同一個 id 的按鈕也會跟著標
              （舊寫法 LINKS = [(名字, 網址), …] 也可以，當成網頁）
v 是 {控制項 id: 目前的值（字串）}；out 見下面的 Out。
作業在模組自己的程序裡跑，不另開程序、不連網、只寫作業自己的資料夾（iPLoT 1.2 的守門，D196）。"""

import base64
import html
import importlib.util
import io
import json
import os
import re
import sys
import threading
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRIEF = "要求.md"
INSTALL = {"numpy": "numpy", "matplotlib": "matplotlib", "PIL": "pillow", "pptx": "python-pptx",
           "docx": "python-docx", "sklearn": "scikit-learn"}  # import 名 → pip 名
MISSING = ("這份作業要用 {name}，這台電腦的 Python 還沒有。\n請打開終端機，貼上這一行後按 Enter，裝好再按一次這份作業：\n\n"
           "    python3 -m pip install {pip}\n\n（Windows 把 python3 換成 py）")


class Out:
    """一次動作的輸出：作業檔的函式往這裡放圖和字，外殼送回頁面。"""

    def __init__(self, app, space, api=None):
        self._app, self._figures, self._text, self._status, self._keep = app, [], [], "", False
        self._side, self._files, self._api, self._animate, self._player = None, [], api, None, None
        # 使用者在圖上點的位置（ON_CLICK 的函式才有，其他時候是 None）：
        # dict(fig=第幾張圖, ax=那張圖的第幾個 axes（點在 axes 外是 None）, x=…, y=…（那個 axes 的資料座標）)
        self.click = None
        self.space = space  # 這份作業放檔案的資料夾（<代號>Space/），存檔一律寫這裡

    def figure(self, figsize=(8, 4.4), dpi=110, **kwargs):
        """一張新的 matplotlib Figure；在上面畫就好，不用 show、不用 savefig。"""
        from matplotlib.figure import Figure
        fig = Figure(figsize=figsize, dpi=dpi, **{"layout": "tight", **kwargs})
        self._figures.append(fig)
        return fig

    def text(self, text):
        """圖下面的文字（等寬字）。"""
        self._text.append(str(text))

    def status(self, text):
        """圖上面的一行小字，例如「已存到 …」。只說這一句、不換掉原本的圖：再呼叫 keep()。"""
        self._status = str(text)

    def keep(self):
        """這次動作不換掉頁面上原本的圖和字（存檔、開檔用）。"""
        self._keep = True

    def animate(self, interval=40, loop=False):
        """這次放的每一張圖是動畫的一格：頁面照順序播，每格隔 interval 毫秒，圖下面有「暫停／重播」。
        格數別太多（大約 150 格以內、dpi 80 上下），每一格都是一張 PNG。"""
        self._animate = {"interval": int(interval), "loop": bool(loop)}

    def frame(self, fig):
        """把 fig 現在的樣子存成動畫的一格。同一張圖（自己用 matplotlib.figure.Figure 建一次）改資料、存一格、再改、再存，
        比每格都 out.figure() 重建快很多。最後一樣呼叫 out.animate()。"""
        self._figures.append(_png(fig))

    def player(self, command):
        """叫頁面上正在播的動畫 "pause"（暫停／繼續）或 "replay"（重播）；不換掉畫面。"""
        self._player, self._keep = str(command), True

    def progress(self, text):
        """計算要很久時，隨時說一句現在做到哪（顯示在圖上面那一行）。"""
        if self._api is not None:
            self._api._progress = str(text)

    def preview(self, fig):
        """計算到一半先給頁面看一張圖（算完會被最後的結果換掉）。fig 自己用 matplotlib.figure.Figure 建，不要用 out.figure()。
        別太常呼叫，大約半秒以上一次。"""
        if self._api is not None:
            self._api._preview = _png(fig)

    @property
    def stopped(self):
        """使用者按了「停止」（ACTIONS 裡 stop=True 的那顆）就變 True；長迴圈裡自己看、自己跳出來。"""
        return bool(self._api is not None and self._api._stop)

    def side(self, show):
        """打開或收起左欄的控制項。"""
        self._side = bool(show)

    def files(self, names):
        """在字的下面列出 space 裡的這些檔，一個檔一顆按鈕，按了用電腦預設的程式打開。"""
        self._files = [str(n) for n in names]

    def open(self, path):
        """用電腦預設的程式打開作業資料夾裡的檔（報告、存下來的圖）。"""
        self._app.open(Path(path))

    def browse(self, url):
        """用瀏覽器開網址。主機要先寫在這一格 iplot.py 的 NET 裡（iPLoT 的規定），沒寫會被擋。"""
        self._app.call("os.open", str(url))

    def reveal(self, path):
        """在檔案總管／Finder 顯示。"""
        self._app.reveal(Path(path))


class Api:
    """頁面的 JS 呼叫得到的只有 act、open_file、progress、stop、click；其他屬性都以底線開頭。"""

    def __init__(self, app, homework, space):
        self._app, self._homework, self._space, self._lock = app, homework, space, threading.Lock()
        self._progress, self._stop, self._preview, self._figures = "", False, None, []

    def progress(self):
        """計算中頁面每隔一下來問一次：現在做到哪（一句話，和計算中途的圖）。"""
        return {"text": self._progress, "image": self._preview}

    def stop(self):
        """使用者按了停止：只記下來，作業檔的迴圈自己看 out.stopped。"""
        self._stop = True
        return True

    def click(self, index, fx, fy, values):
        """使用者在第 index 張圖上點了一下（fx、fy 是 0–1，從圖的左上角算）：換成資料座標，交給 ON_CLICK 的函式。"""
        name = getattr(self._homework, "ON_CLICK", None)
        if not name:
            return {"keep": True}
        return self.act(name, values, (index, fx, fy))

    def _where(self, spot):
        try:
            index, fx, fy = int(spot[0]), float(spot[1]), float(spot[2])
            fig = self._figures[index]
            px, py = fx * fig.bbox.width, (1 - fy) * fig.bbox.height
            for n, ax in enumerate(fig.axes):
                if ax.bbox.contains(px, py):
                    x, y = ax.transData.inverted().transform((px, py))
                    return {"fig": index, "ax": n, "x": float(x), "y": float(y)}
            return {"fig": index, "ax": None, "x": fx, "y": fy}
        except Exception:  # noqa: BLE001  圖已經換掉、座標不對：當作沒點到
            return None

    def act(self, name, values, spot=None):
        with self._lock:
            self._progress, self._stop, self._preview = "", False, None
            try:
                actions = {a["id"] for a in self._homework.ACTIONS if not (a.get("stop") or a.get("player"))}
                actions |= {getattr(self._homework, "ON_CHANGE", None)}
                if spot is not None:
                    actions = {getattr(self._homework, "ON_CLICK", None)}
                if name not in actions or not isinstance(values, dict):
                    return {"error": f"沒有這個動作：{name}"}
                out = Out(self._app, self._space, self)
                if spot is not None:
                    out.click = self._where(spot)
                    if out.click is None:
                        return {"keep": True}
                getattr(self._homework, name)({str(k): str(v) for k, v in values.items()}, out)
                if not out._keep:
                    self._figures = out._figures       # 留著：下次點圖要用它把位置換成資料座標
                return {"images": [_png(f) for f in out._figures], "text": "\n\n".join(out._text),
                        "status": out._status, "keep": out._keep, "disabled": _disabled(self._homework, values),
                        "side": out._side, "files": out._files, "animate": out._animate, "player": out._player}
            except ModuleNotFoundError as exc:
                return {"error": _missing(exc)}
            except Exception:  # noqa: BLE001  作業檔裡任何錯都顯示在頁面上，不讓頁面卡住
                return {"error": traceback.format_exc(limit=-6)}

    def open_file(self, name):
        """打開 space 裡的一個檔（只認檔名，不認路徑）。"""
        file = self._space / Path(str(name)).name
        if not file.is_file():
            return {"status": f"{file.name} 不在了", "keep": True}
        self._app.open(file)
        return {"status": f"已交給電腦打開 {file.name}", "keep": True}


def _png(fig):
    if isinstance(fig, str):  # out.frame() 已經存好的一格
        return fig
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _missing(exc):
    name = (exc.name or "").split(".")[0]
    return MISSING.format(name=name, pip=INSTALL.get(name, name))


def _disabled(homework, values):
    return [c["id"] for c in homework.CONTROLS if callable(c.get("enabled")) and not c["enabled"](values)]


def _inline(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text))


def _block(s, mode):
    """一行（不是空行）→（要放在哪個標籤裡，沒有是 None；這一行的 HTML，表格的分隔線是 None）。mode 是現在開著的標籤。"""
    if s.startswith("#"):
        level = min(len(s) - len(s.lstrip("#")), 2) + 1
        return None, f"<h{level}>{_inline(s.lstrip('#').strip())}</h{level}>"
    if s.startswith("- "):
        return "ul", f"<li>{_inline(s[2:])}</li>"
    if re.match(r"\d+\. ", s):
        return "ol", f"<li>{_inline(s.split('. ', 1)[1])}</li>"
    if s.startswith("|"):
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            return mode, None
        tag = "td" if mode == "table" else "th"
        return "table", "<tr>" + "".join(f"<{tag}>{_inline(c)}</{tag}>" for c in cells) + "</tr>"
    return None, f"<p>{_inline(s)}</p>"


def brief_html(text):
    """要求.md 用到的那一點 Markdown：## 標題、- 清單、1. 清單、| 表格、段落、**粗體**。其他照字面。"""
    out, mode = [], None
    for line in [*text.splitlines(), ""]:  # 最後多一行空行：把還開著的標籤關起來
        s = line.strip()
        tag, piece = _block(s, mode) if s else (None, None)
        if tag != mode:
            out += [f"</{mode}>"] if mode else []
            out += [f"<{tag}>"] if tag else []
            mode = tag
        if piece is not None:
            out.append(piece)
    return "\n".join(out)


def find(folder):
    """作業資料夾裡的作業檔：iplot.py 以外的那一個 .py。"""
    files = sorted(f for f in Path(folder).iterdir() if f.suffix == ".py" and f.name != "iplot.py")
    return files[0] if files else None


def _font_list():
    """這台電腦的 matplotlib 自己存的字型清單（家目錄裡的 fontlist-v….json）；沒有就 None。不 import matplotlib 就找得到。"""
    try:
        spec = importlib.util.find_spec("matplotlib")  # 只找它在哪，不 import（一 import 它就去碰家目錄）
        source = (Path(spec.origin).parent / "font_manager.py").read_text(encoding="utf-8")
        version = re.search(r"class FontManager:.*?__version__ = ['\"]?([\w.]+)", source, re.S)
    except (ImportError, AttributeError, OSError, ValueError):
        return None
    home = Path.home()
    if sys.platform.startswith(("linux", "freebsd")):
        cache = Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache") / "matplotlib"
    else:
        cache = home / ".matplotlib"
    if not version:
        return None
    file = cache / f"fontlist-v{version.group(1)}.json"
    return file if file.is_file() else None


def load(file):
    """執行作業檔的最外層（定義函式、資料），回模組。圖一律畫在記憶體裡（Agg）。
    matplotlib 的設定資料夾放這份作業自己的資料夾：守門只准寫按下去的那一格的資料夾，連家目錄裡那一個它也不能碰。
    電腦上已經有字型清單就抄一份過來用，matplotlib 不必重新找字型；沒有的話第一次它會重找，
    那一次守門會說它想另開程序（問系統有哪些字型），圖照樣畫得出來，之後不會再說。"""
    os.environ.setdefault("MPLBACKEND", "Agg")
    # scikit-learn 會另開程序問電腦有幾顆實體核心；先告訴它用幾顆（比全部少一顆）它就不問了，算出來的數字不變
    os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(max((os.cpu_count() or 2) - 1, 1)))
    if "MPLCONFIGDIR" not in os.environ:
        local = Path(file).parent / ".local" / "matplotlib"
        local.mkdir(parents=True, exist_ok=True)
        ready = _font_list()
        if ready is not None and not (local / ready.name).is_file():
            (local / ready.name).write_bytes(ready.read_bytes())
        os.environ["MPLCONFIGDIR"] = str(local)
    spec = importlib.util.spec_from_file_location(f"homework_{file.stem}", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _course(folder):
    """課名：上一層資料夾的 課程.py 裡的 NAME，沒有就用資料夾名。"""
    found = re.search(r"""^NAME\s*=\s*["'](.+?)["']""", _read(Path(folder).parent / "課程.py"), re.M)
    return found.group(1) if found else Path(folder).parent.name


def _read(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _refs(homework, folder):
    """參考資料分頁的每一張卡：哪顆按鈕、種類、標題、說明、在哪裡、檔案在不在。"""
    found = find(Path(folder))
    space = Path(folder) / f"{found.stem}Space" if found else Path(folder)
    refs = getattr(homework, "REFS", None)
    if refs is None:
        refs = [dict(id=None, kind="網頁", title=name, note="", url=url) for name, url in getattr(homework, "LINKS", [])]
    out = []
    for r in refs:
        file = r.get("file")
        out.append({"id": r.get("id"), "kind": r.get("kind", "網頁"), "title": r.get("title", ""), "note": r.get("note", ""),
                    "where": r.get("url") or (f"{space.name}/{file}" if file else ""),
                    "missing": bool(file) and r.get("kind") != "報告" and not (space / file).is_file()})  # 報告是按了才產生的
    return out


def page(homework, folder):
    """這份作業的整頁 HTML（外殼的 page.html 填上作業的資料）。"""
    brief = Path(folder) / BRIEF
    values = {c["id"]: str(c["value"]) for c in homework.CONTROLS}
    data = {
        "name": homework.NAME,
        "brief": brief_html(brief.read_text(encoding="utf-8")) if brief.is_file() else "<p>這份作業沒有寫作業要求。</p>",
        "note": getattr(homework, "NOTE", "").strip("\n"),
        "course": _course(folder),
        "refs": _refs(homework, folder),
        "controls": [{**{k: v for k, v in c.items() if k != "enabled"}, "value": str(c["value"]),
                      "options": [[str(a), str(b)] for a, b in c.get("options", [])]} for c in homework.CONTROLS],
        "actions": list(homework.ACTIONS),
        "top": getattr(homework, "TOP", [a["id"] for a in homework.ACTIONS]),
        "hint": getattr(homework, "HINT", None),
        "on_click": getattr(homework, "ON_CLICK", None),
        "on_change": getattr(homework, "ON_CHANGE", None),
        "disabled": _disabled(homework, values),
    }
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/null", blob)


def open_homework(app, folder):
    """作業那一格按下去：開這份作業的頁面，關掉才回來。"""
    folder = Path(folder)
    file = find(folder)
    if file is None:
        app.log("這個資料夾裡沒有作業檔（iplot.py 以外的 .py）")
        return
    try:
        homework = load(file)
    except ModuleNotFoundError as exc:
        app.log(_missing(exc))
        return
    space = folder / f"{file.stem}Space"
    space.mkdir(exist_ok=True)
    app.page(homework.NAME, page(homework, folder), Api(app, homework, space))
