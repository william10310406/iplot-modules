"""HK5：按下去開這份作業的頁面（作業要求、操作、說明）。"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TITLE = "HK5 鳶尾花分類"
# 上排 Doc1、Doc2、Doc4 用瀏覽器開的參考資料（只是開網頁，不送任何資料出去）
NET = {"www.youtube.com": "Doc1、Doc4：用瀏覽器開教學影片，不送資料", "arxiv.org": "Doc2：用瀏覽器開教學文章，不送資料"}
ICON = "📄"
SHELL = next(p for p in HERE.parents if (p / "作業類型" / "互動頁面" / "shell.py").is_file()) / "作業類型" / "互動頁面"


def run(app):
    sys.path.insert(0, str(SHELL))
    try:
        import shell
    finally:
        sys.path.remove(str(SHELL))
    shell.open_homework(app, HERE)
