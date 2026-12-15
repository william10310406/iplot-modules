"""HK1：按下去開這份作業的頁面（作業要求、操作、說明）。"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TITLE = "HK1 軌道模擬"
# 上排 Doc1、Doc2 用瀏覽器開的參考資料（只是開網頁，不送任何資料出去）
NET = {"en.wikipedia.org": "Doc1：用瀏覽器開維基百科的三體問題，不送資料",
       "towardsdatascience.com": "Doc2：用瀏覽器開教學文章，不送資料"}
ICON = "📄"
SHELL = next(p for p in HERE.parents if (p / "作業類型" / "互動頁面" / "shell.py").is_file()) / "作業類型" / "互動頁面"


def run(app):
    sys.path.insert(0, str(SHELL))
    try:
        import shell
    finally:
        sys.path.remove(str(SHELL))
    shell.open_homework(app, HERE)
