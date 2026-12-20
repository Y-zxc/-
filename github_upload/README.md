# 基于机器学习的乳腺肿瘤良恶性辅助诊断

> 深度学习课程设计 · 技术报告与可复现实验材料  
> 学号：QSZ20261506　姓名：杨淳阳　日期：2026-12-20

在威斯康星乳腺癌（原始）数据集（699 例、9 个细胞核形态评分特征）上，仅用 NumPy 从零实现**逻辑回归**、**k 近邻（k=5）**与**多层感知机（9→16→1）**三种分类器，并在 5 次分层 70/30 随机划分上做对比实验与消融实验。

## 目录结构

```
.
├── README.md
├── code/
│   ├── run_experiments.py   # 三模型对比 + 消融实验 → results/results.json
│   ├── make_figures.py      # 由 results.json 画 3 张图（Pillow）→ figs/
│   └── build_report.py      # 由结果与图生成报告 DOCX（python-docx）→ report/
├── data/
│   └── wbc_raw.csv          # 699 行 × (9 特征 + 标签)，标签 2=良性、4=恶性，'?' 为缺失
├── results/
│   └── results.json         # 主结果、消融、ROC 数据、损失曲线、混淆矩阵
├── figs/                    # fig_compare.png / fig_roc.png / fig_loss.png
└── report/
    ├── QSZ20261506-杨淳阳.pdf   # 提交版技术报告（6 页）
    └── report_draft.docx        # 报告源文件（可编辑）
```

## 环境依赖

- Python 3.12，NumPy 2.3（仅此即可跑实验）
- Pillow 12（画图）、python-docx 1.2（生成报告 DOCX）
- 三个模型及梯度下降、Adam、反向传播、AUC 等全部手写实现，未使用 scikit-learn / PyTorch

## 复现步骤

```bash
python code/run_experiments.py   # 约 1 分钟，写出 results/results.json
python code/make_figures.py      # 写出 figs/fig_*.png
python code/build_report.py      # 写出 report/report_draft.docx
# 最后用 Word / WPS / LibreOffice 将 docx 导出为 PDF
```

所有随机种子固定，重复运行结果一致。脚本使用相对路径，可在任意目录运行。

## 主要结果（5 次分层 70/30 划分的测试集，均值±标准差）

| 模型 | Accuracy/% | Precision/% | Recall/% | F1/% | AUC |
|---|---|---|---|---|---|
| 逻辑回归 | 96.65±0.34 | 95.33±1.99 | 95.00±2.11 | 95.13±0.50 | 0.9945±0.0013 |
| k-NN（k=5） | 96.75±0.62 | 95.08±2.00 | 95.56±2.28 | 95.29±0.92 | 0.9842±0.0102 |
| MLP（9-16-1） | 95.12±0.62 | 93.18±3.15 | 92.78±2.67 | 92.91±0.82 | 0.9908±0.0034 |

消融实验：

- 隐藏层宽度 h = 4 / 8 / 16 / 32 → Accuracy 95.41 / 95.22 / 95.12 / 95.22（%）
- 标准化 开/关：逻辑回归 96.65 / 96.36，MLP 95.12 / 95.22（%）

## 数据来源

UCI Machine Learning Repository — *Breast Cancer Wisconsin (Original) Data Set*  
https://archive.ics.uci.edu/ml/datasets/Breast+Cancer+Wisconsin+(Original)

使用其公开 CSV 版本（699 行 × 10 列），仅保留原始样本值；16 个以 `?` 记录的缺失值（Bare Nuclei 列）在训练集内用中位数填补，不删除样本。

`wbc_raw.csv` 的 9 个特征依次为：Clump Thickness、Uniformity of Cell Size、Uniformity of Cell Shape、Marginal Adhesion、Single Epithelial Cell Size、Bare Nuclei、Bland Chromatin、Normal Nucleoli、Mitoses；第 10 列为标签（2=良性，4=恶性）。

## 说明

代码为本次课程设计原创实现，未复制他人代码或报告；全部实验数值均由上述脚本真实运行得到。
