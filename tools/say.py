"""機器人回覆的句子：設計第 10 節的表（逐字）、加上表裡沒有的幾句（設計第 5.2、7、8 節）。

從使用者來的字串（名稱、帳號名、路徑、版本、訊息）一律經過 code()：issue 的字是資料，
放進回覆時不能變成 @ 提及、#1 連結或 markdown。
"""

import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from iplot_rules import BAD_NAME_TEXT

MAX_REPLY = 20000  # 留言上限 GitHub 文件寫 65,536 字元；20000 在它以內，也比較好讀
MAX_LISTED = 200
MAX_CODE = 500  # 一段行內程式碼最多幾個字；跟 receive.MAX_REASON 一樣，push 被擋的原因不會被截得更短
MARK_RECEIVED = "<!-- iplot-modules:收到了 -->"
MARK_RETRY = "<!-- iplot-modules:再試 -->"

SAY: dict[str, str] = {
    "not_user": "只收一般帳號上傳的。",
    "gone": "上傳的帳號已經不在了，不收。",
    "no_zip": "沒有找到 zip：把模組資料夾壓成 .zip，拖進「模組的 zip」那一格。",
    "many_zips": "一次只能傳一個 zip。",
    "not_agreed": "沒有勾「我知道…」：用表單重新開一個，勾了再送出。",
    "not_licensed": "要勾『以 MIT 授權公開』才能收；用表單重新開一個。",
    "license_like": "zip 裡有像授權的檔：{path}。工作坊的模組一律 MIT，只能有機器人產生的那一份 LICENSE：拿掉 {path} 再傳。",
    "license_unknown": "zip 裡的 LICENSE 不是工作坊產生的。改自工作坊的模組：LICENSE 保持原樣不要改，或拿掉它、"
                       "在表單填「改自工作坊的哪個模組」；自己寫的模組：把 LICENSE 拿掉，機器人會自動補上。"
                       "改自工作坊以外的 MIT 程式：把原作者的授權聲明寫在那個程式檔開頭的註解裡。",
    "fork_unknown": "找不到「{name}」這個模組：填工作坊清單上的名稱，或留空。",
    "download": "下載不到附件（{reason}）。等一下再開一個新的。",
    "too_big": "zip 超過 25 MB。",
    "not_zip": "附件不是 zip。",
    "broken": "這個 zip 打不開或壞了（{kind}）：用 Finder 重新壓縮一次，不要加密碼。",
    "shape": "zip 裡要剛好是一個資料夾（模組的資料夾），裡面有 iplot.py（檔名全小寫）：在 Finder 對著那個資料夾按右鍵「壓縮」。",
    "bad_path": "zip 裡有不能用的路徑：{path}（..、絕對路徑、反斜線、控制字元、Windows 不能用的字元與保留字、"
                "結尾是 . 或空白、空的一段、重複或只差大小寫、檔跟資料夾同名）。",
    "state_file": "zip 裡有你電腦上的執行狀態：{path}（點開頭的檔、設定.json、快取）。這些是每台電腦自己的，"
                  "裝的人會拿到你的設定，甚至帳號：從 zip 拿掉它再傳（模組第一次在別人的電腦上跑時自己產生）。",
    "deps": "沒照 iPLoT 寫模組的規則（AGENTS.md）或沒過審查機器人：{problems}。維護者的模組要守規則：改好再傳，或先在 iPLoT 的 tools/deps_allow.json、tools/review_allow.json 登記。",
    "names_not_utf8": "zip 裡的檔名不是 UTF-8（舊的 Windows 內建壓縮會這樣）：在 Mac 上用 Finder 壓縮，或用 7-Zip。",
    "too_large": "解開之後超過 100 MB。",
    "too_many_files": "解開之後超過 2000 個檔。",
    "too_many_entries": "zip 裡的條目太多（超過 20000 條）。",
    "bad_name": BAD_NAME_TEXT,
    "invisible": "名稱裡有看不見的字元、特別的空白，或混用了不同文字的字母：用一般的字重新取名。",
    "similar": "「{name}」跟「{other}」太像：換一個名字。",
    "reserved": "「{name}」是 iPLoT 自己要用的模組，不能上傳。",
    "removed": "「{name}」已經下架；有問題找研究助理（README 的聯絡方式）。",
    "taken": "「{name}」已經是別的帳號（{owner}）的模組；換一個名字（改資料夾名稱）再傳。",
    "title_taken": "iplot.py 的 TITLE「{title}」是別人的、保留的，或太像別人的名字：拿掉 TITLE，或改成自己的名稱。",
    "case": "大小寫要跟第一次一樣：這個名字第一次傳的是「{first}」。",
    "too_many_uploads": "這個帳號 24 小時內已經傳了 {n} 份：明天再傳，或找研究助理。",
    "too_many_names": "這個帳號已經有 {n} 個名字：明天再傳，或找研究助理。",
    "full": "工作坊的空間快滿了，研究助理處理中；暫時不收新的名字。",
    "syntax": "iplot.py 第 {line} 行：{message}。",
    "syntax_310": "iplot.py 第 {line} 行：{message}。iPLoT 要能在 Python 3.10 跑。",
    "not_utf8": "iplot.py 不是 UTF-8：用 UTF-8 存檔再傳。",
    "too_complex": "iplot.py 解析不了（太複雜）。",
    "surrogate": "iplot.py 的說明、ICON 或 TITLE 裡有不成對的 \\ud800 這類字：拿掉再傳。",
    "changelog": "CHANGELOG.md 讀不出最上面那一版：{reason}。",
    "not_newer": "CHANGELOG.md 最上面那一節的版本 {v} 不比現在的 {cur} 新：把版本號加大再傳。",
    "blocked": "推不上去（{reason}）：多半是檔案裡有密碼或金鑰，拿掉再傳。",
    "retry": "這次沒收成，一小時內會自動再試；一天後還是這樣，在這裡留言。",
    "stuck": "機器人處理不了這份上傳，研究助理會看。",
    "iplot_big": "iplot.py 超過 1 MB。",
    "bad_version": "版本不是 1.2.0 這種寫法：{version}。",
    "not_writable": "這份 zip 寫不進 repo。",
    "held": "{reason}",
}


@dataclass(frozen=True)
class Refusal:
    key: str
    text: str


def _longest_run(text: str) -> int:
    longest = run = 0
    for ch in text:
        run = run + 1 if ch == "`" else 0
        longest = max(longest, run)
    return longest


def _one_line(text: str) -> str:
    """控制字元（Cc、Cf、Zl、Zp）與落單的代理字元（Cs）換成看得見的跳脫寫法，讓字一定只有一行、一定編得成 UTF-8。"""
    out = []
    for ch in text:
        if unicodedata.category(ch) not in ("Cc", "Cf", "Zl", "Zp", "Cs"):
            out.append(ch)
        elif ch in "\n\r\t":
            out.append({"\n": "\\n", "\r": "\\r", "\t": "\\t"}[ch])
        elif ord(ch) < 0x100:
            out.append(f"\\x{ord(ch):02x}")
        elif ord(ch) <= 0xFFFF:
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(f"\\U{ord(ch):08x}")
    return "".join(out)


def code(text: str) -> str:
    """行內程式碼：先把控制字元寫成跳脫、最多 MAX_CODE 個字，然後反引號的數目比內容裡最長的一串多一個；開頭或結尾是反引號、或頭尾都是空白時兩邊補一個空白。"""
    text = text[: MAX_CODE + 1]  # 跳脫只會讓字變長：再後面的字一定會被截掉，先切掉結果一字不差
    text = clip(_one_line(text), MAX_CODE)[0]
    fence = "`" * (_longest_run(text) + 1)
    pad = text.startswith("`") or text.endswith("`") or (bool(text) and text[0].isspace() and text[-1].isspace())
    return f"{fence} {text} {fence}" if pad else f"{fence}{text}{fence}"


def block(lines: Iterable[str]) -> str:
    """程式碼區塊：圍欄比內容裡最長的一串反引號長（至少三個）。"""
    body = "\n".join(lines)
    fence = "`" * max(3, _longest_run(body) + 1)
    return f"{fence}\n{body}\n{fence}"


def clip(text: str, limit: int) -> tuple[str, bool]:
    if len(text) <= limit:
        return text, False
    return text[: limit - 1] + "…", True


def refuse(key: str, **params: str | int) -> Refusal:
    shown = {k: str(v) if isinstance(v, int) else code(v) for k, v in params.items()}
    return Refusal(key, SAY[key].format(**shown))


def received_reply(name: str, version: str, files: Sequence[str], skipped: Mapping[str, int],
                   remarks: Sequence[str], license_lines: Sequence[str] = ()) -> str:
    """「收到了」那一則：公開的檔最多列 MAX_LISTED 條，整則超過 MAX_REPLY 就把列出的條數減到 100、50、20、0。"""
    head = (f"收到了：「{code(name)}」{code(version)}，{len(files)} 個檔。"
            "網站更新之後（通常幾分鐘）在 iPLoT 按「工作坊」就看得到；超過一小時還沒有，在這裡留言。")
    tail: list[str] = []
    if skipped:
        tail.append("略過的檔（不公開，也不會裝到別人的電腦上）：\n" + block(f"{group} {n} 個" for group, n in skipped.items()))
        if any(group.startswith(".git") for group in skipped):
            tail.append("名字以 .git 開頭的檔與資料夾（.gitignore、.github…）一律不收：它們會讓 git 少收或改掉檔。")
    if remarks:
        tail.append("\n".join(f"- {remark}" for remark in remarks))
    if license_lines:
        tail.append("LICENSE 由機器人產生（zip 裡的 LICENSE 不會原樣收進去），版權人依先後：\n" + block(license_lines))
    tail.append(MARK_RECEIVED)

    reply = ""
    for limit in (MAX_LISTED, 100, 50, 20, 0):
        parts = [head]
        if files:
            lines = [f"{name}/{path}" for path in files[:limit]]
            if len(files) > limit:
                lines.append(f"還有 {len(files) - limit} 個")
            parts.append("公開的檔（誰都看得到、下載得到）：\n" + block(lines))
        reply = "\n\n".join(parts + tail)
        if len(reply) <= MAX_REPLY:
            break
    return reply


def short_reply(name: str, version: str, count: int | None) -> str:
    """回覆送不出去時的短版。"""
    shown = "" if count is None else f"，{count} 個檔"
    return f"收到了：「{code(name)}」{code(version)}{shown}。\n{MARK_RECEIVED}"
