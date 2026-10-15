# -*- coding: utf-8 -*-
"""
第 1 次课 · 起步与环境

运行方式：
    python lesson1_intro.py

本课不需要安装任何第三方库，装好 Python 就能跑。
"""

print("=" * 64)
print("第 1 次课 · 起步与环境")
print("=" * 64)

# ---------------------------------------------------------------- 1
print("\n【1】变量：给数据贴个标签")
print("-" * 64)

title = "学校新增三个自习室"
words = 18
is_headline = True

print("标题是：    ", title)
print("字数是：    ", words)
print("是不是头条：", is_headline)
print("words 是什么类型？", type(words))

# 变量不是"盒子里的东西"，而是贴在盒子上的标签。
# 上面三个变量分别装了文字、整数、真假值。

# ---------------------------------------------------------------- 2
print("\n【2】四种基本类型")
print("-" * 64)

count = 18          # int   整数
score = 4.5         # float 小数
headline = "新闻标题"  # str   字符串（文字的统称）
flag = True         # bool  真或假

print("count  =", count,   "→", type(count))
print("score  =", score,   "→", type(score))
print("headline =", headline, "→", type(headline))
print("flag   =", flag,    "→", type(flag))

print("\n后面所有 Python 知识，都是在这四种类型上做文章。")

# ---------------------------------------------------------------- 3
print("\n【3】命名规范：三天后还能看懂")
print("-" * 64)

author_name = "马旭英"      # 好：一眼知道装的是什么
a1 = "马旭英"               # 坏：三天后你自己也想不起来

print("推荐写法： author_name =", author_name)
print("不推荐：   a1 =", a1)

# 三条硬规则：
#   1. 只能是字母、数字、下划线
#   2. 不能以数字开头
#   3. 区分大小写（Name 和 name 是两个不同的变量）

# ---------------------------------------------------------------- 4
print("\n【4】print 的三个细节")
print("-" * 64)

print("字数", 18)              # 逗号会自动补一个空格
print("字数" + str(18))        # 加号要求两边都是字符串，所以 18 要先转成 "18"
print("字数", 18, sep="：")     # sep 指定分隔符

# 如果忘了 str() 转换，会报：
# TypeError: can only concatenate str (not "int") to str

# ---------------------------------------------------------------- 5
print("\n【5】f-string：最省事的拼接方式")
print("-" * 64)

place = "图书馆"
people = 300

print(f"{place}今天有 {people} 人入馆")

# 记住这个写法：字符串前面加 f，变量用花括号包起来。
# 它比加号省事，而且数字不用手动转换。

# ---------------------------------------------------------------- 6
print("\n【6】索引与切片：取出字符串里的某几个字")
print("-" * 64)

headline = "学校新增三个自习室"

print("完整标题：", headline)
print("长度：    ", len(headline))
print("第 1 个字：", headline[0])       # 从 0 开始数，不是 1
print("前 2 个字： ", headline[:2])      # 取 0、1 号位，不含 2
print("第 3-5 个字：", headline[2:5])    # 取 2、3、4 号位，不含 5
print("最后一个字：", headline[-1])      # 倒数第一个

print("\n切片口诀：左边含、右边不含。")
print("这条规则以后切分数据集时还会再遇到一次。")

# ---------------------------------------------------------------- 7
print("\n【7】input()：让程序问你")
print("-" * 64)

# 把下面这行改成 True，程序就会真的停下来等你用键盘输入。
# 直接运行脚本时保持 False，否则会卡在这里等输入。
USE_REAL_INPUT = False

if USE_REAL_INPUT:
    place = input("请输入地点：")
    n = int(input("几条评论？"))     # 想当数字用，必须先 int() 转换
    print(f"地点已记录：{place}")
    print(f"评论数的两倍是：{n * 2}")
else:
    print("当前是演示模式（USE_REAL_INPUT = False），下面用固定值演示同样的逻辑：")

    place = "校图书馆"              # 假装这是用户输进来的
    n = 5                          # input() 拿到的是字符串，所以真实代码里要写 int(input(...))

    print(f"  地点已记录：{place}")
    print(f"  评论数的两倍是：{n * 2}")

print("\n一个必须记住的坑：input() 拿到的永远是字符串。")

# ---------------------------------------------------------------- 8
print("\n【8】动手：新闻导语生成器")
print("-" * 64)

when = "9 月 17 日上午"
where = "校图书馆"
who = "校学生会"
what = "启动了为期一周的读书节"

lede = f"{when}，{where}，{who}{what}。"
print("生成的导语：")
print(" ", lede)

# 挑战：把上面四个变量改成从 input() 读进来，
# 这个生成器就能反复使用了。

print("\n" + "=" * 64)
print("第 1 次课结束。记得做课后作业：")
print("  1. 用变量做一张自己的「个人信息卡」")
print("  2. 把导语生成器改成用 input() 提问的版本")
print("  3. 想一下：\"18\" 和 18 是同一个东西吗？")
print("=" * 64)
