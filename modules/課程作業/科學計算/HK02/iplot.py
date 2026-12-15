"""HK2：按下去開這份作業的頁面（作業要求、操作、說明）。"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TITLE = "HK2 Jacobi 電位"
# 上排 Doc1 用瀏覽器開的課程網頁（只是開網頁，不送任何資料出去）
NET = {"ocw.aca.ntu.edu.tw": "Doc1：用瀏覽器開課程網頁，不送資料"}
ICON = "📄"
SHELL = next(p for p in HERE.parents if (p / "作業類型" / "互動頁面" / "shell.py").is_file()) / "作業類型" / "互動頁面"


def run(app):
    sys.path.insert(0, str(SHELL))
    try:
        import shell
    finally:
        sys.path.remove(str(SHELL))
    shell.open_homework(app, HERE)
