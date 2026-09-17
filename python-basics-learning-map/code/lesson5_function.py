# -*- coding: utf-8 -*-
"""
第 5 次课 · 循环与函数

运行方式：
    python lesson5_function.py

本课不需要安装任何第三方库。
本课把前面散落的操作收拢成函数，并且要揭晓第 4 次课那个看不懂的 lambda。
"""

print("=" * 64)
print("第 5 次课 · 循环与函数")
print("=" * 64)

# ---------------------------------------------------------------- 1
print("\n【1】while：条件为真就一直做")
print("-" * 64)

n = 3
print("倒计时开始：")
while n > 0:
    print("  倒计时 %d" % n)
    n = n - 1          # ← 少了这一行就是死循环
print("  结束")

print("\nfor 是「把一队东西挨个过一遍」，while 是「只要条件成立就一直做」。")
print("如果程序卡住不动了，在终端按 Ctrl + C 中断它。")

# ---------------------------------------------------------------- 2
print("\n【2】break 与 continue")
print("-" * 64)

print("break：遇到 5 就跳出整个循环")
for i in range(1, 10):
    if i == 5:
        break
    print("  %d" % i, end="")
print()

print("\ncontinue：遇到偶数就跳过本次，下一趟继续")
for i in range(1, 6):
    if i % 2 == 0:
        continue
    print("  %d" % i, end="")
print()

print("\n区别记牢：break 是不干了，continue 是这一趟跳过、下一趟继续。")

# ---------------------------------------------------------------- 3
print("\n【3】range 的三种用法")
print("-" * 64)

print("range(5)        →", list(range(5)), "     从 0 开始，不含 5")
print("range(2, 6)     →", list(range(2, 6)), "        从 2 开始，不含 6")
print("range(0, 10, 2) →", list(range(0, 10, 2)), " 步长 2")

print("\n和切片的口诀一样：左边含、右边不含。")
print("这个规则在 Python 里反复出现，记住一次管用到处。")

# ---------------------------------------------------------------- 4
print("\n【4】循环嵌套：打印一张对齐的表")
print("-" * 64)

for i in range(1, 4):
    for j in range(1, 4):
        print("%d×%d=%d" % (i, j, i * j), end="\t")
    print()     # 一行结束后换行

# ---------------------------------------------------------------- 5
print("\n【5】函数：把一段活儿打包")
print("-" * 64)


def clean(text):
    """把评论清洗成只剩文字"""
    text = text.strip()
    for ch in "！，。？～\n ":
        text = text.replace(ch, "")
    return text


print("干净输入：", clean("  房间很大！！  "))
print("带换行：  ", clean("服务不错\n\n下次还来～"))

print("\n第 2 次课那五个 replace 串成的长龙，现在变成了三行。")
print("以后想再加标点，只要往那个字符串里塞一个字符就行，代码结构完全不用动。")

# ---------------------------------------------------------------- 6
print("\n【6】参数与默认值 —— 顺便揭晓第 4 次课的 lambda")
print("-" * 64)


def count_words(text, top=3):
    """统计词频，返回出现次数最多的 top 个词"""
    freq = {}
    for w in text.split():
        freq[w] = freq.get(w, 0) + 1
    return sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:top]


sample = "房间很大 服务不错 房间干净 价格合理 服务不错 房间很大 房间很大"
print("默认看前 3 个：", count_words(sample))
print("指定看前 2 个：", count_words(sample, top=2))

print("\n现在揭晓那个 lambda。它就是一个没起名字的临时小函数：")


def get_count(kv):
    """正式版：拿到一项，返回它的第 2 个值（次数）"""
    return kv[1]


freq = {"房间": 5, "服务": 3, "干净": 2}
print("  用正式函数排序：", sorted(freq.items(), key=get_count, reverse=True))
print("  用 lambda 排序：", sorted(freq.items(), key=lambda kv: kv[1], reverse=True))
print("  两行结果完全一样。")
print("\n所以 lambda kv: kv[1] 读作：拿一个 kv，返回 kv[1]。")
print("它等于 def 了一个只做这一件事的函数，只是懒得给它起名字。")

# ---------------------------------------------------------------- 7
print("\n【7】作用域：函数里的变量外面取不到")
print("-" * 64)


def demo():
    inside = "我在函数里"
    print("  函数内部能看到：", inside)


demo()

try:
    print(inside)
except NameError as e:
    print("  函数外部取它 → 报错:", e)

print("\n这不是限制，是保护。")
print("函数里的变量不外泄，意味着你改一个函数不会碰坏另一个函数。")

# ---------------------------------------------------------------- 8
print("\n【8】为什么要有函数：对比第 2 次课")
print("-" * 64)

comments = ["  房间很大！！ ", "服务不错\n", " 位置偏。 "]

print("第 2 次课：清洗 5 条要复制 5 遍代码。")
print("现在：")
for c in comments:
    print("  " + clean(c))

print("\n价值在于：清洗规则放在一处。")
print("哪天发现还要去掉省略号，只要改 clean 一个地方，")
print("5 条、5000 条同时生效。")

# ---------------------------------------------------------------- 9
print("\n【9】动手：搭一条分析流水线")
print("-" * 64)

comments = [
    "  房间很大，很干净！！  ",
    "服务态度好\n\n下次还来～",
    "位置偏，但是安静。  ",
    "  早餐一般般！！ ",
    "性价比高，推荐，推荐。",
]


def split_words(text):
    """把文本切成词的列表，这里先按空格切"""
    return text.split()


def word_freq(words, top=3):
    """统计词频，返回前 top 名"""
    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1
    return sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:top]


def analyze(text):
    """把清洗、切词、统计串成一条流水线"""
    cleaned = clean(text)
    words = split_words(cleaned)
    return cleaned, word_freq(words)


print("任务：把 5 条评论全部跑一遍\n")
for i, c in enumerate(comments, 1):
    cleaned, top = analyze(c)
    print("%d. 清洗后：%s" % (i, cleaned))
    if len(top) == 1 and top[0][1] == 1:
        print("   高频词：（整句被当成了 1 个词 —— 清洗时把空格也去掉了，split() 无从下手）")
    else:
        print("   高频词：%s" % (top,))

print("\n注意上面每一行都显示「整句被当成了 1 个词」。")
print("因为 clean() 把空格也删了，而 split() 默认按空格切。")
print("中文分词需要专门的工具，那是第 8 次课的内容。")
print("但整条流水线的结构（清洗 → 切词 → 统计）已经成型了。")

print("\n这四个函数就是 AI 阶段预处理流水线的雏形。")
print("第 6 次课把数据源从「写死在代码里」换成「从真实文件读」，逻辑不用改。")

print("\n" + "=" * 64)
print("第 5 次课结束。课后作业：")
print("  1. 把第 4 次课的词频统计改写成函数，支持自定义要取的词数")
print("  2. 用循环嵌套打印一张 9×9 乘法表，要求列对齐")
print("  3. 思考题：这 5 条评论写在代码里。要处理 7765 条存在文件里的，怎么办？")
print("=" * 64)
