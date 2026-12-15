"""按下去開這份作業的頁面（作業要求、操作、說明）。要寫新作業：把這整個資料夾複製一份、改名（例如 HK06），再改裡面的 .py。"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ICON = "📝"
# 這一格在面板上的名字就是資料夾的名字。作業要用瀏覽器開網站（out.browse）的話，在這裡申報主機，例如：
# NET = {"www.youtube.com": "Doc1：用瀏覽器開教學影片，不送資料"}
SHELL = next(p for p in HERE.parents if (p / "作業類型" / "互動頁面" / "shell.py").is_file()) / "作業類型" / "互動頁面"


def run(app):
    sys.path.insert(0, str(SHELL))
    try:
        import shell
    finally:
        sys.path.remove(str(SHELL))
    shell.open_homework(app, HERE)
