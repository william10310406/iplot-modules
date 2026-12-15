"""科學計算：每一份作業一格，按下去看作業要求、操作做完的作業。按這一格：列出這門課有哪些作業。"""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
TITLE = "科學計算"


def run(app):
    found = sorted(p for p in HERE.iterdir() if p.is_dir() and not p.name.startswith(".") and (p / "iplot.py").is_file())
    app.log("科學計算：" + "、".join(p.name for p in found) + "。按這一格右下角的 ▸ 展開，再按要看的那一份。")
    app.log("要寫新作業：把「新作業範本」資料夾複製一份、改名，照裡面 .py 最上面的說明改。")
