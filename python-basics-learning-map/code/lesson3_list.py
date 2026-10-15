# -*- coding: utf-8 -*-
"""
第 3 次课 · 列表与元组

运行方式：
    python lesson3_list.py

本课不需要安装任何第三方库。
本课要解决的问题：第 2 次课清洗 5 条评论复制了 5 遍代码。
"""

print("=" * 64)
print("第 3 次课 · 列表与元组")
print("=" * 64)

# ---------------------------------------------------------------- 1
print("\n【1】列表：一队排好的元素")
print("-" * 64)

titles = ["学校新增三个自习室", "图书馆延长开放时间", "食堂推出新菜单"]

print("整个列表：", titles)
print("第 1 个：  ", titles[0])
print("最后一个：", titles[-1])
print("长度：    ", len(titles))
print("前两个：  ", titles[0:2])

print("\n索引规则和字符串完全一样：从 0 开始数，切片左边含右边不含。")
print("注意 len 是 %d，但合法索引只有 0、1、2 —— 最大索引永远是 长度减 1。" % len(titles))

# ---------------------------------------------------------------- 2
print("\n【2】增删改")
print("-" * 64)

t = ["A", "B", "C"]
print("初始：        ", t)

t.append("D")
print("append(D)：   ", t, " ← 末尾追加")

t.insert(1, "X")
print("insert(1,X)： ", t, " ← 在 1 号位插入")

t.remove("B")
print("remove(B)：   ", t, " ← 按内容删除")

t[0] = "Z"
print("t[0] = Z：    ", t, " ← 按索引直接改")

last = t.pop()
print("pop()：       ", t, " 取出的元素是", last)

print("\n判断某个元素在不在列表里：")
print("  \"C\" in t →", "C" in t)
print("  \"Y\" in t →", "Y" in t)

# ---------------------------------------------------------------- 3
print("\n【3】排序：sort 与 sorted 的关键区别")
print("-" * 64)

titles = ["图书馆延长开放时间", "食堂新菜", "学校新增三个自习室"]
print("原列表：", titles)

titles.sort(key=len)
print("sort(key=len) 之后：", titles, " ← 就地排序，改变了自己")

backup = ["图书馆延长开放时间", "食堂新菜", "学校新增三个自习室"]
result = sorted(backup, key=len, reverse=True)
print("sorted(...) 之后原列表：", backup, " ← 没变")
print("sorted 返回的新列表：  ", result)

print("\nkey=len 的意思是「排序时按每个元素的长度来比」。")
print("不写它的话，中文字符串会按字符编码排序，结果几乎没意义。")

print("\n一个非常容易踩的坑：")
print("  print(titles.sort()) 会打印 None，因为 sort 不返回值。")

# ---------------------------------------------------------------- 4
print("\n【4】for 循环：不要再复制粘贴")
print("-" * 64)

comments = ["  房间很大  ", "服务不错", "位置偏"]

print("第 2 次课要复制 3 遍代码才能干完的活，现在只要 3 行：\n")
for c in comments:
    print("  " + c.strip())

print("\n以后不管 5 条还是 5 万条，代码都是这三行。")

# 对照一下第 2 次课的写法（下面这段是注释，不要执行）：
#   c = comments[0]
#   c = c.strip().replace("\n", "").replace(" ", "")
#   ...
#   c = comments[1]        ← 又抄一遍
#   ...

# ---------------------------------------------------------------- 5
print("\n【5】enumerate 与 zip")
print("-" * 64)

titles = ["A", "B", "C"]
print("enumerate 同时拿到序号和内容：")
for i, t in enumerate(titles, 1):       # 序号从 1 开始，默认从 0
    print("  第 %d 个：%s" % (i, t))

print("\nzip 把两个列表并排走：")
words = ["时间", "地点", "人物"]
values = ["9 月 17 日", "校图书馆", "校学生会"]
for w, v in zip(words, values):
    print("  %s：%s" % (w, v))

print("\nzip 在 AI 阶段很有用：把标签列表和文本列表配成对。")

# ---------------------------------------------------------------- 6
print("\n【6】列表推导式：把循环压成一行")
print("-" * 64)

titles = ["图书馆延长开放时间", "食堂新菜", "学校新增三个自习室"]

longs = [t for t in titles if len(t) > 5]
lengths = [len(t) for t in titles]

print("原列表：      ", titles)
print("筛出长度 > 5：", longs)
print("取出各长度：  ", lengths)

print("\n读法：对 titles 里的每一个 t，如果长度大于 5，就留下 t。")
print("从中间的 for 开始读，比从左往右读更容易懂。")

# ---------------------------------------------------------------- 7
print("\n【7】元组：不能改的列表")
print("-" * 64)

point = (3, 5)
print("元组：", point)
print("取第 1 个：", point[0])

try:
    point[0] = 8
except TypeError as e:
    print("想改它会报错：", e)

print("\n什么时候用元组？一组本来就不该被改的数据。")
print("比如一条评论的 (标签, 正文) —— 标签不应该被程序随手改掉。")

# ---------------------------------------------------------------- 8
print("\n【8】动手：标题清单排序筛选器")
print("-" * 64)

titles = [
    "学校新增三个自习室",
    "图书馆延长开放时间",
    "食堂新菜",
    "校运会明日开幕",
    "关于调整期末考试安排的通知",
    "社团招新",
    "全校停电通知",
    "新图书馆下月启用",
]

print("任务一：逐条打印标题和字数")
for i, t in enumerate(titles, 1):
    print("  %d. %s（%d 字）" % (i, t, len(t)))

print("\n任务二：筛出字数 >= 8 的标题")
longs = [t for t in titles if len(t) >= 8]
for t in longs:
    print("  " + t)

print("\n任务三：把筛出来的按字数从多到少排序")
for t in sorted(longs, key=len, reverse=True):
    print("  %d 字  %s" % (len(t), t))

print("\n任务四（挑战）：用 zip 把标题和作者配成对")
authors = ["记者甲", "记者乙", "记者丙", "记者丁"]
for t, a in zip(titles, authors):
    print("  %s —— %s" % (t, a))
print("  注意：两个列表长度不一样时，zip 会在短的那边停下。")

print("\n" + "=" * 64)
print("第 3 次课结束。课后作业：")
print("  1. 把上面四步整理成一个完整脚本，先清洗再筛选再排序")
print("  2. 用 zip 把标题和作者配成对打印")
print("  3. 思考题：要统计「哪个词出现了多少次」，列表够用吗？")
print("=" * 64)
