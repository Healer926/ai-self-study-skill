# -*- coding: utf-8 -*-
"""
阶段一 · 开课前环境体检

运行方式：
    python check_env.py

这个脚本只检查环境，不改动任何文件。
它检查五件事：Python 版本、本课需要的标准库、数据文件是否完整、
中文能不能正常显示、以及（可选的）阶段二才会用到的第三方库。

哪一项没过，它会直接告诉你缺什么、怎么补。
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "..", "data", "ChnSentiCorp_htl_all.csv")

passed = 0
failed = 0
warnings = []


def ok(msg):
    global passed
    passed += 1
    print("      \u2713 " + msg)


def bad(msg):
    global failed
    failed += 1
    print("      \u2717 " + msg)


def warn(msg):
    warnings.append(msg)


print("=" * 62)
print("  阶段一 · 开课前环境体检")
print("=" * 62)

# ---------------------------------------------------------------- 1
print("\n[1/5] Python 版本")
print("      正在使用：" + sys.executable)

major, minor = sys.version_info[0], sys.version_info[1]
version_text = "%d.%d.%d" % (major, minor, sys.version_info[2])

if major >= 3 and minor >= 8:
    ok("Python %s，可用（要求 3.8 以上）" % version_text)
else:
    bad("Python %s 版本偏低，请装 3.8 以上版本" % version_text)

# ---------------------------------------------------------------- 2
print("\n[2/5] 阶段一需要的标准库")
print("      阶段一全部使用标准库，不需要 pip 安装任何东西")

stdlib_mods = [
    ("os", "定位文件路径"),
    ("statistics", "算平均值（第 6 次课）"),
    ("collections", "Counter 词频统计（第 6 次课）"),
    ("random", "打乱数据（阶段二会用到）"),
    ("csv", "标准 CSV 解析，可以和 split 对比"),
]

for name, why in stdlib_mods:
    try:
        __import__(name)
        ok("%-12s 可用       %s" % (name, why))
    except ImportError:
        bad("%-12s 缺失，这不应该发生，可能需要重装 Python" % name)

# ---------------------------------------------------------------- 3
print("\n[3/5] 数据文件")

if not os.path.exists(DATA_PATH):
    bad("找不到数据文件：%s" % DATA_PATH)
    print("      请确认 data/ChnSentiCorp_htl_all.csv 存在")
else:
    size_mb = os.path.getsize(DATA_PATH) / 1024 / 1024
    ok("找到文件：%s" % os.path.abspath(DATA_PATH))
    print("      文件大小：%.1f MB" % size_mb)

    with open(DATA_PATH, "r", encoding="utf-8-sig") as f:
        raw_lines = f.read().splitlines()

    data_lines = raw_lines[1:]
    print("      数据行数：%d（应为 7766）" % len(data_lines))

    data = []
    for line in data_lines:
        parts = line.strip().split(",", 1)
        if len(parts) != 2:
            continue
        label, review = parts
        review = review.strip().strip('"').strip()
        if review == "":
            continue
        data.append((int(label), review))

    pos = sum(1 for lb, _ in data if lb == 1)
    neg = len(data) - pos
    print("      有效样本：%d 条" % len(data))
    print("      正面 %d 条 / 负面 %d 条（应为 5322 / 2443）" % (pos, neg))

    if len(data) == 7765 and pos == 5322 and neg == 2443:
        ok("数据完整，与预期一致")
    else:
        bad("数据与预期不符，请检查文件是否被改动")

    print("\n      [附] 解析陷阱检查（第 6 次课的重点）：")
    bad_split = sum(1 for raw in data_lines if len(raw.split(",")) != 2)
    print("           用 split(\",\")   会损坏 %d 行（%.1f%%）" % (bad_split, bad_split / len(data_lines) * 100))
    print("           用 split(\",\", 1) 会损坏 0 行")
    print("           → 记住要写 split(\",\", 1)")

    print("\n      [附] 排列顺序检查（第 9 次课的伏笔）：")
    first1000 = data[:1000]
    p1 = sum(1 for lb, _ in first1000 if lb == 1)
    print("           第 1-1000 条正面占比 %.1f%%" % (p1 / len(first1000) * 100))
    last1000 = data[-1000:]
    p2 = sum(1 for lb, _ in last1000 if lb == 1)
    print("           最后 1000 条正面占比 %.1f%%" % (p2 / len(last1000) * 100))
    if p1 == len(first1000) and p2 == 0:
        print("           → 数据是按标签排序的，先记住这件事")

# ---------------------------------------------------------------- 4
print("\n[4/5] 中文显示")

print("      测试输出：房间很大，服务不错 —— 如果你能正常看到这句话，说明控制台中文没问题")
if sys.stdout.encoding and sys.stdout.encoding.lower().startswith("utf"):
    ok("控制台编码：%s" % sys.stdout.encoding)
else:
    warn("控制台编码是 %s，中文可能显示成乱码。用 Windows Terminal 或 VS Code 的终端一般正常"
         % (sys.stdout.encoding or "未知"))

# 数据文件里的中文能不能读出来
if os.path.exists(DATA_PATH):
    with open(DATA_PATH, "r", encoding="utf-8-sig") as f:
        f.readline()                       # 表头
        sample_line = f.readline()         # 第一条数据
    # 只取正文部分，避免把 "1," 这种标签也打印出来
    sample = sample_line.split(",", 1)[1] if "," in sample_line else sample_line
    sample = sample.strip().strip('"')
    if any("\u4e00" <= ch <= "\u9fff" for ch in sample):
        ok("中文正常读出：%s..." % sample[:22])
    else:
        bad("读出来的内容里没有中文，编码可能不对")

# ---------------------------------------------------------------- 5
print("\n[5/5] 阶段二才会用到的第三方库（现在没装也不影响）")

third_party = [
    ("jieba", "jieba", "第 8 次课：中文分词"),
    ("snownlp", "snownlp", "第 9 次课：现成的情感分析模型"),
    ("sklearn", "scikit-learn", "第 9 次课：训练分类器"),
    ("matplotlib", "matplotlib", "第 10 次课：画混淆矩阵"),
]

missing = []
missing_pip = []
for name, pip_name, why in third_party:
    try:
        mod = __import__(name)
        ver = getattr(mod, "__version__", "未知版本")
        print("      \u2713 %-12s %-12s %s" % (name, ver, why))
    except ImportError:
        missing.append(name)
        missing_pip.append(pip_name)
        print("      - %-12s 未安装       %s" % (name, why))

if missing:
    print("\n      这些是阶段二的内容，现在不用管。到时候用这条命令装：")
    print("        pip install %s" % " ".join(missing_pip))
    print("      下载慢的话加国内镜像：")
    print("        pip install %s -i https://pypi.tuna.tsinghua.edu.cn/simple" % " ".join(missing_pip))
    print()
    print("      注意：包名和导入名不一定相同。")
    print("      scikit-learn 是包名，导入时写 import sklearn。")
else:
    ok("阶段二的依赖也都装好了，可以直接用到第 13 次课")

# ---------------------------------------------------------------- 结论
print("\n" + "=" * 62)
print("  自检结果：通过 %d 项，失败 %d 项" % (passed, failed))
if failed == 0:
    print("  \u2713 环境就绪，可以开始上课了")
    print("     建议从 lesson1_intro.py 开始跑")
else:
    print("  \u2717 有 %d 项没通过，请先按上面的提示修好" % failed)
if warnings:
    print()
    for w in warnings:
        print("  ! 提醒：" + w)
print("=" * 62)

sys.exit(1 if failed else 0)
