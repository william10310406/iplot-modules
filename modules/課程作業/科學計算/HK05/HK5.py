"""科學計算 作業 5：用 PCA 與 RSF（挑特徵）分類鳶尾花。

「互動頁面」類型的作業檔：只寫 Python，畫面由外殼（作業類型/互動頁面/shell.py）負責。
第 1、2 段（資料與計算、畫圖）和報告的內容照原本交出去的 HK5.txt；原本 tkinter 的畫面換成下面的 CONTROLS、ACTIONS。"""
import base64
import collections
import csv
import io
import itertools
from html import escape as HK5_escape
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.figure import Figure

try:  # scikit-learn 只用來「對照自己寫的結果」和 case-2 的葡萄酒資料，沒有也不影響主功能
    import sklearn  # noqa: F401
    HK5_HAS_SKLEARN = True
except Exception:
    HK5_HAS_SKLEARN = False

matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'PingFang TC', 'Microsoft JhengHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False


# ---------------- 1. 資料與計算（都用 numpy 自己寫） ----------------
HK5_NAMES = ['setosa', 'versicolor', 'virginica']
HK5_FEATS = ['花萼長', '花萼寬', '花瓣長', '花瓣寬']
HK5_FEATS_EN = ['sepal_length', 'sepal_width', 'petal_length', 'petal_width']
# 鳶尾花 150 筆（單位 cm），每 4 個數字一筆；前 50 筆 setosa、中 50 versicolor、後 50 virginica
HK5_IRIS = """
5.1 3.5 1.4 0.2   4.9 3.0 1.4 0.2   4.7 3.2 1.3 0.2   4.6 3.1 1.5 0.2   5.0 3.6 1.4 0.2
5.4 3.9 1.7 0.4   4.6 3.4 1.4 0.3   5.0 3.4 1.5 0.2   4.4 2.9 1.4 0.2   4.9 3.1 1.5 0.1
5.4 3.7 1.5 0.2   4.8 3.4 1.6 0.2   4.8 3.0 1.4 0.1   4.3 3.0 1.1 0.1   5.8 4.0 1.2 0.2
5.7 4.4 1.5 0.4   5.4 3.9 1.3 0.4   5.1 3.5 1.4 0.3   5.7 3.8 1.7 0.3   5.1 3.8 1.5 0.3
5.4 3.4 1.7 0.2   5.1 3.7 1.5 0.4   4.6 3.6 1.0 0.2   5.1 3.3 1.7 0.5   4.8 3.4 1.9 0.2
5.0 3.0 1.6 0.2   5.0 3.4 1.6 0.4   5.2 3.5 1.5 0.2   5.2 3.4 1.4 0.2   4.7 3.2 1.6 0.2
4.8 3.1 1.6 0.2   5.4 3.4 1.5 0.4   5.2 4.1 1.5 0.1   5.5 4.2 1.4 0.2   4.9 3.1 1.5 0.2
5.0 3.2 1.2 0.2   5.5 3.5 1.3 0.2   4.9 3.6 1.4 0.1   4.4 3.0 1.3 0.2   5.1 3.4 1.5 0.2
5.0 3.5 1.3 0.3   4.5 2.3 1.3 0.3   4.4 3.2 1.3 0.2   5.0 3.5 1.6 0.6   5.1 3.8 1.9 0.4
4.8 3.0 1.4 0.3   5.1 3.8 1.6 0.2   4.6 3.2 1.4 0.2   5.3 3.7 1.5 0.2   5.0 3.3 1.4 0.2
7.0 3.2 4.7 1.4   6.4 3.2 4.5 1.5   6.9 3.1 4.9 1.5   5.5 2.3 4.0 1.3   6.5 2.8 4.6 1.5
5.7 2.8 4.5 1.3   6.3 3.3 4.7 1.6   4.9 2.4 3.3 1.0   6.6 2.9 4.6 1.3   5.2 2.7 3.9 1.4
5.0 2.0 3.5 1.0   5.9 3.0 4.2 1.5   6.0 2.2 4.0 1.0   6.1 2.9 4.7 1.4   5.6 2.9 3.6 1.3
6.7 3.1 4.4 1.4   5.6 3.0 4.5 1.5   5.8 2.7 4.1 1.0   6.2 2.2 4.5 1.5   5.6 2.5 3.9 1.1
5.9 3.2 4.8 1.8   6.1 2.8 4.0 1.3   6.3 2.5 4.9 1.5   6.1 2.8 4.7 1.2   6.4 2.9 4.3 1.3
6.6 3.0 4.4 1.4   6.8 2.8 4.8 1.4   6.7 3.0 5.0 1.7   6.0 2.9 4.5 1.5   5.7 2.6 3.5 1.0
5.5 2.4 3.8 1.1   5.5 2.4 3.7 1.0   5.8 2.7 3.9 1.2   6.0 2.7 5.1 1.6   5.4 3.0 4.5 1.5
6.0 3.4 4.5 1.6   6.7 3.1 4.7 1.5   6.3 2.3 4.4 1.3   5.6 3.0 4.1 1.3   5.5 2.5 4.0 1.3
5.5 2.6 4.4 1.2   6.1 3.0 4.6 1.4   5.8 2.6 4.0 1.2   5.0 2.3 3.3 1.0   5.6 2.7 4.2 1.3
5.7 3.0 4.2 1.2   5.7 2.9 4.2 1.3   6.2 2.9 4.3 1.3   5.1 2.5 3.0 1.1   5.7 2.8 4.1 1.3
6.3 3.3 6.0 2.5   5.8 2.7 5.1 1.9   7.1 3.0 5.9 2.1   6.3 2.9 5.6 1.8   6.5 3.0 5.8 2.2
7.6 3.0 6.6 2.1   4.9 2.5 4.5 1.7   7.3 2.9 6.3 1.8   6.7 2.5 5.8 1.8   7.2 3.6 6.1 2.5
6.5 3.2 5.1 2.0   6.4 2.7 5.3 1.9   6.8 3.0 5.5 2.1   5.7 2.5 5.0 2.0   5.8 2.8 5.1 2.4
6.4 3.2 5.3 2.3   6.5 3.0 5.5 1.8   7.7 3.8 6.7 2.2   7.7 2.6 6.9 2.3   6.0 2.2 5.0 1.5
6.9 3.2 5.7 2.3   5.6 2.8 4.9 2.0   7.7 2.8 6.7 2.0   6.3 2.7 4.9 1.8   6.7 3.3 5.7 2.1
7.2 3.2 6.0 1.8   6.2 2.8 4.8 1.8   6.1 3.0 4.9 1.8   6.4 2.8 5.6 2.1   7.2 3.0 5.8 1.6
7.4 2.8 6.1 1.9   7.9 3.8 6.4 2.0   6.4 2.8 5.6 2.2   6.3 2.8 5.1 1.5   6.1 2.6 5.6 1.4
7.7 3.0 6.1 2.3   6.3 3.4 5.6 2.4   6.4 3.1 5.5 1.8   6.0 3.0 4.8 1.8   6.9 3.1 5.4 2.1
6.7 3.1 5.6 2.4   6.9 3.1 5.1 2.3   5.8 2.7 5.1 1.9   6.8 3.2 5.9 2.3   6.7 3.3 5.7 2.5
6.7 3.0 5.2 2.3   6.3 2.5 5.0 1.9   6.5 3.0 5.2 2.0   6.2 3.4 5.4 2.3   5.9 3.0 5.1 1.8
"""

# 比較用的 8 種特徵組合與 4 種分類器
HK5_SETS = [('ALL', 4), ('PCA', 1), ('PCA', 2), ('PCA', 3), ('PCA', 4), ('RSF', 1), ('RSF', 2), ('RSF', 3)]
HK5_CLFS = ['NC', 'KNN', 'GNB', 'KMEANS']
HK5_CLF_NAME = {'NC': '最近質心', 'KNN': 'k-NN', 'GNB': '單純貝氏', 'KMEANS': 'K-means'}


def HK5_set_name(method, m):
    return 'ALL4' if method == 'ALL' else '%s%d' % (method, m)


def HK5_load_iris():
    X = np.array(HK5_IRIS.split(), float).reshape(150, 4)
    y = np.repeat([0, 1, 2], 50)
    return X, y


def HK5_standardize(Xtr, Xte):
    # 平均與標準差只用訓練資料算，再套到測試資料（測試資料不能偷看）
    mu = Xtr.mean(0)
    sd = Xtr.std(0)
    return (Xtr - mu) / sd, (Xte - mu) / sd


def HK5_pca(Z):
    C = np.cov(Z, rowvar=False)                 # 共變異數矩陣
    vals, vecs = np.linalg.eigh(C)              # 特徵值、特徵向量（由小到大）
    order = np.argsort(vals)[::-1]              # 改成由大到小
    vals, vecs = vals[order], vecs[:, order]
    for j in range(vecs.shape[1]):              # 正負號不固定：讓絕對值最大的元素為正
        if vecs[np.argmax(np.abs(vecs[:, j])), j] < 0:
            vecs[:, j] = -vecs[:, j]
    return vals, vecs


def HK5_pca_svd(Z):
    # 另一種算法：Z = U S Vt，特徵值 = S 的平方 / (n-1)
    S = np.linalg.svd(Z - Z.mean(0), compute_uv=False)
    return S ** 2 / (len(Z) - 1)


def HK5_fisher(X, y):
    # Fisher score = 類別之間的差異 / 類別內部的差異，越大代表這個特徵越能分開三種花
    mu = X.mean(0)
    between = 0
    within = 0
    for c in np.unique(y):
        Xc = X[y == c]
        between = between + len(Xc) * (Xc.mean(0) - mu) ** 2
        within = within + len(Xc) * Xc.var(0)
    return between / within


def HK5_folds(y, seed=42, n=5):
    # 分層 5-fold：每一類各自打亂後平均分成 5 份
    rng = np.random.default_rng(seed)
    fold = np.zeros(len(y), int)
    for c in np.unique(y):
        idx = rng.permutation(np.where(y == c)[0])
        fold[idx] = np.arange(len(idx)) % n
    return fold


def HK5_features(Xtr, ytr, Xte, method, m):
    # method: ALL 全部、PCA 降成 m 維、RSF 依 Fisher score 挑 m 個、SUB 指定哪幾欄
    Ztr, Zte = HK5_standardize(Xtr, Xte)
    if method == 'PCA':
        W = HK5_pca(Ztr)[1][:, :m]
        return Ztr @ W, Zte @ W, None
    if method == 'RSF':
        used = [int(j) for j in np.argsort(-HK5_fisher(Xtr, ytr), kind='stable')[:m]]
    elif method == 'SUB':
        used = list(m)
    else:
        used = [0, 1, 2, 3]
    return Ztr[:, used], Zte[:, used], used


def HK5_dist2(A, B):
    # A 的每一列到 B 的每一列的距離平方
    return ((A[:, None, :] - B[None, :, :]) ** 2).sum(2)


def HK5_kmeans(F, K=3, seed=0, restarts=10):
    rng = np.random.default_rng(seed)
    best_error, best_centers = None, None
    for _ in range(restarts):                   # 換 10 組起點，留誤差最小的
        C = F[rng.choice(len(F), K, replace=False)]
        for _ in range(100):
            group = HK5_dist2(F, C).argmin(1)
            new = np.array([F[group == j].mean(0) if np.any(group == j) else C[j] for j in range(K)])
            if np.allclose(new, C):
                break
            C = new
        error = HK5_dist2(F, C).min(1).sum()
        if best_error is None or error < best_error:
            best_error, best_centers = error, C
    return best_centers


def HK5_name_groups(group, y):
    # K-means 只分出 0/1/2 群，不知道哪群是哪種花：6 種對應全試，取訓練資料對最多的
    return np.array(max(itertools.permutations(range(3)), key=lambda p: np.sum(np.array(p)[group] == y)))


def HK5_predict(clf, Ftr, ytr, Fte, k=5):
    if clf == 'NC':                             # 最近質心：離哪一類的平均點最近
        C = np.array([Ftr[ytr == c].mean(0) for c in range(3)])
        return HK5_dist2(Fte, C).argmin(1)
    if clf == 'KNN':                            # k-NN：最近的 k 個鄰居投票
        near = np.argsort(HK5_dist2(Fte, Ftr), axis=1, kind='stable')[:, :k]
        return np.array([np.bincount(ytr[row], minlength=3).argmax() for row in near])
    if clf == 'GNB':                            # 高斯單純貝氏：每個特徵當成常態分布
        eps = 1e-9 * Ftr.var(0).max()
        score = []
        for c in range(3):
            Fc = Ftr[ytr == c]
            mu, var = Fc.mean(0), Fc.var(0) + eps
            log_p = -0.5 * np.sum(np.log(2 * np.pi * var) + (Fte - mu) ** 2 / var, axis=1)
            score.append(np.log(len(Fc) / len(Ftr)) + log_p)
        return np.array(score).argmax(0)
    C = HK5_kmeans(Ftr)                         # K-means：分群時不看類別，分完才命名
    names = HK5_name_groups(HK5_dist2(Ftr, C).argmin(1), ytr)
    return names[HK5_dist2(Fte, C).argmin(1)]


def HK5_metrics(y, pred, K=3):
    cm = np.zeros((K, K), int)                  # 混淆矩陣：列=真實，欄=預測
    np.add.at(cm, (y, pred), 1)
    tp = np.diag(cm)
    fp = cm.sum(0) - tp
    fn = cm.sum(1) - tp

    def div(a, b):                              # 分母是 0 時記為 0
        return np.divide(a, b, out=np.zeros(K), where=b > 0)

    jaccard = div(tp, tp + fp + fn)
    return dict(cm=cm, acc=tp.sum() / cm.sum(), precision=div(tp, tp + fp), recall=div(tp, tp + fn),
                f1=div(2 * tp, 2 * tp + fp + fn), jaccard=jaccard, mJ=jaccard.mean())


def HK5_evaluate(X, y, method, m, clf, k=5, seed=42):
    # 5-fold：每次 4 份訓練、1 份測試，150 筆各當一次測試資料，最後合起來算指標
    fold = HK5_folds(y, seed)
    pred = np.zeros(len(y), int)
    used = []
    for i in range(5):
        train, test = fold != i, fold == i
        Ftr, Fte, u = HK5_features(X[train], y[train], X[test], method, m)
        pred[test] = HK5_predict(clf, Ftr, y[train], Fte, k)
        used.append(u)
    result = HK5_metrics(y, pred)
    result.update(pred=pred, fold=fold, used=used)
    return result


def HK5_compare(X, y, k=5):
    return {(s, c): HK5_evaluate(X, y, s[0], s[1], c, k) for s in HK5_SETS for c in HK5_CLFS}


def HK5_stability(X, y, clf, k=5, seeds=range(10)):
    # 換不同的分組方式重做，回傳每種特徵組合的（平均, 標準差）
    out = []
    for method, m in HK5_SETS:
        v = [HK5_evaluate(X, y, method, m, clf, k, s)['mJ'] for s in seeds]
        out.append((float(np.mean(v)), float(np.std(v))))
    return out


def HK5_subsets(X, y, clf, k=5):
    # 4 個特徵的 15 種組合全部試一次，由好到差排列
    rows = []
    for size in (1, 2, 3, 4):
        for combo in itertools.combinations(range(4), size):
            r = HK5_evaluate(X, y, 'SUB', combo, clf, k)
            rows.append((combo, r['mJ'], r['acc']))
    return sorted(rows, key=lambda row: -row[1])


# ---------------- 2. 畫圖 ----------------
HK5_COLORS = ['#0072B2', '#E69F00', '#009E73', '#CC79A7']
HK5_MARKS = ['o', 's', '^', 'D']


def HK5_scatter(ax, P, label, names, title):
    for c in range(3):
        ax.scatter(P[label == c, 0], P[label == c, 1], s=16, color=HK5_COLORS[c], marker=HK5_MARKS[c], label=names[c])
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=7)


def HK5_fig_result(fig, X, y, r, method):
    fig.clear()
    left, right = fig.subplots(1, 2, gridspec_kw={'width_ratios': [1.4, 1]})
    # 左圖只是用 2 個座標看資料分布；RSF 畫分數最高的兩個特徵，其他畫 PC1、PC2
    if method == 'RSF':
        a, b = np.argsort(-HK5_fisher(X, y))[:2]
        P, xlabel, ylabel = X[:, [a, b]], HK5_FEATS[a] + ' (cm)', HK5_FEATS[b] + ' (cm)'
    else:
        Z = HK5_standardize(X, X)[0]
        P, xlabel, ylabel = Z @ HK5_pca(Z)[1][:, :2], 'PC1', 'PC2'
    HK5_scatter(left, P, y, HK5_NAMES, '資料分布（黑圈 = 分錯）')
    wrong = r['pred'] != y
    left.scatter(P[wrong, 0], P[wrong, 1], s=90, facecolors='none', edgecolors='black')
    left.set_xlabel(xlabel, fontsize=8)
    left.set_ylabel(ylabel, fontsize=8)
    left.legend(fontsize=7)
    cm = r['cm']
    right.imshow(cm, cmap='Greys', vmin=0, vmax=50)
    for i in range(3):
        for j in range(3):
            right.text(j, i, str(cm[i, j]), ha='center', va='center', color='white' if cm[i, j] > 25 else 'black')
    right.set_xticks(range(3), ['set', 'ver', 'vir'])
    right.set_yticks(range(3), ['set', 'ver', 'vir'])
    right.set_xlabel('預測', fontsize=8)
    right.set_ylabel('真實', fontsize=8)
    right.set_title('混淆矩陣', fontsize=9)
    right.tick_params(labelsize=7)


def HK5_fig_dots(fig, clfs, J, title, err=None):
    # J[i, j]：第 i 種特徵組合、第 j 個分類器的 macro Jaccard
    fig.clear()
    ax = fig.add_subplot(111)
    x = np.arange(len(HK5_SETS))
    for j, clf in enumerate(clfs):
        c = HK5_CLFS.index(clf)
        shift = (j - (len(clfs) - 1) / 2) * 0.17
        ax.errorbar(x + shift, J[:, j], yerr=None if err is None else err[:, j], fmt=HK5_MARKS[c],
                    color=HK5_COLORS[c], ms=5, capsize=2, linestyle='none', label=HK5_CLF_NAME[clf])
    low = float(np.min(J - (0 if err is None else err)))
    ax.set_ylim(low - 0.1, 1.01)
    ax.set_xticks(x, [HK5_set_name(*s) for s in HK5_SETS])
    ax.set_ylabel('macro Jaccard', fontsize=8)
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=7)
    ax.grid(axis='y', alpha=0.3)
    if len(clfs) > 1:                           # 只有一組資料時標題已經寫了，不用圖例
        ax.legend(fontsize=7, ncol=4, loc='lower center')


# ---------------- 3. 畫面（外殼照這裡畫） ----------------
NAME = "HK5 用 PCA 與 RSF 分類鳶尾花"
DOC = {"doc1": "https://www.youtube.com/watch?v=_6UjscCJrYE", "doc2": "https://arxiv.org/abs/1404.1100",
       "doc4": "https://www.youtube.com/watch?v=96v3YO_fYI0"}
REFS = [   # 「參考資料」分頁；上排同 id 的按鈕滑鼠停著也會顯示
    dict(id="doc1", kind="影片", title="Principal Component Analysis (PCA) Explained Simply（YouTube）", url=DOC["doc1"],
         note="用簡單的方式說明主成分分析（PCA），對應 case-3 的「PCA 降維」。"),
    dict(id="doc2", kind="網頁", title="A Tutorial on Principal Component Analysis（Shlens, arXiv:1404.1100）", url=DOC["doc2"],
         note="從直覺推導 PCA 背後的數學（共變異數矩陣、特徵向量、SVD），說明什麼時候適合用 PCA。"),
    dict(id="report", kind="報告", title="HTML 報告 HK5.html", file="HK5.html",
         note="作業的完整報告：流程、結果表與圖。按了會重新計算並產生網頁（約數秒），再用瀏覽器打開。"),
    dict(id="doc4", kind="影片", title="Jaccard Similarity explained with examples（YouTube）", url=DOC["doc4"],
         note="用例子說明 Jaccard 相似度；作業用它（Jaccard index）衡量分類結果和真實品種有多一致。"),
]
CONTROLS = [
    dict(id="case", kind="select", label="case", value="case-3", auto=False,
         options=[("case-1", "case-1 鳶尾花分群"), ("case-2", "case-2 葡萄酒分群"), ("case-3", "case-3 本次作業")]),
    dict(id="method", kind="radio", label="特徵", value="RSF",
         options=[("ALL", "全部 4 個"), ("PCA", "PCA 降維"), ("RSF", "RSF 挑特徵")]),
    dict(id="m", kind="radio", label="維度 / 個數", value="2", inline=True,
         enabled=lambda v: v["method"] != "ALL", options=[(i, i) for i in (1, 2, 3, 4)]),
    dict(id="clf", kind="radio", label="分類器", value="KNN",
         options=[(c, HK5_CLF_NAME[c]) for c in HK5_CLFS]),
    dict(id="k", kind="radio", label="k-NN 的 k", value="5", inline=True,
         enabled=lambda v: v["clf"] == "KNN", options=[(i, i) for i in (1, 3, 5, 7, 9)]),
]
# 上排沿用老師模板的名稱和順序（Edit-HK5、SAVE 是改作業檔本身用的，這裡是給人看的成品，沒有放）
ACTIONS = [
    dict(id="doc1", label="Doc1 影片", tip="PCA 的教學影片"),
    dict(id="doc2", label="Doc2 文章", tip="PCA 的教學文章"),
    dict(id="report", label="產生 HTML 報告", tip="產生 HTML 報告"),
    dict(id="doc4", label="Doc4 影片", tip="Jaccard 相似度的教學影片"),
    dict(id="run", label="▶ 執行", main=True, tip="執行目前選的 case"),
    dict(id="mknote", label="作業說明", tip="看報告的原始內容"),
    dict(id="space", label="開啟存檔資料夾", tip="開啟已存的檔案"),
    dict(id="compare", label="比較全部"),
    dict(id="stability", label="穩定性實驗"),
    dict(id="save", label="存結果"),
]
TOP = ["mknote", "space", "report", "run", "case"]   # 影片、論文只放在「參考資料」分頁
ON_CHANGE = "view"   # 點左邊任何一個選項就重算（跟原本一樣）
HINT = """選好 case，按上排的「▶ 執行」。
- case-1：模板原本的鳶尾花 PCA + K-means
- case-2：模板原本的葡萄酒 PCA + K-means
- case-3：本次作業（PCA / RSF 分類鳶尾花）
「產生 HTML 報告」產生報告，「作業說明」看文字說明，「開啟存檔資料夾」開啟已存的檔案
教學影片與論文在「參考資料」分頁"""
NOTE = """【操作】
1. 上排選 case，按「▶ 執行」。
2. case-3：左邊點「特徵、維度、分類器、k」，右邊的圖和數字會立刻重算。
3. 「比較全部」：8 種特徵組合 x 4 個分類器。
4. 「穩定性實驗」：換 10 種分組，看目前分類器的平均與標準差。
5. 「存結果」：存 3 個 CSV 和 1 張 PNG 到 HK5Space；「開啟存檔資料夾」列出裡面的檔，按檔名打開。
6. 「產生 HTML 報告」：產生 HK5Space/HK5.html 並用瀏覽器打開（約數秒）。教學影片與論文在「參考資料」分頁。
7. case-1、case-2 是模板原本的示範：全部資料做 PCA 2 維再用 K-means 分群。

【做法】
PCA：標準化後算共變異數矩陣的特徵向量，取前幾個方向投影。
RSF：用 Fisher score 挑出最能分開三種花的原始特徵。
兩者都只用訓練資料計算，用分層 5-fold 評估，指標以 macro Jaccard 為主。
"""


def HK5_current(v):
    method = v["method"]
    m = 4 if method == "ALL" else int(v["m"])
    return method, m, v["clf"], int(v["k"])


def HK5_result_text(r, method, m, clf, k):
    name = HK5_CLF_NAME[clf] + (' (k=%d)' % k if clf == 'KNN' else '')
    lines = ['特徵 %s    分類器 %s    分層 5-fold' % (HK5_set_name(method, m), name)]
    if method == 'PCA':
        lines.append('PCA：每一折用訓練資料算主成分，取前 %d 個' % m)
    if method == 'RSF':
        count = collections.Counter(tuple(sorted(u)) for u in r['used'])
        lines.append('RSF 挑到：' + '；'.join('%s（%d 折）' % ('+'.join(HK5_FEATS[j] for j in s), n)
                                             for s, n in count.most_common()))
    lines.append('accuracy %.3f    macro Jaccard %.3f    分錯 %d / 150'
                 % (r['acc'], r['mJ'], int(round(150 * (1 - r['acc'])))))
    lines.append('')
    lines.append('%-11s %9s %7s %7s %8s' % ('class', 'precision', 'recall', 'F1', 'Jaccard'))
    for c in range(3):
        lines.append('%-11s %9.3f %7.3f %7.3f %8.3f' % (HK5_NAMES[c], r['precision'][c], r['recall'][c],
                                                        r['f1'][c], r['jaccard'][c]))
    return '\n'.join(lines)


def run(v, out):
    out.side(v["case"] == "case-3")             # case-3 才有左邊的選項
    if v["case"] != "case-3":
        return HK5_demo(v["case"], out)
    view(v, out)


def view(v, out):
    X, y = HK5_load_iris()
    method, m, clf, k = HK5_current(v)
    r = HK5_evaluate(X, y, method, m, clf, k)
    HK5_fig_result(out.figure(), X, y, r, method)
    out.text(HK5_result_text(r, method, m, clf, k))


def compare(v, out):
    X, y = HK5_load_iris()
    k = int(v["k"])
    res = HK5_compare(X, y, k)
    J = np.array([[res[s, c]['mJ'] for c in HK5_CLFS] for s in HK5_SETS])
    HK5_fig_dots(out.figure(), HK5_CLFS, J, '全部比較（分層 5-fold）')
    lines = ['macro Jaccard（NC=最近質心, GNB=單純貝氏, k=%d）' % k,
             '%-6s %7s %7s %7s %7s' % ('', 'NC', 'kNN', 'GNB', 'KMeans')]
    for s, row in zip(HK5_SETS, J):
        lines.append('%-6s ' % HK5_set_name(*s) + ' '.join('%7.3f' % x for x in row))
    lines.append('點左邊任一個選項可回到單一結果')
    out.text('\n'.join(lines))


def stability(v, out):
    X, y = HK5_load_iris()
    clf, k = v["clf"], int(v["k"])
    res = np.array(HK5_stability(X, y, clf, k))
    title = '換 10 種分組的平均 ± 標準差（%s）' % HK5_CLF_NAME[clf]
    HK5_fig_dots(out.figure(), [clf], res[:, :1], title, res[:, 1:])
    lines = [title, '%-6s %7s %7s' % ('', 'mean', 'std')]
    for s, (mean, std) in zip(HK5_SETS, res):
        lines.append('%-6s %7.3f %7.3f' % (HK5_set_name(*s), mean, std))
    out.text('\n'.join(lines))


def save(v, out):
    X, y = HK5_load_iris()
    method, m, clf, k = HK5_current(v)
    r = HK5_evaluate(X, y, method, m, clf, k)
    d = out.space
    with open(d / 'HK5_predictions.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['id'] + HK5_FEATS_EN + ['true', 'predicted', 'correct', 'test_fold'])
        for i in range(150):
            w.writerow([i + 1] + X[i].tolist() + [HK5_NAMES[y[i]], HK5_NAMES[r['pred'][i]],
                                                  int(y[i] == r['pred'][i]), int(r['fold'][i]) + 1])
    with open(d / 'HK5_metrics.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['features', HK5_set_name(method, m), 'classifier', clf, 'k', k if clf == 'KNN' else ''])
        w.writerow(['class', 'precision', 'recall', 'F1', 'Jaccard'])
        keys = ['precision', 'recall', 'f1', 'jaccard']
        for c in range(3):
            w.writerow([HK5_NAMES[c]] + ['%.4f' % r[key][c] for key in keys])
        w.writerow(['macro'] + ['%.4f' % r[key].mean() for key in keys])
        w.writerow(['accuracy', '%.4f' % r['acc']])
        w.writerow([])
        w.writerow(['true \\ predicted'] + HK5_NAMES)
        for c in range(3):
            w.writerow([HK5_NAMES[c]] + r['cm'][c].tolist())
    with open(d / 'HK5_compare.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['features', 'classifier', 'accuracy', 'macro_jaccard'])
        for (s, c), res in HK5_compare(X, y, k).items():
            w.writerow([HK5_set_name(*s), c, '%.4f' % res['acc'], '%.4f' % res['mJ']])
    fig = Figure(figsize=(9, 4), dpi=150, layout='tight')
    HK5_fig_result(fig, X, y, r, method)
    fig.savefig(d / 'HK5_result.png')
    HK5_fig_result(out.figure(), X, y, r, method)
    out.text('已存到 HK5Space（目前設定 %s + %s）：\n  HK5_predictions.csv  150 筆的預測\n'
             '  HK5_metrics.csv      指標與混淆矩陣\n  HK5_compare.csv      全部組合的比較\n'
             '  HK5_result.png       結果圖\n\n按上排的 Space 可以打開。' % (HK5_set_name(method, m), HK5_CLF_NAME[clf]))


def report(v, out):
    text = Path(__file__).read_text(encoding='utf-8')
    page = HK5_REPORT.strip() + '\n'
    for key, value in HK5_report_values(text).items():
        page = page.replace('@@' + key + '@@', value)
    file = out.space / 'HK5.html'
    file.write_text(page, encoding='utf-8')
    out.open(file)
    out.status('已產生 HK5Space/HK5.html 並交給瀏覽器打開')
    out.keep()


def space(v, out):
    files = sorted(f.name for f in out.space.iterdir() if f.is_file() and not f.name.startswith('.'))
    out.side(False)
    if not files:
        out.text('HK5Space 還沒有檔案。先按「存結果」或 Doc3。')
        return
    out.text('HK5Space 裡的檔案，按檔名打開：')
    out.files(files)


def mknote(v, out):
    out.side(False)
    out.text(HK5_REPORT.strip())                # 原本的 mkNOTE：報告（Doc3）的原始內容


def doc1(v, out):
    HK5_browse('doc1', out)


def doc2(v, out):
    HK5_browse('doc2', out)


def doc4(v, out):
    HK5_browse('doc4', out)


def HK5_browse(name, out):
    out.browse(DOC[name])
    out.status('已交給瀏覽器打開 ' + DOC[name])
    out.keep()


def HK5_demo(case, out):
    # 模板原本的 case-1 / case-2：全部資料做 PCA 2 維再用 K-means 分群（沒有訓練/測試之分）
    if case == 'case-1':
        X, y = HK5_load_iris()
        names, title = HK5_NAMES, '鳶尾花'
    else:
        if not HK5_HAS_SKLEARN:
            out.text('葡萄酒資料要用 scikit-learn，這台電腦的 Python 還沒有。\n要看 case-2，在終端機輸入：python3 -m pip install scikit-learn')
            return
        from sklearn.datasets import load_wine
        wine = load_wine()
        X, y = wine.data, wine.target
        names, title = ['wine_0', 'wine_1', 'wine_2'], '葡萄酒'
    Z = HK5_standardize(X, X)[0]
    vals, vecs = HK5_pca(Z)
    P = Z @ vecs[:, :2]
    C = HK5_kmeans(P)
    group = HK5_dist2(P, C).argmin(1)
    pred = HK5_name_groups(group, y)[group]
    r = HK5_metrics(y, pred)
    a1, a2 = out.figure().subplots(1, 2)
    HK5_scatter(a1, P, pred, names, title + '：K-means 分群')
    HK5_scatter(a2, P, y, names, title + '：真實類別')
    for a in (a1, a2):
        a.set_xlabel('PC1', fontsize=8)
        a.set_ylabel('PC2', fontsize=8)
        a.legend(fontsize=7)
    out.text('PC1、PC2 保留的變異比例：%.1f%% + %.1f%%\naccuracy %.3f    macro Jaccard %.3f\n'
             '每一類的 Jaccard：%s' % (100 * vals[0] / vals.sum(), 100 * vals[1] / vals.sum(), r['acc'], r['mJ'],
                                   ', '.join('%s %.3f' % (n, x) for n, x in zip(names, r['jaccard']))))


# ---------------- 4. 報告（Doc3） ----------------
def HK5_img(fig):
    # 圖直接編碼放進 HTML，報告只有一個檔案、不需要網路
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=120, bbox_inches='tight')
    return '<img src="data:image/png;base64,%s">' % base64.b64encode(buf.getvalue()).decode()


def HK5_formula(tex):
    fig = Figure(figsize=(0.1, 0.1))
    fig.text(0, 0, '$' + tex + '$', fontsize=12)
    return HK5_img(fig)


def HK5_table(head, rows):
    top = '<tr>' + ''.join('<th>%s</th>' % c for c in head) + '</tr>'
    body = ''.join('<tr>' + ''.join('<td>%s</td>' % c for c in row) + '</tr>' for row in rows)
    return '<div class="wide"><table>' + top + body + '</table></div>'


def HK5_source(text, name):
    # 從本檔案抄出一個函式的原始碼，放進報告
    lines = text[text.index('\ndef ' + name + '(') + 1:].split('\n')
    out = [lines[0]]
    for line in lines[1:]:
        if line and not line[0].isspace():
            break
        out.append(line)
    return '\n'.join(out).rstrip()


def HK5_sklearn_rows(X, y):
    from sklearn.decomposition import PCA
    from sklearn.neighbors import NearestCentroid, KNeighborsClassifier
    from sklearn.naive_bayes import GaussianNB
    from sklearn.cluster import KMeans
    from sklearn.metrics import jaccard_score
    Z = HK5_standardize(X, X)[0]
    diff = np.max(np.abs(HK5_pca(Z)[0] - PCA().fit(Z).explained_variance_))
    rows = [['PCA 特徵值（最大差距）', '%.1e' % diff]]
    fold = HK5_folds(y)
    models = {'NC': NearestCentroid(), 'KNN': KNeighborsClassifier(5), 'GNB': GaussianNB(),
              'KMEANS': KMeans(n_clusters=3, n_init=10, random_state=0)}
    for clf, model in models.items():
        ref = np.zeros(150, int)
        for i in range(5):
            train, test = fold != i, fold == i
            Ztr, Zte = HK5_standardize(X[train], X[test])
            if clf == 'KMEANS':
                names = HK5_name_groups(model.fit_predict(Ztr), y[train])
                ref[test] = names[model.predict(Zte)]
            else:
                ref[test] = model.fit(Ztr, y[train]).predict(Zte)
        mine = HK5_evaluate(X, y, 'ALL', 4, clf)
        rows.append(['%s 預測相同筆數' % HK5_CLF_NAME[clf], '%d / 150' % np.sum(ref == mine['pred'])])
    gap = abs(mine['mJ'] - jaccard_score(y, mine['pred'], average='macro'))
    rows.append(['macro Jaccard 計算（差距）', '%.1e' % gap])
    return rows


def HK5_report_tables(v, X, y):
    v['CLASS_TABLE'] = HK5_table(['品種', '筆數'] + ['%s 平均' % f for f in HK5_FEATS],
                                 [[HK5_NAMES[c], int(np.sum(y == c))] + ['%.2f' % m for m in X[y == c].mean(0)]
                                  for c in range(3)])
    v['F_STD'] = HK5_formula(r'z_{ij}=\frac{x_{ij}-\mu_j}{\sigma_j}')
    v['F_PCA'] = HK5_formula(r'C=\frac{1}{n-1}Z^{T}Z,\quad Cv_k=\lambda_k v_k,\quad t_k=Zv_k')
    v['F_SVD'] = HK5_formula(r'Z=U\Sigma V^{T},\quad \lambda_k=\frac{s_k^2}{n-1}')
    v['F_FISHER'] = HK5_formula(r'F_j=\frac{\sum_c n_c(\mu_{cj}-\mu_j)^2}{\sum_c n_c\,\sigma_{cj}^2}')
    v['F_SCORE'] = HK5_formula(r'precision=\frac{TP}{TP+FP},\quad recall=\frac{TP}{TP+FN},\quad '
                               r'F1=\frac{2TP}{2TP+FP+FN}')
    v['F_JACCARD'] = HK5_formula(r'J_c=\frac{TP_c}{TP_c+FP_c+FN_c},\quad J_{macro}=\frac{J_0+J_1+J_2}{3}')


def HK5_report_pca(v, X, y):
    # PCA
    Z = HK5_standardize(X, X)[0]
    vals, vecs = HK5_pca(Z)
    ratio = vals / vals.sum()
    v['EIG_TABLE'] = HK5_table(['主成分', '特徵值', '變異比例', '累積'] + HK5_FEATS,
                               [['PC%d' % (i + 1), '%.3f' % vals[i], '%.2f%%' % (100 * ratio[i]),
                                 '%.2f%%' % (100 * ratio[:i + 1].sum())] + ['%.3f' % a for a in vecs[:, i]]
                                for i in range(4)])
    v['SVD_GAP'] = '%.1e' % np.max(np.abs(vals - HK5_pca_svd(Z)))
    fig = Figure(figsize=(8, 3.2), layout='tight')
    a1, a2 = fig.subplots(1, 2, gridspec_kw={'width_ratios': [1, 1.4]})
    a1.bar(['PC1', 'PC2', 'PC3', 'PC4'], 100 * ratio, color=HK5_COLORS[0], width=0.6)
    a1.set_title('各主成分保留的變異 (%)', fontsize=10)
    HK5_scatter(a2, Z @ vecs[:, :2], y, HK5_NAMES, '投影到 PC1、PC2')
    a2.set_xlabel('PC1')
    a2.set_ylabel('PC2')
    a2.legend(fontsize=8)
    v['FIG_PCA'] = HK5_img(fig)


def HK5_report_compare(v, X, y):
    # RSF
    fisher = HK5_fisher(X, y)
    order = np.argsort(-fisher)
    v['FISHER_TABLE'] = HK5_table(['名次', '特徵', 'Fisher score'],
                                  [[i + 1, HK5_FEATS[j], '%.2f' % fisher[j]] for i, j in enumerate(order)])

    # 全部比較
    res = HK5_compare(X, y)
    clf_head = ['特徵'] + [HK5_CLF_NAME[c] for c in HK5_CLFS]
    v['COMPARE_TABLE'] = HK5_table(clf_head, [[HK5_set_name(*s)] + ['%.3f（%.3f）' % (res[s, c]['mJ'], res[s, c]['acc'])
                                                                    for c in HK5_CLFS] for s in HK5_SETS])
    J = np.array([[res[s, c]['mJ'] for c in HK5_CLFS] for s in HK5_SETS])
    fig = Figure(figsize=(8, 3.6), layout='tight')
    HK5_fig_dots(fig, HK5_CLFS, J, '分層 5-fold')
    v['FIG_COMPARE'] = HK5_img(fig)
    top = max(r['mJ'] for r in res.values())
    winners = [key for key in res if np.isclose(res[key]['mJ'], top)]
    best_set, best_clf = winners[0]
    best = res[winners[0]]
    v['BEST_NAME'] = '%s + %s' % (HK5_set_name(*best_set), HK5_CLF_NAME[best_clf])
    v['BEST_TABLE'] = HK5_table(['品種', 'precision', 'recall', 'F1', 'Jaccard'],
                                [[HK5_NAMES[c]] + ['%.3f' % best[key][c] for key in ('precision', 'recall', 'f1', 'jaccard')]
                                 for c in range(3)])
    fig = Figure(figsize=(8, 3.4), layout='tight')
    HK5_fig_result(fig, X, y, best, best_set[0])
    v['FIG_BEST'] = HK5_img(fig)
    return fisher, order, res, clf_head, winners, best


def HK5_report_stability(v, X, y, clf_head):
    # 穩定性：10 種分組
    stab = {c: HK5_stability(X, y, c) for c in HK5_CLFS}
    v['STAB_TABLE'] = HK5_table(clf_head, [[HK5_set_name(*s)] + ['%.3f ± %.3f' % stab[c][i] for c in HK5_CLFS]
                                           for i, s in enumerate(HK5_SETS)])

    # 15 種特徵組合
    subsets = HK5_subsets(X, y, 'KNN')
    v['SUBSET_TABLE'] = HK5_table(['名次', '特徵組合', 'macro Jaccard', 'accuracy'],
                                  [[i + 1, ' + '.join(HK5_FEATS[j] for j in s), '%.3f' % mj, '%.3f' % acc]
                                   for i, (s, mj, acc) in enumerate(subsets)])
    return stab, subsets


def HK5_report_sklearn(v, X, y):
    # scikit-learn 對照
    v['SKLEARN'] = '<p>沒有安裝 scikit-learn，略過對照。</p>'
    if HK5_HAS_SKLEARN:
        try:
            v['SKLEARN'] = HK5_table(['項目', '結果'], HK5_sklearn_rows(X, y))
        except Exception as e:
            v['SKLEARN'] = '<p>對照時發生錯誤：%s</p>' % HK5_escape(str(e))


def HK5_report_conclusion(v, stab, subsets, res, fisher, order, winners, best):
    # 結論：數字都從上面的計算帶入
    wins = collections.Counter()
    for c in HK5_CLFS:
        for m in (1, 2, 3):
            p = stab[c][HK5_SETS.index(('PCA', m))][0]
            q = stab[c][HK5_SETS.index(('RSF', m))][0]
            wins['RSF' if q > p + 1e-9 else 'PCA' if p > q + 1e-9 else '平手'] += 1
    pairs = [s for s, mj, acc in subsets if len(s) == 2]
    chosen = tuple(sorted(int(j) for j in order[:2]))
    points = [
        '單次 5-fold 最高的是 <b>%s</b>，macro Jaccard %.3f、accuracy %.3f%s。'
        % (v['BEST_NAME'], best['mJ'], best['acc'],
           '' if len(winners) == 1 else '（共有 %d 個組合同分）' % len(winners)),
        '降到 2 維、用 k-NN：PCA2 是 %.3f，RSF2 是 %.3f。'
        % (res[('PCA', 2), 'KNN']['mJ'], res[('RSF', 2), 'KNN']['mJ']),
        '同樣維度（1～3）配 4 個分類器共 12 組，看 10 種分組的平均：RSF 較高 %d 組、PCA 較高 %d 組、平手 %d 組。'
        % (wins['RSF'], wins['PCA'], wins['平手']),
        'Fisher score 最高的是%s（%.2f）和%s（%.2f），最低的是%s（%.2f）。'
        % (HK5_FEATS[order[0]], fisher[order[0]], HK5_FEATS[order[1]], fisher[order[1]],
           HK5_FEATS[order[3]], fisher[order[3]]),
        'k-NN 試過 15 種組合，Fisher 挑的前兩個特徵在 6 種「兩個特徵」組合裡排第 %d。' % (pairs.index(chosen) + 1),
        'PCA 不看類別，保留的是資料變化最大的方向；RSF 用類別資訊挑原始特徵，挑完仍然是看得懂的公分數值。']
    v['CONCLUSION'] = '<ul>' + ''.join('<li>%s</li>' % p for p in points) + '</ul>'


def HK5_report_values(text):
    X, y = HK5_load_iris()
    v = {}
    HK5_report_tables(v, X, y)
    HK5_report_pca(v, X, y)
    fisher, order, res, clf_head, winners, best = HK5_report_compare(v, X, y)
    stab, subsets = HK5_report_stability(v, X, y, clf_head)
    HK5_report_sklearn(v, X, y)
    HK5_report_conclusion(v, stab, subsets, res, fisher, order, winners, best)

    v['CODE'] = HK5_escape('\n\n\n'.join(HK5_source(text, n) for n in
                                         ('HK5_standardize', 'HK5_pca', 'HK5_fisher', 'HK5_evaluate', 'HK5_metrics')))
    return v


# 報告的版型；兩個 @ 夾住的名稱是產生報告時自動填入的內容
HK5_REPORT = r"""
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>作業 5：用 PCA 與 RSF 分類鳶尾花</title>
<style>
body{max-width:780px;margin:20px auto;padding:0 16px;font-family:sans-serif;line-height:1.7;color:#111;background:#fff}
table{border-collapse:collapse;margin:8px 0;font-size:14px}
th,td{border:1px solid #999;padding:3px 8px;text-align:left;white-space:nowrap}
.wide{overflow-x:auto}
.text td{white-space:normal}
img{max-width:100%;height:auto}
pre{background:#f4f4f4;padding:10px;overflow-x:auto;font-size:12px;line-height:1.5}
</style>
</head>
<body>
<h1>作業 5：用 PCA 與 RSF 分類鳶尾花</h1>

<h2>1. 目的</h2>
<p>鳶尾花有 4 個測量值。本次作業比較兩種「減少特徵」的方法：PCA（把 4 個特徵組合成新的軸）和
RSF（reduced feature set，從 4 個裡挑幾個出來），再用分類器辨認品種，以 Jaccard index 等指標說明好壞。</p>

<h2>2. 資料</h2>
<p>150 筆，三個品種各 50 筆，數值直接寫在 HK5.txt 裡，與 scikit-learn 的 load_iris() 相同。
UCI 網站上的 iris.data 有兩筆和 Fisher 原始論文不同，這裡用的是修正後的值：
第 35 筆花瓣寬為 0.2（UCI 檔是 0.1）；第 38 筆為 4.9, 3.6, 1.4, 0.1（UCI 檔是 4.9, 3.1, 1.5, 0.1）。</p>
@@CLASS_TABLE@@

<h2>3. 整個流程</h2>
<ol>
<li>把 150 筆分成 5 份，每份三個品種各 10 筆（分層 5-fold，亂數種子 42）。</li>
<li>每次拿 4 份（120 筆）訓練、1 份（30 筆）測試。</li>
<li>用訓練資料算平均與標準差，把訓練和測試資料標準化。</li>
<li>用訓練資料做 PCA，或算 Fisher score 挑特徵。</li>
<li>用訓練資料訓練分類器，預測測試資料。</li>
<li>5 次做完後，150 筆都剛好被預測一次，合起來算混淆矩陣與各項指標。</li>
</ol>
<p>第 3、4 步只看訓練資料，是為了避免測試資料的資訊提早洩漏，讓分數虛高。</p>

<h2>4. 標準化與 PCA</h2>
<p>4 個特徵的範圍不同，先標準化成平均 0、標準差 1：</p>
<p>@@F_STD@@</p>
<p>PCA 求共變異數矩陣的特徵值與特徵向量。特徵值越大，代表資料沿那個方向的變化越大：</p>
<p>@@F_PCA@@</p>
<p>用奇異值分解（SVD）可以得到同樣的結果：</p>
<p>@@F_SVD@@</p>
<p>兩種算法的特徵值最大差距：@@SVD_GAP@@。下表右邊四欄是每個主成分由原始特徵組合的係數（用全部資料算，只用來說明）。</p>
@@EIG_TABLE@@
<p>@@FIG_PCA@@</p>

<h2>5. RSF：用 Fisher score 挑特徵</h2>
<p>分子是三個品種平均值彼此差多遠，分母是同一品種內部有多分散，比值越大越容易分開：</p>
<p>@@F_FISHER@@</p>
@@FISHER_TABLE@@
<p>上表用全部資料算，只用來說明；分類時每一折只用訓練資料重新計算。</p>

<h2>6. 分類器</h2>
<ul>
<li><b>最近質心</b>：算每一類的平均點，新資料歸給最近的那一類。</li>
<li><b>k-NN</b>：找最近的 k 筆訓練資料投票，本報告 k=5。</li>
<li><b>單純貝氏（高斯）</b>：假設每一類的每個特徵是常態分布且互相獨立，取機率最大的類別。</li>
<li><b>K-means</b>：分群時不看品種，分成 3 群後再用訓練資料決定每一群叫什麼。</li>
</ul>

<h2>7. 評估指標</h2>
<p>對每個品種，TP 是猜對的筆數、FP 是別種被猜成它、FN 是它被猜成別種。accuracy 是全部猜對的比例。</p>
<p>@@F_SCORE@@</p>
<p>@@F_JACCARD@@</p>

<h2>8. 結果</h2>
<p>每格是 macro Jaccard（括號內為 accuracy）。ALL4 是全部 4 個特徵，PCA2 是 PCA 降到 2 維，RSF2 是挑 2 個特徵。</p>
@@COMPARE_TABLE@@
<p>@@FIG_COMPARE@@</p>
<h3>分數最高的組合：@@BEST_NAME@@</h3>
@@BEST_TABLE@@
<p>@@FIG_BEST@@</p>

<h2>9. 實驗一：換 10 種分組</h2>
<p>只做一次分組，結果可能剛好偏高或偏低。這裡用種子 0～9 重做，列出 macro Jaccard 的平均 ± 標準差。</p>
@@STAB_TABLE@@

<h2>10. 實驗二：15 種特徵組合全部試</h2>
<p>用 k-NN 檢查 Fisher score 挑得好不好。這張表是看過全部分數後排的名次，只能當參考，不能拿第一名當作新的準確率。</p>
@@SUBSET_TABLE@@

<h2>11. 和 scikit-learn 對照</h2>
<p>用同樣的分組，檢查自己寫的程式和現成套件是否一致（K-means 起點是隨機的，可能有少數幾筆不同）。</p>
@@SKLEARN@@

<h2>12. 結論</h2>
@@CONCLUSION@@

<h2>13. 限制</h2>
<ul>
<li>只有 150 筆，1 筆就是 0.67%，相差一兩個百分點的方法不能斷定誰比較好。</li>
<li>只用了鳶尾花資料，結論不一定適用在其他資料。</li>
<li>k-NN 的 k 固定用 5，沒有另外挑選最佳值。</li>
</ul>

<h2>14. 操作方式與評分項目</h2>
<table class="text">
<tr><th>評分項目</th><th>怎麼看</th></tr>
<tr><td>PCA、RSF 與分類（30%）</td><td>RUN，點左邊的特徵與分類器；比較全部</td></tr>
<tr><td>GUI 改進（20%）</td><td>單選鈕點了就重算，圖和指標同一頁</td></tr>
<tr><td>成果存到 HK5Space（20%）</td><td>存結果，再按 Space</td></tr>
<tr><td>說明流程（20%）</td><td>Doc3（本報告）、mkNOTE</td></tr>
<tr><td>其他方法與實驗（20%）</td><td>單純貝氏、穩定性實驗、15 種組合、SVD 與套件對照</td></tr>
</table>

<h2>15. 相對模板改了什麼</h2>
<ul>
<li>新增 case-3（模板只有選項沒有內容）；case-1、case-2 加上 accuracy 和 Jaccard，不再使用 pandas。</li>
<li>缺套件時自動安裝；資料內嵌，主功能不需要 scikit-learn。</li>
<li>圖直接放在視窗裡，切換功能時不會殘留舊畫面。</li>
<li>修正 Doc3 在主程式中找不到 HK5HOMEDIR、Space 在沒有資料夾時出錯、按鈕只能用 Google Chrome 開啟等問題。</li>
<li>SAVE 保留反斜線，重複按不會讓檔案一直變長。</li>
<li>Doc2 在沒有 PDF 檔時改開論文網頁；單獨執行時的視窗標題改成 HOMEWORK5。</li>
</ul>

<h2>16. 程式重點</h2>
<pre>@@CODE@@</pre>
</body>
</html>
"""
