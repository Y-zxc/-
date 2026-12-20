# -*- coding: utf-8 -*-
"""Generate report figures with Pillow (no matplotlib in this environment)."""
import json, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, 'figs')
os.makedirs(FIG_DIR, exist_ok=True)
R = json.load(open(os.path.join(ROOT, 'results', 'results.json'), encoding='utf-8'))

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONTB = r"C:\Windows\Fonts\msyhbd.ttc"

def F(sz, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, sz)

BLUE = (46, 111, 183)
ORANGE = (224, 138, 46)
GREEN = (60, 154, 95)
GRAY = (120, 120, 120)
LGRAY = (215, 215, 215)

def roc_points(ytrue, score):
    ytrue = np.asarray(ytrue); score = np.asarray(score)
    pos = ytrue.sum(); neg = len(ytrue) - pos
    order = np.argsort(-score)
    ys = ytrue[order]; ss = score[order]
    tps = np.cumsum(ys); fps = np.cumsum(1 - ys)
    # keep points where score changes + endpoints
    idx = np.where(np.r_[np.diff(ss) != 0, True])[0]
    fpr = np.r_[0, fps[idx] / neg]; tpr = np.r_[0, tps[idx] / pos]
    return fpr, tpr

def auc_of(fpr, tpr):
    return float(np.trapezoid(tpr, fpr)) if hasattr(np, 'trapezoid') else float(np.trapz(tpr, fpr))

# ---------------- 1. ROC ----------------
def draw_roc():
    W, H = 1400, 1050
    img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
    L, Rr, T, B = 150, W - 70, 110, H - 150
    def px(f): return L + f * (Rr - L)
    def py(t): return B - t * (B - T)
    # grid + ticks
    for k in range(0, 11):
        g = k / 10
        d.line([(px(g), T), (px(g), B)], fill=LGRAY, width=1)
        d.line([(L, py(g)), (Rr, py(g))], fill=LGRAY, width=1)
    for k in range(0, 11, 2):
        g = k / 10
        d.text((px(g), B + 12), '%.1f' % g, font=F(30), fill=(40, 40, 40), anchor='mt')
        d.text((L - 14, py(g)), '%.1f' % g, font=F(30), fill=(40, 40, 40), anchor='rm')
    # axes
    d.rectangle([L, T, Rr, B], outline=(30, 30, 30), width=3)
    # diagonal
    for i in range(0, 41):
        a = i / 40; b = (i + 1) / 40
        if b <= 1.0:
            d.line([(px(a), py(a)), (px(min(b, 1)), py(min(b, 1)))], fill=(160, 160, 160), width=2)
    roc = R['roc_seed0']; yt = roc['y_true']
    labels = [('logreg', '逻辑回归'), ('knn', 'k-NN（k=5）'), ('mlp', 'MLP（9→16→1）')]
    colors = {'logreg': BLUE, 'knn': ORANGE, 'mlp': GREEN}
    entries = []
    for key, name in labels:
        fpr, tpr = roc_points(yt, roc[key])
        a = auc_of(fpr, tpr)
        pts = [(px(x), py(y)) for x, y in zip(fpr, tpr)]
        d.line(pts, fill=colors[key], width=5)
        entries.append((key, name, a))
    # title & labels
    d.text((W // 2, 42), '测试集 ROC 曲线（随机种子 0）', font=F(44, True), fill=(20, 20, 20), anchor='mm')
    d.text(((L + Rr) // 2, H - 46), '假阳性率 FPR', font=F(34), fill=(30, 30, 30), anchor='mm')
    # rotated y label via separate image
    txt = Image.new('RGBA', (400, 60), (255, 255, 255, 0))
    td = ImageDraw.Draw(txt); td.text((200, 30), '真阳性率 TPR', font=F(34), fill=(30, 30, 30), anchor='mm')
    txt = txt.rotate(90, expand=True)
    img.paste(txt, (18, (T + B) // 2 - 200), txt)
    # legend box top-left inside plot
    lx, ly = L + 40, T + 40
    boxh = 50 * len(entries) + 26
    d.rounded_rectangle([lx, ly, lx + 480, ly + boxh], radius=14, fill=(255, 255, 255), outline=(180, 180, 180), width=2)
    for i, (key, name, a) in enumerate(entries):
        yy = ly + 22 + i * 50
        d.line([(lx + 24, yy + 20), (lx + 96, yy + 20)], fill=colors[key], width=6)
        d.text((lx + 112, yy + 20), '%s  AUC=%.3f' % (name, a), font=F(30), fill=(25, 25, 25), anchor='lm')
    img.save(os.path.join(FIG_DIR, 'fig_roc.png'))
    print('saved fig_roc.png', entries)

# ---------------- 2. Loss ----------------
def draw_loss():
    W, H = 1400, 900
    img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
    L, Rr, T, B = 160, W - 70, 110, H - 140
    loss = R['loss_curve']; n = len(loss); mx = max(loss); mn = 0.0
    def px(i): return L + i / (n - 1) * (Rr - L)
    def py(v): return B - (v - mn) / (mx - mn) * (B - T)
    for k in range(0, 11):
        v = mn + (mx - mn) * k / 10
        d.line([(L, py(v)), (Rr, py(v))], fill=LGRAY, width=1)
        d.text((L - 14, py(v)), '%.2f' % v, font=F(28), fill=(40, 40, 40), anchor='rm')
    for i in range(0, n, max(1, n // 10)):
        d.line([(px(i), B), (px(i), B + 10)], fill=(30, 30, 30), width=2)
        d.text((px(i), B + 14), str(i + 1), font=F(28), fill=(40, 40, 40), anchor='mt')
    d.rectangle([L, T, Rr, B], outline=(30, 30, 30), width=3)
    pts = [(px(i), py(v)) for i, v in enumerate(loss)]
    d.line(pts, fill=BLUE, width=5)
    # annotate final
    fx, fy = px(n - 1), py(loss[-1])
    d.ellipse([fx - 9, fy - 9, fx + 9, fy + 9], fill=BLUE)
    d.text((W // 2, 42), 'MLP 训练损失曲线（随机种子 0，共 %d 轮）' % n, font=F(44, True), fill=(20, 20, 20), anchor='mm')
    d.text(((L + Rr) // 2, H - 46), '训练轮次 Epoch', font=F(34), fill=(30, 30, 30), anchor='mm')
    txt = Image.new('RGBA', (420, 60), (255, 255, 255, 0))
    td = ImageDraw.Draw(txt); td.text((210, 30), '训练损失 BCE', font=F(34), fill=(30, 30, 30), anchor='mm')
    txt = txt.rotate(90, expand=True)
    img.paste(txt, (18, (T + B) // 2 - 210), txt)
    d.text((L + 30, T + 20), '初始损失 %.3f → 最终 %.4f' % (loss[0], loss[-1]), font=F(30), fill=(60, 60, 60), anchor='la')
    img.save(os.path.join(FIG_DIR, 'fig_loss.png'))
    print('saved fig_loss.png')

# ---------------- 3. model comparison bars ----------------
def draw_compare():
    W, H = 1500, 950
    img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
    L, Rr, T, B = 150, W - 70, 110, H - 230
    s = R['summary']
    metrics = [('acc', 'Accuracy'), ('f1', 'F1'), ('auc', 'AUC')]
    models = [('logreg', '逻辑回归', BLUE), ('knn', 'k-NN', ORANGE), ('mlp', 'MLP', GREEN)]
    ymin, ymax = 0.85, 1.005
    def py(v): return B - (v - ymin) / (ymax - ymin) * (B - T)
    for k in range(0, 16):
        v = ymin + (ymax - ymin) * k / 15
        d.line([(L, py(v)), (Rr, py(v))], fill=LGRAY, width=1)
    for k in range(0, 16, 3):
        v = ymin + (ymax - ymin) * k / 15
        d.text((L - 14, py(v)), '%.2f' % v, font=F(28), fill=(40, 40, 40), anchor='rm')
    d.rectangle([L, T, Rr, B], outline=(30, 30, 30), width=3)
    gw = (Rr - L) / len(metrics)
    bw = 120
    for gi, (mk, mname) in enumerate(metrics):
        gx = L + gi * gw + gw / 2
        for mi, (mkey, mlabel, color) in enumerate(models):
            mean, sd = s[mkey][mk]
            if mk == 'auc':
                mean, sd = mean, sd
            x0 = gx + (mi - 1) * (bw + 14) - bw / 2
            x1 = x0 + bw
            top = py(mean); bot = py(ymin)
            d.rectangle([x0, top, x1, bot], fill=color)
            # error bar
            mid = (x0 + x1) / 2
            d.line([(mid, py(mean + sd)), (mid, py(mean - sd))], fill=(30, 30, 30), width=3)
            d.line([(mid - 18, py(mean + sd)), (mid + 18, py(mean + sd))], fill=(30, 30, 30), width=3)
            d.line([(mid - 18, py(mean - sd)), (mid + 18, py(mean - sd))], fill=(30, 30, 30), width=3)
            lab = '%.2f' % (mean * 100) if mk != 'auc' else '%.3f' % mean
            d.text((mid, py(mean + sd) - 12), lab, font=F(28, True), fill=(25, 25, 25), anchor='mb')
    for gi, (mk, mname) in enumerate(metrics):
        gx = L + gi * gw + gw / 2
        d.text((gx, B + 16), mname, font=F(34, True), fill=(30, 30, 30), anchor='mt')
    # legend
    lx = L + 20
    for mi, (mkey, mlabel, color) in enumerate(models):
        x0 = lx + mi * 300
        d.rectangle([x0, T - 60, x0 + 36, T - 24], fill=color)
        d.text((x0 + 48, T - 42), mlabel, font=F(30), fill=(30, 30, 30), anchor='lm')
    d.text((W // 2, 38), '三种模型在 5 次随机划分上的测试指标（均值 ± 标准差）', font=F(40, True), fill=(20, 20, 20), anchor='mm')
    d.text((W // 2, H - 60), '注：纵轴起始于 0.85（截断），误差棒为 5 个随机种子的标准差', font=F(26), fill=GRAY, anchor='mm')
    img.save(os.path.join(FIG_DIR, 'fig_compare.png'))
    print('saved fig_compare.png')

if __name__ == '__main__':
    draw_roc(); draw_loss(); draw_compare()
