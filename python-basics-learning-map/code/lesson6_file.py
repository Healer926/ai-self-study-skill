# -*- coding: utf-8 -*-
"""
第 6 次课 · 文件读写与综合实战

运行方式：
    python lesson6_file.py

本课不需要安装任何第三方库。
数据文件：../data/ChnSentiCorp_htl_all.csv（7766 数据行，7765 条有效样本）

这一课会撞上两个真实的数据陷阱，它们都会在第 9 次课变成正式的教学内容。
"""

import os

# 用文件自身的位置来定位数据，这样在任何目录下运行都能找到
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "..", "data", "ChnSentiCorp_htl_all.csv")

print("=" * 64)
print("第 6 次课 · 文件读写与综合实战")
print("=" * 64)

# ---------------------------------------------------------------- 1
print("\n【1】写文件与读文件")
print("-" * 64)

demo_path = os.path.join(HERE, "_demo.txt")

# 写：with 会在块结束后自动关闭文件
with open(demo_path, "w", encoding="utf-8") as f:
    f.write("第一行\n")
    f.write("第二行\n")

# 读：一次读全部
with open(demo_path, "r", encoding="utf-8") as f:
    content = f.read()
print("一次性读全部（repr 看得见换行）：", repr(content))

# 读：按行读成列表
with open(demo_path, "r", encoding="utf-8") as f:
    lines = f.readlines()
print("按行读成列表：", lines, "→ 共 %d 行" % len(lines))

print("\n两种模式的区别要记牢：")
print('  "w" 会清空原文件再写')
print('  "a" 是追加，不删原内容')

# 追加演示
with open(demo_path, "a", encoding="utf-8") as f:
    f.write("追加的第三行\n")
with open(demo_path, "r", encoding="utf-8") as f:
    print("追加之后共 %d 行" % len(f.readlines()))

os.remove(demo_path)      # 清理演示文件

# ---------------------------------------------------------------- 2
print("\n【2】编码：encoding 为什么必须写")
print("-" * 64)

print("在 Windows 上不写 encoding，Python 可能按 GBK 解码，读 UTF-8 文件就乱码。")
print("养成习惯：每次 open 都写 encoding。")
print()
print("utf-8 和 utf-8-sig 的区别只在文件开头：")
print("  有些编辑器会在文件开头塞三个看不见的字节，叫 BOM。")
print("  用 utf-8 读它，第一个字段会莫名多出 \\ufeff 这几个字符。")
print("  本课的数据文件就是带 BOM 的，所以统一用 utf-8-sig。")

# ---------------------------------------------------------------- 3
print("\n【3】CSV 与 split 陷阱：本课最重要的坑")
print("-" * 64)

line = '1,"距离川沙公路较近,但是公交指示不对,建议用别的路线."'

print("真实的一行数据：")
print("  " + line)
print()
print('用 split(",") 拆：')
bad = line.split(",")
print("  ", bad)
print("  → 拆成了 %d 段，数据被拆坏了！" % len(bad))
print()
print('用 split(",", 1) 拆：')
good = line.split(",", 1)
print("  ", good)
print("  → 拆成了 %d 段，正确" % len(good))

print('\nsplit(",", 1) 里那个 1 的意思是：最多只拆 1 次。')
print("只拆开标签和正文之间那一个逗号，正文里剩下的逗号全部保留。")
print()
print("这个错误最危险的地方是：它不报错。")
print("程序照跑，只是数据悄悄坏了 —— 而你在结果里看不出来。")

# 用真实数据验证到底会坏多少行
with open(DATA_PATH, "r", encoding="utf-8-sig") as f:
    all_lines = f.read().splitlines()
data_lines = all_lines[1:]

bad_count = 0
for raw in data_lines:
    if len(raw.split(",")) != 2:
        bad_count += 1

print()
print("在这份 %d 行的真实语料里实测：" % len(data_lines))
print('  用 split(",")   会损坏 %d 行，占 %.1f%%' % (bad_count, bad_count / len(data_lines) * 100))
print('  用 split(",", 1) 会损坏 0 行')
print()
print("也就是说，用错一个参数会静默损坏四分之一的训练数据。")

# ---------------------------------------------------------------- 4
print("\n【4】逐行解析，顺便防脏数据")
print("-" * 64)


def load_data(path):
    """读入语料，返回一个列表，每个元素是 {'label': 0 或 1, 'review': 评论内容}"""
    data = []
    with open(path, "r", encoding="utf-8-sig") as f:
        next(f)                                   # 跳过第一行表头
        for line in f:
            parts = line.strip().split(",", 1)     # 只拆第一个逗号
            if len(parts) != 2:                    # 防住格式不对的行
                continue
            label, review = parts
            review = review.strip().strip('"').strip()
            if review == "":                       # 跳过空评论
                continue
            data.append({"label": int(label), "review": review})
    return data


data = load_data(DATA_PATH)
print("读入完成，共 %d 条有效样本。" % len(data))
print("第一条数据长这样：")
print("  label =", data[0]["label"])
print("  review =", data[0]["review"][:40] + "...")

print()
print("注意 review 里出现了两个连着的双引号（蔡陆线那里）。")
print("这是 CSV 格式的转义规则：字段内部的双引号要写成两个。")
print("上面只去掉了最外层的一对引号，里面这层原样留着了。")
print("标准库的 csv 模块会把它们还原成一个双引号。")
print("这里留着不动，因为它不影响统计结果，")
print("而且「真实世界的数据总有瑕疵」这件事本身就是重要的一课。")

print("\n这个函数用了第 5 次课的函数、第 4 次课的字典、")
print("第 3 次课的列表、第 2 次课的字符串方法 —— 六次课的东西全在这一段里。")

# ---------------------------------------------------------------- 5
print("\n【5】try / except：让程序别崩")
print("-" * 64)

try:
    n = int("abc")
except ValueError:
    print('转换 "abc" 失败，程序没有崩，继续往下跑')

try:
    with open("根本没有这个文件.csv", "r", encoding="utf-8") as f:
        print(f.read())
except FileNotFoundError:
    print("找不到那个文件，程序没有崩，继续往下跑")

print("\n一条原则：只把真的可能出错的那几行放进 try。")
print("包得太大，真出问题时你反而不知道错在哪。")

# ---------------------------------------------------------------- 6
print("\n【6】标准库的现成工具 Counter")
print("-" * 64)

from collections import Counter

c = Counter("房间很大 服务不错 房间干净".split())
print("Counter 的结果：", c)
print("取最多的 2 个：", c.most_common(2))

print("\n可以拿它和自己写的词频统计对比，结果是一样的。")
print("自己写一遍是为了理解原理，实际用的时候可以用现成的。")

# ---------------------------------------------------------------- 7
print("\n【7】综合实战：读一份真实的语料")
print("-" * 64)

print("总条数：%d" % len(data))

pos = 0
for item in data:
    if item["label"] == 1:
        pos = pos + 1

neg = len(data) - pos
print("正面 %d 条，负面 %d 条" % (pos, neg))
print("正面占比 %.2f%%" % (pos / len(data) * 100))

# ---------------------------------------------------------------- 8
print("\n【8】陷阱二：数据竟然不是随机排列的")
print("-" * 64)

print("打印前 20 条的标签：")
for item in data[:20]:
    print("  %d" % item["label"], end="")
print("   ← 全是 1")

print("打印第 6201 到 6220 条的标签：")
for item in data[6200:6220]:
    print("  %d" % item["label"], end="")
print("   ← 全是 0")

print("\n这不是巧合。这份数据是严格按标签排好序的。实测下来：")
print()
print("  %-24s %s" % ("位置", "正面占比"))
print("  " + "-" * 36)
for start in range(0, len(data), 1000):
    chunk = data[start:start + 1000]
    p = sum(1 for it in chunk if it["label"] == 1)
    print("  %-24s %.1f%%" % ("第 %d-%d 条" % (start + 1, start + len(chunk)), p / len(chunk) * 100))

print("\n这件事在今天看来只是「哦，挺整齐的」。")
print("但到了第 9 次课你把它切成训练集和测试集时，")
print("会发现自己亲手造出了一个准确率 0% 的模型。")
print("记住你现在看到的现象，第 9 次课会回来解开它。")

# ---------------------------------------------------------------- 9
print("\n【9】动手：写一份数据统计小报告")
print("-" * 64)

pos_len = [len(it["review"]) for it in data if it["label"] == 1]
neg_len = [len(it["review"]) for it in data if it["label"] == 0]

avg_pos = sum(pos_len) / len(pos_len)
avg_neg = sum(neg_len) / len(neg_len)

print("任务一：总条数与正负面数量")
print("  %d 条，正面 %d，负面 %d" % (len(data), pos, neg))

print("\n任务二：正负面评论的平均字数")
print("  正面评论平均 %.1f 字" % avg_pos)
print("  负面评论平均 %.1f 字" % avg_neg)
print("  整体平均     %.1f 字" % (sum(len(it["review"]) for it in data) / len(data)))
print()
print("  差得挺明显 —— 负面评论长了将近 50 字。")
print("  这个发现第 8 次课会用到：字数本身带信息，")
print("  如果不管这件事，模型可能会靠「数长度」来偷懒。")

print("\n任务三：用 try/except 保护读取过程")
try:
    load_data("故意写错的路径.csv")
except FileNotFoundError:
    print("  路径写错时被 except 挡住了，程序没有崩")

print("\n任务四：把统计结果写进文件")
report_path = os.path.join(HERE, "result.txt")
with open(report_path, "w", encoding="utf-8") as f:
    f.write("语料统计报告\n")
    f.write("=" * 30 + "\n")
    f.write("总条数：%d\n" % len(data))
    f.write("正面：%d 条\n" % pos)
    f.write("负面：%d 条\n" % neg)
    f.write("正面占比：%.2f%%\n" % (pos / len(data) * 100))
    f.write("正面平均字数：%.1f\n" % avg_pos)
    f.write("负面平均字数：%.1f\n" % avg_neg)

print("  已写入：%s" % report_path)
with open(report_path, "r", encoding="utf-8") as f:
    print("\n文件内容如下：")
    for ln in f.read().splitlines():
        print("  " + ln)

print("\n" + "=" * 64)
print("第 6 次课结束，阶段一结束。")
print()
print("下一步：对照学习地图里的「语法覆盖清单」23 项逐条打勾，")
print("再过一遍「阶段一门禁」的六条门槛。全过了，就可以进第 7 次课。")
print("=" * 64)
