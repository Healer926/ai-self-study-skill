# -*- coding: utf-8 -*-
"""
第 4 次课 · 字典与集合

运行方式：
    python lesson4_dict.py

本课不需要安装任何第三方库。
本课是整条主线上最关键的一块：AI 阶段讲"文本怎么变成数字"，
核心手段就是词频统计，而词频统计的本质就是一个字典。
"""

print("=" * 64)
print("第 4 次课 · 字典与集合")
print("=" * 64)

# ---------------------------------------------------------------- 1
print("\n【1】字典：有名字的储物柜")
print("-" * 64)

comment = {"label": 1, "review": "房间很大很干净"}

print("整个字典：", comment)
print("取 review：", comment["review"])
print("取不存在的 score（用 get）：", comment.get("score"))
print("用 get 给个默认值：      ", comment.get("score", 0))

print("\n列表用位置取东西（titles[0]），字典用名字取东西（comment[\"review\"]）。")
print("名字比位置好记，这就是字典存在的意义。")

print("\n取值一定优先用 get()：")
try:
    print(comment["score"])
except KeyError as e:
    print("  直接方括号取不存在的键 → 报错:", e, "（程序会崩）")
print("  用 get 则只会安静地返回 None。")

# ---------------------------------------------------------------- 2
print("\n【2】增改与遍历")
print("-" * 64)

count = {}
print("空字典：", count)

count["酒店"] = 1
count["酒店"] = count["酒店"] + 1      # 改：在原来的基础上加 1
count["服务"] = 1                      # 加：这个键之前不存在

print("累加之后：", count)

print("\n遍历键：")
for key in count:
    print("  " + key)

print("遍历键和值（最常用）：")
for k, v in count.items():
    print("  %s 出现了 %d 次" % (k, v))

print("\ncount[\"酒店\"] = count[\"酒店\"] + 1 这句要读慢一点：")
print("  取出「酒店」现在的值，加 1，再存回「酒店」。")
print("  词频统计的核心就是这一句。")

# ---------------------------------------------------------------- 3
print("\n【3】嵌套字典：一条数据有多个字段")
print("-" * 64)

comments = [
    {"label": 1, "review": "很好"},
    {"label": 0, "review": "很差"},
]

for c in comments:
    print("  label=%d  review=%s" % (c["label"], c["review"]))

print("\n这正是 AI 阶段读语料时的数据结构：")
print("  每条数据是一个字典，有 label 和 review 两个字段。")
print("  第 6 次课会真正读到这样的数据。")

# ---------------------------------------------------------------- 4
print("\n【4】集合：自动去重的容器")
print("-" * 64)

words = ["好", "差", "好", "一般"]
print("原列表：", words)
print("转成集合：", set(words), " ← 重复的「好」只剩一个")

a = {"环境", "服务", "价格"}
b = {"服务", "价格", "位置"}
print("\na =", a)
print("b =", b)
print("交集 a & b =", a & b)
print("并集 a | b =", a | b)
print("差集 a - b =", a - b)

print("\n两个容易混的写法：")
print("  空集合写 set()，因为 {} 得到的是空字典。")
print("  {} 里是 键: 值 才是字典；{} 里是单个元素才是集合。")

# ---------------------------------------------------------------- 5
print("\n【5】条件判断")
print("-" * 64)

score = 8

if score >= 9:
    print("score = 8 → 强烈推荐")
elif score >= 6:
    print("score = 8 → 值得一看（走到了这一支）")
else:
    print("score = 8 → 建议绕开")

print()
if score >= 6 and score <= 9:
    print("score 在 6 到 9 之间")

if score < 6 or score > 9:
    print("score 不在推荐区间")
else:
    print("score 在推荐区间内")

print("\n两个高频错误：")
print("  if 行末尾忘写冒号 → SyntaxError")
print("  缩进没有对齐      → IndentationError")

# ---------------------------------------------------------------- 6
print("\n【6】词频统计：本课的核心套路")
print("-" * 64)

text = "房间很大 服务不错 房间干净"
words = text.split()
print("切词结果：", words)

# 写法一：用条件判断，最好懂
freq = {}
for w in words:
    if w in freq:              # 之前见过
        freq[w] = freq[w] + 1
    else:                      # 第一次见
        freq[w] = 1
print("\n写法一的结果：", freq)

# 写法二：用第 4 次课学的 get，省掉 if
freq2 = {}
for w in words:
    freq2[w] = freq2.get(w, 0) + 1
print("写法二的结果：", freq2)

print("\n写法一好在直白，写法二好在简短，两种都要会看。")
print("freq2.get(w, 0) 的意思是：取出 w 现在的次数，没有就当 0，然后加 1 存回去。")

# ---------------------------------------------------------------- 7
print("\n【7】找出最多的几个词")
print("-" * 64)

freq = {"房间": 5, "服务": 3, "干净": 2}

top = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
print("freq.items() 长这样：", list(freq.items()))
print("排序之后：", top)
print("取前两个：", top[:2])

print("\n这里的 lambda kv: kv[1] 你现在还写不出来，先照抄。")
print("它的意思是：按每一项的第 2 个值（也就是次数）来排。")
print("第 5 次课学了 def，你会立刻明白它到底是什么。")

# ---------------------------------------------------------------- 8
print("\n【8】动手：关键词词频统计器")
print("-" * 64)

comments = [
    "房间很大 服务不错",
    "位置偏远 交通不便",
    "服务不错 价格合理",
    "房间很大 价格合理",
    "早餐一般 服务不错",
    "交通不便 但是安静",
    "位置偏远 环境安静",
    "房间很大 干净整洁",
    "价格合理 推荐推荐",
    "服务不错 下次还来",
]

print("任务一：把 10 条评论拼成一段长文本并切词")
all_text = " ".join(comments)
all_words = all_text.split()
print("  总共切出 %d 个词" % len(all_words))

print("\n任务二：统计每个词出现的次数")
freq = {}
for w in all_words:
    freq[w] = freq.get(w, 0) + 1
print("  一共 %d 个不同的词" % len(freq))

print("\n任务三：找出出现次数最多的 3 个词")
top3 = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:3]
for w, n in top3:
    print("  %s：%d 次" % (w, n))

print("\n任务四：挑出出现次数 >= 3 的词")
hot = [w for w, n in freq.items() if n >= 3]
print("  " + "、".join(sorted(hot, key=lambda w: freq[w], reverse=True)))

print("\n把出现 3 次以上的词打印成一张表：")
for w in sorted(hot, key=lambda w: freq[w], reverse=True):
    print("  %-8s %d 次" % (w, freq[w]))

print("\n" + "=" * 64)
print("第 4 次课结束。课后作业：")
print("  1. 找 10 条真实评论，统计词频输出前 5 名")
print("  2. 用集合求正面评论和负面评论高频词的交集与差集")
print("  3. 思考题：\"房间很大\" 和 \"很大房间\" 统计时是两个不同的键，")
print("     但意思几乎一样。怎么让程序理解这一点？")
print("=" * 64)
