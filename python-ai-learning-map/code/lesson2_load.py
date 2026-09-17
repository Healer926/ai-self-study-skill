# -*- coding: utf-8 -*-
"""
第 2 次课 · 把 7765 条读进来，第一次接触机器学习
运行：python lesson2_load.py

依赖：matplotlib（画标签分布图用）
    pip install matplotlib
对应学习地图第 2 次课：文件读写 + CSV 解析 + 基线计算。
"""

import os
from collections import Counter

import matplotlib
matplotlib.use("Agg")          # 不弹窗，直接把图存成文件（服务器/无显示器环境也能跑）
import matplotlib.pyplot as plt

# 让 matplotlib 能显示中文（Windows 用 SimHei，Mac 可改成 Arial Unicode MS）
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

# 数据文件位置：相对本脚本所在的 code/ 目录的上一级
HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "..", "data", "ChnSentiCorp_htl_all.csv")

print("=" * 56)
print(" 第 2 次课 · 读取数据集")
print("=" * 56)
print("数据文件：", os.path.normpath(CSV_PATH))

# ============================================================
# 上半场 1. 读取文件
# ============================================================
print("\n【上半场 1】读取文件\n")

# utf-8-sig 可以吃掉 Excel 保存时带的 BOM 隐藏字符（否则第一行会出现 \ufeff）
with open(CSV_PATH, encoding="utf-8-sig") as f:
    lines = f.readlines()

print("文件总行数：", len(lines))
print("表头是什么：", lines[0].strip())

# ============================================================
# 上半场 2. 解析陷阱：split(",") 与 split(",", 1)
# ============================================================
print("\n" + "=" * 56)
print(" 重要：CSV 解析的位置参数陷阱")
print("=" * 56)

sample_line = lines[1].strip()
print("\n拿第二行做实验。这一行的内容是：")
print("  " + sample_line[:70] + " ...")

print("\n用 split(\",\") 会拆成几段：", len(sample_line.split(",")))
print("  结果：", sample_line.split(",")[:4], "...")
print("  ↑ 标签和数据全乱了！")

print("\n用 split(\",\", 1) 会拆成几段：", len(sample_line.split(",", 1)))
print("  结果：[%s | %s...]" % (sample_line.split(",", 1)[0], sample_line.split(",", 1)[1][:30]))
print("  ↑ 只切第一个逗号，标签和数据都正确")

# 统计整个数据集里有多少行会踩这个坑
bad_count = sum(1 for ln in lines[1:] if ln.strip() and len(ln.strip().split(",")) != 2)
total_body = sum(1 for ln in lines[1:] if ln.strip())
print("\n用 split(\",\")  会解析错误的行数：%d / %d  （占 %.1f%%）"
      % (bad_count, total_body, 100.0 * bad_count / total_body))
print("用 split(\",\", 1) 会解析错误的行数：%d"
      % sum(1 for ln in lines[1:] if ln.strip() and len(ln.strip().split(",", 1)) != 2))
print("\n>>> 这就是为什么必须写 split(\",\", 1)。")
print(">>> 注意：用错时程序【不会报错】，它只是安静地把数据弄坏。这才是最危险的。")

# ============================================================
# 上半场 3. 封装成加载函数
# ============================================================
print("\n" + "=" * 56)
print("【上半场 3】load_data 函数")
print("=" * 56 + "\n")


def load_data(path):
    """读取 CSV，返回 [(label, review), ...]"""
    data = []
    with open(path, encoding="utf-8-sig") as f:
        rows = f.readlines()

    for line in rows[1:]:                    # [1:] 跳过表头那行
        parts = line.strip().split(",", 1)
        if len(parts) != 2:                  # 脏行直接跳过
            continue
        label, review = parts
        review = review.strip()
        if review == "":                     # 空评论跳过
            continue
        try:
            data.append((int(label), review))
        except ValueError:
            continue                         # 标签不是数字，跳过
    return data


data = load_data(CSV_PATH)
print("有效样本数：", len(data))
print("前两条预览：")
for lab, txt in data[:2]:
    print("   label=%d | %s ..." % (lab, txt[:40]))

# ============================================================
# 上半场 4. 统计类别分布
# ============================================================
print("\n【上半场 4】统计类别分布\n")

labels = [lab for lab, _ in data]
count = Counter(labels)

n_pos = count[1]
n_neg = count[0]
n_total = len(data)

print("正面样本：", n_pos)
print("负面样本：", n_neg)
print("正面占比：%.2f%%" % (100.0 * n_pos / n_total))
print("负面占比：%.2f%%" % (100.0 * n_neg / n_total))

# ============================================================
# 下半场 5. 啊哈时刻 1：算出多数类基线
# ============================================================
print("\n" + "=" * 56)
print(" 啊哈时刻 1：准确率会骗人")
print("=" * 56)
print("\n想象一个「什么都不做、永远猜正面」的程序：")
print("它一句话都不读，准确率却有 %.2f%%" % (100.0 * n_pos / n_total))
print("\n这个数字就叫【多数类基线】。")
print("后两次课看到任何模型的准确率，都要先问一句：它比 %.2f%% 高多少？" % (100.0 * n_pos / n_total))
print("只高一点点，说明模型其实什么也没学会。")

# ============================================================
# 动手任务：画标签分布图
# ============================================================
print("\n【动手任务】画标签分布图\n")

fig, ax = plt.subplots(figsize=(6, 4.5))
bars = ax.bar(["正面 (label=1)", "负面 (label=0)"], [n_pos, n_neg],
              color=["#306998", "#b0b7c3"], width=0.55)

# 在柱子上标数字
for bar, v in zip(bars, [n_pos, n_neg]):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 60, str(v),
            ha="center", fontsize=12)

ax.set_title("数据集的类别分布（共 %d 条）" % n_total, fontsize=14)
ax.set_ylabel("样本数量")
ax.set_ylim(0, max(n_pos, n_neg) * 1.18)
ax.axhline(n_total / 2, color="#d9534f", linestyle="--", linewidth=1)
ax.text(1.45, n_total / 2 + 80, "均衡线", color="#d9534f", fontsize=10)

plt.tight_layout()
out_png = os.path.join(HERE, "label_distribution.png")
plt.savefig(out_png, dpi=150)
print("图已保存：", os.path.normpath(out_png))
print(">>> 打开看看：两根柱子高度差多少，这就是「类别不平衡」的样子。")

print("\n【完成】第 2 次课结束。")
print("课后作业：故意把 split(\",\", 1) 改成 split(\",\")，看有效样本数变成多少。")
