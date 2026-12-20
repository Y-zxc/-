# -*- coding: utf-8 -*-
"""Build the technical report DOCX (Chinese, 4-6 pages)."""
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, 'figs')
REPORT_DIR = os.path.join(ROOT, 'report')
os.makedirs(REPORT_DIR, exist_ok=True)
OUT = os.path.join(REPORT_DIR, 'report_draft.docx')

BODY_SIZE = 10.2
BODY_EA = "宋体"
HEAD_EA = "黑体"
ASCII_F = "Times New Roman"


def set_run(run, size=BODY_SIZE, bold=False, ea=BODY_EA, ascii_f=ASCII_F, color=None):
    run.font.name = ascii_f
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), ascii_f)
    rFonts.set(qn("w:hAnsi"), ascii_f)
    rFonts.set(qn("w:eastAsia"), ea)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    return run


def add_par(doc, text="", size=BODY_SIZE, bold=False, ea=BODY_EA,
            align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=None,
            space_before=0, space_after=0, line=1.24, keep_with_next=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    p.alignment = align
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if first_indent is not None:
        pf.first_line_indent = Pt(first_indent)
    pf.keep_with_next = keep_with_next
    if text:
        r = p.add_run(text)
        set_run(r, size, bold, ea)
    return p


def add_rich(doc, parts, size=BODY_SIZE, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
             first_indent=None, space_before=0, space_after=0, line=1.24):
    """parts: list of (text, bold) tuples"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    p.alignment = align
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if first_indent is not None:
        pf.first_line_indent = Pt(first_indent)
    for text, bold in parts:
        r = p.add_run(text)
        set_run(r, size, bold)
    return p


def heading(doc, text, size=14, before=8, after=3):
    p = add_par(doc, text, size=size, bold=True, ea=HEAD_EA,
                align=WD_ALIGN_PARAGRAPH.LEFT, space_before=before,
                space_after=after, line=1.15, keep_with_next=True)
    return p


def subheading(doc, text, size=11, before=4, after=1.5):
    p = add_par(doc, text, size=size, bold=True, ea=HEAD_EA,
                align=WD_ALIGN_PARAGRAPH.LEFT, space_before=before,
                space_after=after, line=1.15, keep_with_next=True)
    return p


def shade(cell, hexcolor="E9EEF5"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def cell_text(cell, text, size=9, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(1)
    pf.space_after = Pt(1)
    pf.line_spacing = 1.05
    for i, line in enumerate(str(text).split("\n")):
        if i:
            p.add_run().add_break()
        r = p.add_run(line)
        set_run(r, size, bold, ea=BODY_EA if not bold else HEAD_EA)


def add_table(doc, data, widths_cm, caption=None, size=9, header_bold=True,
              header_fill="E8EDF4", align_left_col=None, note=None):
    if caption:
        add_par(doc, caption, size=9, bold=True, ea=HEAD_EA,
                align=WD_ALIGN_PARAGRAPH.CENTER, space_before=4,
                space_after=2, line=1.1, keep_with_next=True)
    t = doc.add_table(rows=len(data), cols=len(data[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths_cm[j])
            al = WD_ALIGN_PARAGRAPH.CENTER
            if align_left_col is not None and j == align_left_col and i > 0:
                al = WD_ALIGN_PARAGRAPH.LEFT
            cell_text(c, val, size=size, bold=(i == 0 and header_bold), align=al)
            if i == 0 and header_fill:
                shade(c, header_fill)
    if note:
        add_par(doc, note, size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT,
                space_before=1, space_after=2, line=1.0)
    # keep table together on one page; prevent row splitting; repeat header row
    for i, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit"); trPr.append(cant)
        if i == 0:
            th = OxmlElement("w:tblHeader"); trPr.append(th)
        if i < len(t.rows) - 1:
            for c in row.cells:
                for pp in c.paragraphs:
                    pp.paragraph_format.keep_with_next = True
    return t


def add_figure(doc, path, width_cm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    add_par(doc, caption, size=9, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER,
            space_before=0, space_after=4, line=1.1)


def add_page_field(paragraph):
    run = paragraph.add_run()
    fldChar1 = OxmlElement("w:fldChar"); fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText"); instrText.set(qn("xml:space"), "preserve")
    instrText.text = " PAGE "
    fldChar2 = OxmlElement("w:fldChar"); fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1); run._r.append(instrText); run._r.append(fldChar2)
    set_run(run, 9)


def add_hr(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1"); bottom.set(qn("w:color"), "1F3864")
    pBdr.append(bottom); pPr.append(pBdr)


# ============================== document =================================
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
sec.top_margin = Cm(1.9); sec.bottom_margin = Cm(1.7)
sec.left_margin = Cm(2.1); sec.right_margin = Cm(2.1)
sec.header_distance = Cm(1.0); sec.footer_distance = Cm(0.8)

# default style
st = doc.styles["Normal"]
st.font.name = ASCII_F
st.font.size = Pt(BODY_SIZE)
st._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_EA)

# footer page number
footer = sec.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("— "); set_run(r, 9)
add_page_field(fp)
r = fp.add_run(" —"); set_run(r, 9)

# ---------------- title block ----------------
add_par(doc, "深度学习课程设计 · 技术报告", size=10.5, bold=False, ea=HEAD_EA,
        align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=2)
add_par(doc, "基于机器学习的乳腺肿瘤良恶性辅助诊断", size=20, bold=True, ea=HEAD_EA,
        align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6, space_after=2, line=1.1)
add_par(doc, "——逻辑回归、k 近邻与多层感知机的对比研究", size=13, bold=False, ea=HEAD_EA,
        align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4, line=1.1)
add_par(doc, "学号：QSZ20261506        姓名：杨淳阳        2026 年 12 月 20 日",
        size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4, line=1.15)
add_hr(doc)

# ---------------- abstract ----------------
abs_p = add_rich(doc, [
    ("摘  要：", True),
    ("本文围绕“AI 辅助乳腺肿瘤良恶性诊断”这一具体问题，使用公开的威斯康星乳腺癌（原始）数据集"
     "（699 例、9 个细胞核形态特征），仅用 NumPy 从零实现逻辑回归、k 近邻（k-NN）与多层感知机（MLP）"
     "三种分类器，并在 5 次分层 70/30 随机划分上进行比较。实验表明，三种模型的测试准确率均超过 95%："
     "逻辑回归与 k-NN 的平均准确率分别为 96.65% 和 96.75%，MLP 为 95.12%；逻辑回归的 AUC 最高"
     "（0.9945）。消融实验显示，隐藏层宽度在 4–32 之间变化时 MLP 的表现基本持平，特征标准化对逻辑回归"
     "略有帮助、对 MLP 影响不显著。结果说明：在这类小样本、特征已人工结构化的医疗表格数据上，简单模型"
     "已足够强，更复杂的模型未必带来收益。", False)], size=10, first_indent=21, space_before=2, space_after=1, line=1.22)
add_par(doc, "关键词：乳腺肿瘤诊断；逻辑回归；k 近邻；多层感知机；消融实验", size=9.5, bold=False,
        align=WD_ALIGN_PARAGRAPH.LEFT, space_after=3, line=1.2)

# ---------------- 1 研究问题 ----------------
heading(doc, "1  研究问题", 14, 4, 2)
add_par(doc, "乳腺肿瘤的良恶性鉴别是临床决策中的基础问题。细针穿刺（Fine Needle Aspiration, FNA）细胞学检查"
              "通过观察细胞核形态判断肿块性质，创伤小、成本低，但阅片存在主观性，不同医生之间的一致性有限，"
              "基层医疗机构的病理专业资源也往往不足。若能基于细胞形态评分自动给出良恶性判别，就可以为医生提供"
              "“第二意见”，有助于缩短诊断周期、减少不必要的穿刺或手术——这是“AI 辅助诊断”现实价值的切入点。",
        first_indent=21)
add_par(doc, "值得注意的是，本课题不追求模型规模：数据只有数百条样本、9 个经过人工评分的特征，属于典型的"
              "小样本结构化表格数据。因此本文关注的不是“把准确率刷到多高”，而是两个具体问题：① 在这类数据上，"
              "含隐藏层的神经网络是否真的优于经典线性模型与基于距离的非参数方法？② 预处理（特征标准化）与模型容量"
              "（隐藏层宽度）各自带来多大影响？具体任务定义为：给定 9 维细胞核形态评分向量 x ∈ R⁹，预测肿瘤为"
              "良性（y=0）或恶性（y=1），以准确率、精确率、召回率、F1 值与 AUC 评价。", first_indent=21)

# ---------------- 2 数据与实验环境 ----------------
heading(doc, "2  数据与实验环境", 14, 4, 2)
subheading(doc, "2.1  数据集")
add_par(doc, "数据来自 UCI Machine Learning Repository 的 Breast Cancer Wisconsin (Original) 数据集"
              "（来自威斯康星大学麦迪逊分校医院，由 Wolberg 等提供；本文使用其公开 CSV 版本）。该数据共 699 条样本、"
              "9 个取值为 1–10 的整数评分特征与 1 个二分类标签：良性 458 例（65.5%）、恶性 241 例（34.5%），"
              "存在中等程度类别不平衡。全部样本中仅 Bare Nuclei（裸核）一列有 16 个缺失值（2.3%，以“?”记录），"
              "其余列完整且无越界值。样本编号（ID）不参与建模，最终输入为 9 维特征向量。9 个特征的含义与描述统计"
              "见表 1（均值/标准差按有效值计算）。", first_indent=21)

t1 = [["特征", "含义", "均值", "标准差", "范围"],
      ["Clump Thickness", "细胞团厚度", "4.42", "2.81", "1–10"],
      ["Uniformity of Cell Size", "细胞大小均匀性", "3.13", "3.05", "1–10"],
      ["Uniformity of Cell Shape", "细胞形状均匀性", "3.21", "2.97", "1–10"],
      ["Marginal Adhesion", "边缘粘附性", "2.81", "2.85", "1–10"],
      ["Single Epithelial Cell Size", "单个上皮细胞大小", "3.22", "2.21", "1–10"],
      ["Bare Nuclei", "裸核", "3.54", "3.64", "1–10"],
      ["Bland Chromatin", "染色质", "3.44", "2.44", "1–10"],
      ["Normal Nucleoli", "核仁", "2.87", "3.05", "1–10"],
      ["Mitoses", "核分裂像", "1.59", "1.71", "1–10"]]
add_table(doc, t1, [4.0, 3.6, 1.6, 1.6, 1.5], caption="表 1  数据集 9 个特征的描述统计（699 例）",
          size=8.2, align_left_col=0)

subheading(doc, "2.2  实验环境")
add_par(doc, "实验在 Windows x64 笔记本 CPU 上完成；软件环境为 Python 3.12 + NumPy 2.3。所有模型（逻辑回归、"
              "k 近邻、MLP 及其反向传播与 Adam 优化器）均用 NumPy 手写实现，未使用 scikit-learn、PyTorch 等"
              "机器学习库，以保证每个计算细节可控、可复现。随机种子固定为 0–4（共 5 个），同时控制分层划分、"
              "MLP 参数初始化与小批量打乱。", first_indent=21)

# ---------------- 3 方法与技术 ----------------
heading(doc, "3  方法与技术", 14, 4, 2)
subheading(doc, "3.1  逻辑回归（线性基线）")
add_par(doc, "以 p = σ(wᵀx + b) 建模恶性概率，损失函数为带 L2 正则的二元交叉熵："
              "L = −(1/n)Σ[y·log p + (1−y)·log(1−p)] + (λ/2)‖w‖²。采用全批量梯度下降（学习率 0.1，λ=0.01，"
              "迭代 3000 轮）。选择理由：线性、可解释、训练快，是表格数据上最强的经典基线之一，其权重可直接"
              "反映各特征对恶性概率的贡献方向与大小。", first_indent=21)
subheading(doc, "3.2  k 近邻（非参数基线）")
add_par(doc, "取 k=5，以欧氏距离度量相似度，用 5 个最近邻中恶性样本的比例作为预测分数。选择理由：不做分布假设，"
              "是“寻找相似病例”这一临床直觉的直接体现，可作为非参数对照；其不足在于需要保存全部训练样本、"
              "预测开销随样本量增长，且分数只是离散的邻域比例（0、0.2、…、1）。", first_indent=21)
subheading(doc, "3.3  多层感知机（浅层神经网络）")
add_par(doc, "结构为 9 → 16（ReLU）→ 1（Sigmoid），共 9×16+16+16×1+1 = 177 个参数。仍以带 L2 正则"
              "（λ=1×10⁻⁴）的二元交叉熵为损失，用 Adam 优化（β₁=0.9，β₂=0.999，ε=10⁻⁸），学习率 0.01，"
              "小批量 32，最多 300 轮；当训练损失连续 30 轮改善不足 10⁻⁶ 时提前停止。选择理由：MLP 是最小可用的"
              "深度神经网络，能通过非线性激活拟合特征间的交互；与它对比可回答“增加一个隐藏层是否值得”。",
        first_indent=21)
subheading(doc, "3.4  评价指标与实验协议")
add_par(doc, "Accuracy = (TP+TN)/(TP+FP+FN+TN)，Precision = TP/(TP+FP)，Recall = TP/(TP+FN)，"
              "F1 = 2PR/(P+R)；AUC 用秩和统计量（Mann–Whitney U）计算，等于随机取一个恶性样本得分高于一个良性"
              "样本的概率，在类别不平衡时比准确率更稳健。各模型输出均以 0.5 为阈值。实验采用重复分层随机划分："
              "对每个种子 s∈{0,…,4} 按类别分层以 70%/30% 划分训练/测试集（训练 490 例、测试 209 例，其中"
              "恶性 72 例），缺失填补与标准化参数只由训练集计算以避免信息泄漏；报告 5 次结果的均值±标准差。",
        first_indent=21)

# ---------------- 4 设计与实现 ----------------
heading(doc, "4  设计与实现", 14, 4, 2)
add_par(doc, "整体流程为：原始 CSV → 将“?”记为缺失 → 按种子分层划分 → 训练集中位数填补 → 训练集均值/标准差"
              "标准化 → 模型训练 → 测试集预测 → 指标计算与汇总。所有随机源均由显式种子控制。关键实现细节如下：",
        first_indent=21)
bullets = [
    "数据清洗：逐列解析字符串；9 列特征中仅 Bare Nuclei 含缺失，用训练集该列中位数填补，不删除样本。",
    "防泄漏预处理：中位数、均值与标准差只在训练集（490 条）上统计，再应用到测试集。",
    "逻辑回归：向量化全批量梯度下降，权重梯度为 Xᵀ(p−y)/n + λw，偏置梯度为均值 (p−y)。",
    "k 近邻：广播计算 209×490 的欧氏距离矩阵，取每行前 5 个近邻的标签均值作为分数（k=5 为常用默认值，未调参）。",
    "MLP：手写前向与反向传播；ReLU 导数按 z>0 的掩码实现；Adam 含一阶/二阶矩的偏差修正；交叉熵加 10⁻¹² 防止 log 0。",
    "指标实现：混淆矩阵四格统计；AUC 使用平均秩处理并列分数；每个模型对每个种子在相同划分上训练与评估。",
    "消融设计：① 隐藏层宽度 h∈{4, 8, 16, 32}；② 标准化开/关（逻辑回归与 MLP 各自比较）。其余设置保持不变。",
]
for b in bullets:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.space_before = Pt(0); pf.space_after = Pt(0); pf.line_spacing = 1.22
    pf.left_indent = Cm(0.55); pf.first_line_indent = Cm(-0.25)
    r = p.add_run(b); set_run(r, BODY_SIZE)

# ---------------- 5 实验与结果 ----------------
heading(doc, "5  实验与结果", 14, 4, 2)
subheading(doc, "5.1  三种模型的对比")
add_par(doc, "表 2 给出三种模型在 5 次划分上的测试集均值±标准差。三个模型的准确率都超过 95%，说明 9 个形态"
              "特征对该任务具有很强判别力；逻辑回归与 k-NN 的平均准确率几乎相同（96.65% 对 96.75%），但逻辑回归"
              "的 AUC 最高（0.9945）、标准差最小，排序质量最稳定；MLP 平均准确率（95.12%）反而比两个简单基线"
              "低约 1.5 个百分点，其 AUC 为 0.9908，与线性模型接近，说明它的排序能力尚可，只是 0.5 阈值下精确率、"
              "召回率略差。整体上，没有证据表明 MLP 在该数据上优于简单模型。", first_indent=21)

t2 = [["模型", "Accuracy/%", "Precision/%", "Recall/%", "F1/%", "AUC"],
      ["逻辑回归", "96.65±0.34", "95.33±1.99", "95.00±2.11", "95.13±0.50", "0.9945±0.0013"],
      ["k-NN（k=5）", "96.75±0.62", "95.08±2.00", "95.56±2.28", "95.29±0.92", "0.9842±0.0102"],
      ["MLP（9-16-1）", "95.12±0.62", "93.18±3.15", "92.78±2.67", "92.91±0.82", "0.9908±0.0034"]]
add_table(doc, t2, [2.7, 2.35, 2.35, 2.25, 2.1, 3.0],
          caption="表 2  三种模型在 5 次分层 70/30 划分上的测试结果（均值±标准差）", size=8.6)

add_figure(doc, os.path.join(FIG_DIR, 'fig_compare.png'), 14.2, "图 1  三种模型的 Accuracy、F1 与 AUC 对比（误差棒为 5 个种子的标准差）")

subheading(doc, "5.2  ROC 曲线与训练过程")
add_par(doc, "图 2 为随机种子 0 的测试集 ROC 曲线（该次划分 209 例）：三条曲线都贴近左上角，且逻辑回归最靠左上。"
              "k-NN 的 ROC 呈明显的阶梯状，这是其邻域比例分数只取少数几个离散值所致；其 AUC 相对低、波动也更大。"
              "图 3 为种子 0 上 MLP 的训练损失：由初始 0.7325 快速下降，300 轮后降至 0.0021（过程中有微小波动），"
              "且始终未触发提前停止条件，说明网络已把训练集几乎完全拟合，也提示小样本下存在过拟合风险。",
        first_indent=21)
add_figure(doc, os.path.join(FIG_DIR, 'fig_roc.png'), 11.6, "图 2  测试集 ROC 曲线（随机种子 0；图例为当次划分的 AUC）")
add_figure(doc, os.path.join(FIG_DIR, 'fig_loss.png'), 11.6, "图 3  MLP 训练损失曲线（随机种子 0，300 轮）")

subheading(doc, "5.3  消融实验")
add_par(doc, "表 3 为 MLP 隐藏层宽度的影响。宽度从 4 增至 32，参数量由 45 增至 353，但准确率在 95.1%–95.4% 之间"
              "波动，既无单调趋势也未超出种子间方差，说明 9 维输入上很小的隐藏层已足够，容量不是瓶颈。表 4 为"
              "标准化消融：标准化使逻辑回归的平均准确率从 96.36% 升到 96.65%，且标准差由 0.80 降到 0.34；"
              "对 MLP 均值几乎无影响（95.22%→95.12%），但方差由 1.17 降到 0.62，训练更稳定。由于 9 个特征本已"
              "同为 1–10 量纲，标准化的收益有限、主要体现为稳定性，这符合预期。", first_indent=21)

t3 = [["隐藏层宽度 h", "参数量", "Accuracy/%（均值±标准差）"],
      ["4", "45", "95.41±2.02"],
      ["8", "89", "95.22±0.59"],
      ["16", "177", "95.12±0.62"],
      ["32", "353", "95.22±0.76"]]
add_table(doc, t3, [3.0, 2.4, 4.6], caption="表 3  MLP 隐藏层宽度消融（5 次划分）", size=8.6)

t4 = [["模型", "标准化：开（Accuracy/%）", "标准化：关（Accuracy/%）"],
      ["逻辑回归", "96.65±0.34", "96.36±0.80"],
      ["MLP", "95.12±0.62", "95.22±1.17"]]
add_table(doc, t4, [2.6, 5.0, 5.0], caption="表 4  特征标准化的消融结果（5 次划分）", size=8.6)

subheading(doc, "5.4  混淆矩阵与误差分析")
add_par(doc, "表 5 是随机种子 0 测试集上 MLP 的混淆矩阵：209 例中判对 198 例（准确率 94.74%），漏诊（恶性判良性）"
              "6 例、误报（良性判恶性）5 例，恶性召回率 91.7%、精确率 93.0%。临床上漏诊的代价通常高于误报，"
              "因此对这类模型不应只看准确率：可通过下调判别阈值提高召回率，或在训练中引入代价敏感损失。",
        first_indent=21)
t5 = [["", "预测良性", "预测恶性"],
      ["实际良性", "TN = 132", "FP = 5"],
      ["实际恶性", "FN = 6", "TP = 66"]]
add_table(doc, t5, [2.6, 3.4, 3.4], caption="表 5  MLP 混淆矩阵（随机种子 0 测试集，209 例）", size=8.6)

# ---------------- 6 分析与思考 ----------------
heading(doc, "6  分析与思考", 14, 4, 2)
subheading(doc, "6.1  结论与优势")
add_par(doc, "本文用一个小型对比实验回答了开篇的问题：在这份小样本、特征已结构化的医疗表格数据上，简单的逻辑回归"
              "已经很强，AUC 与稳定性均为最优；k-NN 准确率略高但依赖划分、分数粗糙；增加隐藏层并未带来收益。"
              "方法上的优点包括：全部模型由 NumPy 从零实现，流程透明可复现；预处理统计量只用训练集计算，避免泄漏；"
              "使用重复分层划分并报告均值±标准差，而非单次结果；同时报告 AUC 等排序指标，避免只盯准确率。"
              "此外，模型输入来自常规 FNA 细胞学评分，不需要昂贵设备，有作为初筛“第二意见”的应用潜力。",
        first_indent=21)
subheading(doc, "6.2  局限性")
add_par(doc, "（1）数据仅 699 例、来自单一机构且年代较早，缺少独立外部验证；5 次重复划分仍共享同一批样本，方差"
              "估计偏乐观。（2）只用了 9 个人工评分特征，信息量有限（同源的 WDBC 版本有 30 个连续特征）。（3）"
              "超参数（学习率、正则系数、宽度、k）为手工设定，未做系统搜索；MLP 的停止条件基于训练损失而非验证集。"
              "（4）阈值固定为 0.5，未按临床代价调整，也未做概率校准。", first_indent=21)
subheading(doc, "6.3  改进方向")
add_par(doc, "评估上可采用 10 折交叉验证与嵌套调参、独立外部数据与决策曲线分析；建模上可尝试类别加权或代价敏感损失"
              "以优先提高召回率、特征选择与正则化、集成学习，以及为 MLP 增加 dropout 或基于验证集的早停；可解释性"
              "上可报告逻辑回归系数、排列重要性或 SHAP 值，给医生提供依据。需要强调：此类模型只能作为辅助工具，"
              "最终诊断仍应由病理医生结合临床信息作出。", first_indent=21)

# ---------------- references ----------------
heading(doc, "参考文献", 13, 6, 2)
refs = [
    "[1] Street W N, Wolberg W H, Mangasarian O L. Nuclear feature extraction for breast tumor diagnosis. "
    "IS&T/SPIE Electronic Imaging, 1993. DOI: 10.1117/12.148698.",
    "[2] UCI Machine Learning Repository. Breast Cancer Wisconsin (Original) Data Set. "
    "https://archive.ics.uci.edu/ml/datasets/Breast+Cancer+Wisconsin+(Original).",
    "[3] Cover T M, Hart P E. Nearest neighbor pattern classification. IEEE Transactions on Information Theory, "
    "1967, 13(1): 21–27.",
    "[4] Kingma D P, Ba J. Adam: A method for stochastic optimization. ICLR 2015.",
    "[5] Goodfellow I, Bengio Y, Courville A. Deep Learning. MIT Press, 2016.",
    "[6] Hanley J A, McNeil B J. The meaning and use of the area under a receiver operating characteristic (ROC) "
    "curve. Radiology, 1982, 143(1): 29–36.",
]
for ref in refs:
    p = add_par(doc, ref, size=8.8, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=0, line=1.12)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.first_line_indent = Cm(-0.5)
add_par(doc, "数据与代码说明：数据集来自上述 UCI 公开来源（公开 CSV 镜像）；实验脚本 run_experiments.py、"
              "结果文件 results.json 及绘图脚本均由本文自写，随机种子已固定，可复现。",
        size=8.8, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=3, line=1.12)

doc.save(OUT)
print('saved', OUT)
