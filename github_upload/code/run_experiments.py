# -*- coding: utf-8 -*-
"""WBC 良恶性诊断实验：LogisticRegression / kNN / MLP（纯 NumPy 实现）
5 个随机种子 x 分层 70/30 划分；缺失值训练集中位数填补；标准化仅用训练集统计量。
输出 results.json 供报告引用。"""
import json, sys, os, numpy as np

sys.stdout.reconfigure(encoding='utf-8')
rng_global = np.random.default_rng(20261220)

# ---------------- 数据加载 ----------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'wbc_raw.csv')
OUT_JSON = os.path.join(ROOT, 'results', 'results.json')
raw = np.genfromtxt(DATA, delimiter=',', dtype=str)
vals = np.empty((raw.shape[0], 9))
for j in range(9):
    col = raw[:, j].astype(object)
    vals[:, j] = [np.nan if v == '?' else float(v) for v in col]
X = vals
y = (raw[:, 9].astype(float) == 4).astype(float)  # 1=恶性, 0=良性
N, D = X.shape
print('N=%d D=%d malignant=%d benign=%d' % (N, D, int(y.sum()), int((1 - y).sum())))

def stratified_split(y, seed, test_ratio=0.3):
    rng = np.random.default_rng(seed)
    tr, te = [], []
    for c in (0, 1):
        idx = np.where(y == c)[0]
        rng.shuffle(idx)
        n_te = int(round(len(idx) * test_ratio))
        te.extend(idx[:n_te]); tr.extend(idx[n_te:])
    return np.sort(np.array(tr)), np.sort(np.array(te))

def fit_median(Xtr):
    return np.nanmedian(Xtr, axis=0)

def standardize(Xtr, Xte):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-12
    return (Xtr - mu) / sd, (Xte - mu) / sd

def metrics(y_true, y_score, thr=0.5):
    yhat = (y_score >= thr).astype(float)
    acc = float((yhat == y_true).mean())
    tp = float(((yhat == 1) & (y_true == 1)).sum())
    fp = float(((yhat == 1) & (y_true == 0)).sum())
    fn = float(((yhat == 0) & (y_true == 1)).sum())
    tn = float(((yhat == 0) & (y_true == 0)).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    # AUC via rank statistic (Mann-Whitney U)
    order = np.argsort(y_score)
    ranks = np.empty_like(order, dtype=float); ranks[order] = np.arange(1, len(y_score) + 1)
    # 平均秩处理并列
    ys = y_score[y_true == 1]; ns = y_score[y_true == 0]
    allv = np.concatenate([ys, ns])
    order2 = np.argsort(allv)
    sv = allv[order2]
    r2 = np.empty(len(allv)); i = 0
    while i < len(sv):
        j = i
        while j + 1 < len(sv) and sv[j + 1] == sv[i]:
            j += 1
        r2[order2[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    n1, n0 = len(ys), len(ns)
    auc = (r2[:n1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
    return dict(acc=acc, precision=float(prec), recall=float(rec), f1=float(f1), auc=float(auc),
                cm=[[int(tn), int(fp)], [int(fn), int(tp)]])

# ---------------- 模型 ----------------
def train_logreg(Xtr, ytr, lr=0.1, l2=1e-2, epochs=3000):
    n, d = Xtr.shape
    w = np.zeros(d); b = 0.0
    for _ in range(epochs):
        z = Xtr @ w + b
        p = 1 / (1 + np.exp(-z))
        gw = Xtr.T @ (p - ytr) / n + l2 * w
        gb = (p - ytr).mean()
        w -= lr * gw; b -= lr * gb
    return w, b

def logreg_predict(model, X):
    w, b = model
    return 1 / (1 + np.exp(-(X @ w + b)))

def train_knn(Xtr, ytr):
    return Xtr, ytr

def knn_predict(model, X, k=5):
    Xtr, ytr = model
    d2 = ((X[:, None, :] - Xtr[None, :, :]) ** 2).sum(-1)
    idx = np.argsort(d2, axis=1)[:, :k]
    return (ytr[idx].mean(axis=1))

def init_mlp(d, h, rng):
    W1 = rng.normal(0, np.sqrt(2.0 / d), (d, h)); b1 = np.zeros(h)
    W2 = rng.normal(0, np.sqrt(2.0 / h), (h, 1)); b2 = np.zeros(1)
    return [W1, b1, W2, b2]

def mlp_forward(params, X):
    W1, b1, W2, b2 = params
    z1 = X @ W1 + b1; a1 = np.maximum(z1, 0)
    z2 = a1 @ W2 + b2
    return z1, a1, z2

def bce_loss(p, y):
    eps = 1e-12
    return -np.mean(y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps))

def train_mlp(Xtr, ytr, hidden=16, lr=0.01, l2=1e-4, batch=32, max_epochs=300, seed=0, patience=30):
    rng = np.random.default_rng(seed)
    params = init_mlp(Xtr.shape[1], hidden, rng)
    m = [np.zeros_like(p) for p in params]; v = [np.zeros_like(p) for p in params]
    b1t, b2t, eps = 0.9, 0.999, 1e-8
    t = 0
    losses = []
    best_loss, since_best = np.inf, 0
    n = len(Xtr)
    for ep in range(max_epochs):
        order = rng.permutation(n)
        ep_loss = 0.0
        for s in range(0, n, batch):
            i = order[s:s + batch]
            xb, yb = Xtr[i], ytr[i].reshape(-1, 1)
            z1, a1, z2 = mlp_forward(params, xb)
            p = 1 / (1 + np.exp(-z2))
            ep_loss += bce_loss(p, yb) * len(i) / n
            # 反向
            dz2 = (p - yb) / len(i)
            gW2 = a1.T @ dz2 + l2 * params[2]; gb2 = dz2.sum(0)
            da1 = dz2 @ params[2].T
            dz1 = da1 * (z1 > 0)
            gW1 = Xtr[i].T @ dz1 + l2 * params[0]; gb1 = dz1.sum(0)
            grads = [gW1, gb1, gW2, gb2]
            t += 1
            for j in range(4):
                m[j] = b1t * m[j] + (1 - b1t) * grads[j]
                v[j] = b2t * v[j] + (1 - b2t) * grads[j] ** 2
                mh = m[j] / (1 - b1t ** t); vh = v[j] / (1 - b2t ** t)
                params[j] -= lr * mh / (np.sqrt(vh) + eps)
        losses.append(float(ep_loss))
        if ep_loss < best_loss - 1e-6:
            best_loss, since_best = ep_loss, 0
        else:
            since_best += 1
            if since_best >= patience:
                break
    return params, losses

def mlp_predict(params, X):
    _, _, z2 = mlp_forward(params, X)
    return 1 / (1 + np.exp(-z2)).ravel()

# ---------------- 主实验：5 种子 x 三模型 ----------------
SEEDS = [0, 1, 2, 3, 4]
results = {m: [] for m in ('logreg', 'knn', 'mlp')}
roc_seed0 = {}
loss_curve = None
cm_mlp_seed0 = None

for seed in SEEDS:
    tr, te = stratified_split(y, seed)
    med = fit_median(X[tr])
    Xall = np.where(np.isnan(X), med[None, :], X)
    Xtr_raw, Xte_raw = Xall[tr], Xall[te]
    Xtr, Xte = standardize(Xtr_raw, Xte_raw)

    m1 = train_logreg(Xtr, y[tr])
    p1 = logreg_predict(m1, Xte)
    m2 = train_knn(Xtr, y[tr])
    p2 = knn_predict(m2, Xte, k=5)
    params, losses = train_mlp(Xtr, y[tr], seed=seed)
    p3 = mlp_predict(params, Xte)

    results['logreg'].append(metrics(y[te], p1))
    results['knn'].append(metrics(y[te], p2))
    results['mlp'].append(metrics(y[te], p3))

    if seed == 0:
        roc_seed0 = {'y_true': y[te].tolist(),
                     'logreg': p1.tolist(), 'knn': p2.tolist(), 'mlp': p3.tolist()}
        loss_curve = losses
        cm_mlp_seed0 = results['mlp'][-1]['cm']

def summarize(rs):
    keys = ['acc', 'precision', 'recall', 'f1', 'auc']
    out = {}
    for k in keys:
        vals = np.array([r[k] for r in rs])
        out[k] = [round(float(vals.mean()), 4), round(float(vals.std(ddof=1)), 4)]
    return out

summary = {m: summarize(r) for m, r in results.items()}
print(json.dumps(summary, ensure_ascii=False, indent=1))

# ---------------- 消融 1：隐藏层宽度 ----------------
ablation_width = {}
for h in (4, 8, 16, 32):
    accs = []
    for seed in SEEDS:
        tr, te = stratified_split(y, seed)
        med = fit_median(X[tr])
        Xall = np.where(np.isnan(X), med[None, :], X)
        Xtr, Xte = standardize(Xall[tr], Xall[te])
        params, _ = train_mlp(Xtr, y[tr], hidden=h, seed=seed)
        accs.append(metrics(y[te], mlp_predict(params, Xte))['acc'])
    ablation_width[h] = [round(float(np.mean(accs)), 4), round(float(np.std(accs, ddof=1)), 4)]
print('ablation width:', ablation_width)

# ---------------- 消融 2：标准化 开/关 ----------------
ablation_std = {}
for name in ('logreg', 'mlp'):
    accs_on, accs_off = [], []
    for seed in SEEDS:
        tr, te = stratified_split(y, seed)
        med = fit_median(X[tr])
        Xall = np.where(np.isnan(X), med[None, :], X)
        Xtr_raw, Xte_raw = Xall[tr], Xall[te]
        Xtr_s, Xte_s = standardize(Xtr_raw, Xte_raw)
        if name == 'logreg':
            accs_on.append(metrics(y[te], logreg_predict(train_logreg(Xtr_s, y[tr]), Xte_s))['acc'])
            accs_off.append(metrics(y[te], logreg_predict(train_logreg(Xtr_raw, y[tr]), Xte_raw))['acc'])
        else:
            accs_on.append(metrics(y[te], mlp_predict(train_mlp(Xtr_s, y[tr], seed=seed)[0], Xte_s))['acc'])
            accs_off.append(metrics(y[te], mlp_predict(train_mlp(Xtr_raw, y[tr], seed=seed)[0], Xte_raw))['acc'])
    ablation_std[name] = {'on': [round(float(np.mean(accs_on)), 4), round(float(np.std(accs_on, ddof=1)), 4)],
                          'off': [round(float(np.mean(accs_off)), 4), round(float(np.std(accs_off, ddof=1)), 4)]}
print('ablation std:', ablation_std)

out = dict(summary=summary, ablation_width=ablation_width, ablation_std=ablation_std,
           roc_seed0=roc_seed0, loss_curve=loss_curve, cm_mlp_seed0=cm_mlp_seed0,
           n=N, n_malignant=int(y.sum()), n_benign=int((1 - y).sum()))
with open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False)
print('saved results.json')
