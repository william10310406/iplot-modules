# 課程作業

一門課一格、一份作業一格。按一份作業，打開一頁：

- **作業要求**：老師的題目、評量、繳交規則。
- **操作**：一份做完的作業，可以直接按（選 case、按 RUN、改選項、產生報告）。
- **說明**：怎麼操作、怎麼做的。

隨附一門課「科學計算」，五份作業（HK1–HK5）。需要 iPLoT 1.2 以上。

## 面板上的樣子

```
課程作業
└─ 科學計算
   ├─ HK1   三體問題與二體運行（動畫）
   ├─ HK2   Jacobi 法解 Poisson 方程（PowerPoint 報告）
   ├─ HK3   影像壓縮（Word 報告）
   ├─ HK4   用 wavelet 做影像邊緣偵測（PDF 報告）
   ├─ HK5   用 PCA 與 RSF 分類鳶尾花（HTML 報告）
   └─ 新作業範本
```

按「科學計算」本身只會在訊息區列出有哪些作業；要看作業，按它右下角的 ▸ 展開，再按那一份。

## 操作一份作業

操作方式跟原本交出去的作業一樣：

1. 上排選 case，按 **RUN**。
2. 左邊出現選項的話，改選項會立刻重算。
3. **Doc** 開頭的按鈕是參考資料與報告：開網頁的會交給瀏覽器；產生報告的會把檔案存到這份作業的 `HKnSpace/`，再用電腦預設的程式打開（PowerPoint、Word、PDF、瀏覽器）。
4. **Space** 列出 `HKnSpace/` 裡的檔，按檔名打開。
5. **mkNOTE** 顯示這份作業的說明。

## 要先裝什麼

作業用這台電腦的 Python 直接算，不另外建 `.venv`。缺套件時頁面會顯示缺哪一個、要在終端機貼哪一行；模組不會自己裝。

| 作業 | 要用的套件 |
|---|---|
| 全部 | numpy、matplotlib |
| HK2 的報告 | python-pptx |
| HK3 | pillow；報告要 python-docx |
| HK4 | pillow |
| HK5 的 case-2 | scikit-learn（沒有也能看其他的） |

一次裝完：

```
python3 -m pip install numpy matplotlib pillow python-pptx python-docx scikit-learn
```

（Windows 把 `python3` 換成 `py`。）

## 寫一份新作業

1. 打開 `modules/課程作業/科學計算/`，把 **新作業範本** 這個資料夾複製一份，改名成作業的名字（例如 `HK06`）。
2. 把裡面的 `範本.py` 改名（例如 `HK6.py`）。
3. 題目寫在 `要求.md`。
4. 照 `HK6.py` 最上面的說明改三段：計算、畫面上有什麼、每顆按鈕做什麼。
5. 重開 iPLoT，面板上就多一格。

整份作業只寫 Python。畫面不用自己排，列出來就好：

```python
CONTROLS = [dict(id="freq", kind="slider", label="頻率", value=3, min=1, max=10)]
ACTIONS = [dict(id="run", label="RUN", main=True)]

def run(v, out):
    ax = out.figure().subplots()      # 一張 matplotlib 的圖
    ax.plot(...)
    out.text("圖下面的字")
```

能用的名字（`CONTROLS` 的種類、`TOP`、`HINT`、`out` 的每個方法）寫在 `作業類型/互動頁面/shell.py` 最上面；`科學計算/HK05/HK5.py` 是一份完整的例子。

### 作業不能做的事

iPLoT 1.2 對從工作坊裝來的模組有守門，作業檔照這幾條寫就不會被擋：

- 不另開程序（`subprocess`、`os.system`）、不自己裝套件。
- 存檔只存到 `out.space`（這份作業的 `HKnSpace/`）。
- 打開檔案用 `out.open()`；開網站用 `out.browse()`，並把主機寫進那一格 `iplot.py` 的 `NET`。
- 不連網。

## 檔案放在哪

| 位置 | 是什麼 |
|---|---|
| `作業類型/互動頁面/` | 外殼：`shell.py` 讀作業檔、開頁面；`page.html` 是所有作業共用的版面 |
| `科學計算/HKnn/` | 一份作業：`iplot.py`（面板上那一格）、`HKn.py`（作業）、`要求.md`、`HKnSpace/`（素材與產生的檔） |
| `科學計算/新作業範本/` | 複製來寫新作業用 |

每份作業的資料夾裡會長出一個 `.local/`（matplotlib 的字型清單），可以刪，下次會再建。

## 舊的做法（0.1）

0.1 版的「新增一門課、新增作業、檢查與打包」（`框架/`、`作業類型/算完畫圖/`）還留著，但那一套要替每門課建 `.venv`、另開程序跑作業，從工作坊裝來的模組在 iPLoT 1.2 會被守門擋下來。0.1 的說明在這一版之前的 README；「加入範例課程」已經拿掉，因為課現在直接跟著模組來。

## 限制

- 頁面視窗的大小由 iPLoT 決定（640×520）。
- HK4 的 PDF 報告是事先編好放在 `HK4Space/` 的；編 PDF 要另開程序，模組自己不能做。
- Windows 未經實機驗證。
