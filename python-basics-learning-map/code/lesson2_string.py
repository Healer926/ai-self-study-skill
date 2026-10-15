# -*- coding: utf-8 -*-
"""
第 2 次课 · 字符串加工

运行方式：
    python lesson2_string.py

本课不需要安装任何第三方库。
本课最核心的一句话：方法不会改变原字符串，必须用变量接住返回值。
"""

print("=" * 64)
print("第 2 次课 · 字符串加工")
print("=" * 64)

# ---------------------------------------------------------------- 1
print("\n【1】字符串是一串字符")
print("-" * 64)

text = "今天 天气不错"
print("内容：", text)
print("长度：", len(text), " ← 算上中间那个空格")

# 中文、英文、空格、标点、换行符，每个都各占一个位置。
# 所以 len() 数出来的不一定是"字数"。

# ---------------------------------------------------------------- 2
print("\n【2】转义字符")
print("-" * 64)

print("第一行\n第二行")        # \n 表示换行
print("姓名\t字数")            # \t 表示制表符，用来对齐
print("他说：\"可以\"")        # \" 在双引号字符串里表示一个双引号

# ---------------------------------------------------------------- 3
print("\n【3】五个核心方法")
print("-" * 64)

raw = "  这家酒店位置不错，服务也还行。  "

print("原字符串（用 repr 看清真实内容）：")
print("  ", repr(raw))
print()
print("strip() 去掉首尾空白：")
print("  ", repr(raw.strip()))
print("replace 换掉逗号：")
print("  ", raw.replace("，", ","))
print("split 按逗号切开：")
print("  ", raw.split("，"))
print("find 找「服务」在哪里：")
print("  ", raw.find("服务"))
print("find 找不存在的内容：")
print("  ", raw.find("早餐"), " ← -1 表示没找到，不是报错")
print("count 数「不错」出现几次：")
print("  ", raw.count("不错"))

print("\n五个方法的分工：")
print("  strip()   掐头去尾")
print("  replace() 换掉")
print("  split()   切开")
print("  find()    找位置")
print("  count()   数个数")

# ---------------------------------------------------------------- 4
print("\n【4】不可变性：方法不改变原字符串")
print("-" * 64)

raw = "  酒店  "
print("调用前：", repr(raw))
print("内存地址：", id(raw))

raw.strip()                      # ← 这一行什么都没干！
print("调用后（没接住返回值）：", repr(raw))
print("内存地址还是：", id(raw))

clean = raw.strip()              # ← 必须用变量接住
print("接住返回值后：", repr(clean))

print("\n当你看不出打印结果哪里不对时，就用 repr() 看一眼。")
print("它会原样显示空格和换行，藏不住。")

# ---------------------------------------------------------------- 5
print("\n【5】切分与拼回")
print("-" * 64)

line = "时间,地点,人物"
parts = line.split(",")
print("split 之后：", parts, "→", type(parts))

back = "｜".join(parts)
print("join 之后： ", back)

# split 和 join 是一对反操作，后面读 CSV 文件时每天都会用到。

# ---------------------------------------------------------------- 6
print("\n【6】清洗三步法")
print("-" * 64)

raw = "  环境很好！！！\n\n下次还来～  "
print("原始内容：", repr(raw))

# 第一步：去掉首尾的空白和换行
step1 = raw.strip()
print("第一步去首尾：", repr(step1))

# 第二步：去掉正文里的换行和空格
step2 = step1.replace("\n", "").replace(" ", "")
print("第二步去换行：", repr(step2))

# 第三步：去掉标点
step3 = step2.replace("！", "").replace("，", "").replace("。", "").replace("？", "").replace("～", "")
print("第三步去标点：", repr(step3))

print()
print("清洗结果：", step3)
print("有效字数：", len(step3))

print("\n注意第三步：五个 replace 串成一条长龙，很难看。")
print("先忍住 —— 第 5 次课学了循环，这一行会缩成两行，")
print("而且以后加多少标点都不用改结构。")

# ---------------------------------------------------------------- 7
print("\n【7】动手：清洗 5 条评论")
print("-" * 64)
print("下面这段代码是故意写得很啰嗦的。")
print("先感受一下「复制粘贴 5 遍」是什么滋味，第 3 次课会解决它。\n")

comments = [
    "  房间很大，很干净！  ",
    "服务态度好\n\n下次还来～",
    "位置偏，但是安静。  ",
    "  早餐一般般！！ ",
    "性价比高，推荐，推荐。",
]

# ---- 第 1 条 ----
c = comments[0]
c = c.strip().replace("\n", "").replace(" ", "")
c = c.replace("！", "").replace("，", "").replace("。", "").replace("？", "").replace("～", "")
print("1. " + c + "   → 有效字数 " + str(len(c)))

# ---- 第 2 条（几乎一样的代码，又抄了一遍）----
c = comments[1]
c = c.strip().replace("\n", "").replace(" ", "")
c = c.replace("！", "").replace("，", "").replace("。", "").replace("？", "").replace("～", "")
print("2. " + c + "   → 有效字数 " + str(len(c)))

# ---- 第 3 条（还是抄）----
c = comments[2]
c = c.strip().replace("\n", "").replace(" ", "")
c = c.replace("！", "").replace("，", "").replace("。", "").replace("？", "").replace("～", "")
print("3. " + c + "   → 有效字数 " + str(len(c)))

# ---- 第 4 条（继续抄）----
c = comments[3]
c = c.strip().replace("\n", "").replace(" ", "")
c = c.replace("！", "").replace("，", "").replace("。", "").replace("？", "").replace("～", "")
print("4. " + c + "   → 有效字数 " + str(len(c)))

# ---- 第 5 条（抄得手都酸了）----
c = comments[4]
c = c.strip().replace("\n", "").replace(" ", "")
c = c.replace("！", "").replace("，", "").replace("。", "").replace("？", "").replace("～", "")
print("5. " + c + "   → 有效字数 " + str(len(c)))

print("\n" + "=" * 64)
print("上面 5 条评论，每条都抄了一模一样的 3 行代码。")
print("如果换成 1000 条呢？")
print("把这个问题记住，第 3 次课第一件事就是解决它。")
print("=" * 64)
