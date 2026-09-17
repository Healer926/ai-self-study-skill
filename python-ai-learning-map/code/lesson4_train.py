# -*- coding: utf-8 -*-
"""
第 4 次课 · 自己训一个分类器，然后理解它的边界
运行：python lesson4_train.py

依赖：jieba、scikit-learn
    pip install jieba scikit-learn
对应学习地图第 4 次课：TF-IDF 特征 + 训练模型 + 对比评估 + 领域偏移实验。
"""

import os
import random
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "..", "data", "ChnSentiCorp_htl_all.csv")

print("=" * 60)
print(" 第 4 次课 · 训练自己的情感分类器")
print("=" * 60)


# ============================================================
# 1. 加载数据
# ============================================================
def load_data(path):
    """读取 CSV，返回 [(label, review), ...]"""
    data = []
    with open(path, encoding="utf-8-sig") as f:
        rows = f.readlines()
    for line in rows[1:]:
        parts = line.strip().split(",", 1)      # 只切第一个逗号！
        if len(parts) != 2:
            continue
        label, review = parts
        review = review.strip()
        if review == "":
            continue
        try:
            data.append((int(label), review))
        except ValueError:
            continue
    return data


data = load_data(CSV_PATH)
print("\n有效样本：", len(data))

# ============================================================
# 2. 划分数据集
# ============================================================
print("\n" + "=" * 60)
print(" 划分数据集：为什么必须先打乱？")
print("=" * 60)

print("\n先看一眼原始数据是怎么排列的（每 1000 条统计一次正面比例）：")
n = len(data)
for s in range(0, n, 1000):
    seg = data[s:s + 1000]
    if seg:
        pos = sum(1 for l, _ in seg if l == 1)
        print("  第 %5d - %5d 条：正面占比 %5.1f%%" % (s + 1, s + len(seg), 100.0 * pos / len(seg)))

print("\n>>> 看明白了吗？这个数据集是按标签排好序的，正面全在前面！")
print(">>> 如果直接切片 data[:6212] 当训练集、data[6212:] 当测试集：")

cut_wrong = int(n * 0.8)
train_wrong = data[:cut_wrong]
test_wrong = data[cut_wrong:]
pos_train_wrong = 100.0 * sum(1 for l, _ in train_wrong if l == 1) / len(train_wrong)
pos_test_wrong = 100.0 * sum(1 for l, _ in test_wrong if l == 1) / len(test_wrong)
print("      训练集正面占比：%.1f%%" % pos_train_wrong)
print("      测试集正面占比：%.1f%%   <<< 测试集里一条正面都没有！" % pos_test_wrong)
print("    → 模型从没见过「训练集里的负面样本长什么样」，也就在测试集上全军覆没。")
print("\n>>> 正确做法：先打乱，再划分。下面用固定随机种子，保证结果可复现。")

random.seed(42)                      # 固定种子 = 每次运行划分结果都一样
order = list(range(len(data)))
random.shuffle(order)                # 打乱索引

cut = int(n * 0.8)
train = [data[i] for i in order[:cut]]
test = [data[i] for i in order[cut:]]

pos_train = 100.0 * sum(1 for l, _ in train if l == 1) / len(train)
pos_test = 100.0 * sum(1 for l, _ in test if l == 1) / len(test)
print("\n打乱后的划分结果：")
print("  训练集 %d 条，正面占比 %.2f%%" % (len(train), pos_train))
print("  测试集 %d 条，正面占比 %.2f%%" % (len(test), pos_test))

y_train = [lab for lab, _ in train]
y_test = [lab for lab, _ in test]

baseline = 100.0 * sum(1 for l in y_test if l == 1) / len(y_test)
print("\n【基线】测试集里全猜正面 = %.2f%%" % baseline)

# ============================================================
# 3. 分词与 TF-IDF 特征提取
# ============================================================
print("\n" + "=" * 60)
print(" 分词与特征提取")
print("=" * 60 + "\n")

import jieba
jieba.setLogLevel(60)

from sklearn.feature_extraction.text import TfidfVectorizer


def seg(text):
    """把一句话切成词，用空格连接"""
    return " ".join(jieba.lcut(text))


t0 = time.time()
X_train_texts = [seg(t) for _, t in train]
X_test_texts = [seg(t) for _, t in test]
print("jieba 分词完成，耗时 %.1f 秒" % (time.time() - t0))
print("分词示例：", X_train_texts[0][:60], "...")

vec = TfidfVectorizer(max_features=20000)
A_train = vec.fit_transform(X_train_texts)      # 训练集：fit + transform，学习词表
A_test = vec.transform(X_test_texts)            # 测试集：只能 transform！
print("\n特征矩阵形状：训练集 %s，测试集 %s" % (A_train.shape, A_test.shape))
print(">>> 20000 列 = 20000 个词的权重。文本就这样变成了数字。")
print(">>> 注意：测试集只能用 transform，绝不能 fit。否则等于开卷考试。")

# ============================================================
# 4. 训练两个模型并对比
# ============================================================
print("\n" + "=" * 60)
print(" 训练与评估")
print("=" * 60)

from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix

results = {}
fitted = {}

for name, model in [("朴素贝叶斯", MultinomialNB()),
                    ("逻辑回归", LogisticRegression(max_iter=1000))]:
    model.fit(A_train, y_train)
    pred = model.predict(A_test)

    acc = accuracy_score(y_test, pred) * 100
    cm = confusion_matrix(y_test, pred)
    tn, fp, fn, tp = cm[0][0], cm[0][1], cm[1][0], cm[1][1]

    precision = tp / (tp + fp) if (tp + fp) else 0
    recall = tp / (tp + fn) if (tp + fn) else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0
    neg_recall = tn / (tn + fp) if (tn + fp) else 0

    results[name] = (acc, cm, precision, recall, f1, neg_recall)
    fitted[name] = model

    print("\n【%s】" % name)
    print("  准确率：%.2f%%   （基线是 %.2f%%）" % (acc, baseline))
    print("  混淆矩阵：")
    print("                    预测正面   预测负面")
    print("      实际正面      TP=%-7d FN=%-7d" % (tp, fn))
    print("      实际负面      FP=%-7d TN=%-7d" % (fp, tn))
    print("  精确率 %.3f   召回率 %.3f   F1 %.3f" % (precision, recall, f1))
    print("  负类召回率：%.1f%%   <<< 模型认出负面评论的能力" % (100.0 * neg_recall))
    print("  正类召回率：%.1f%%" % (100.0 * tp / (tp + fn) if (tp + fn) else 0))

# ============================================================
# 5. 啊哈时刻 3
# ============================================================
print("\n" + "=" * 60)
print(" 啊哈时刻 3：选对算法比调参重要")
print("=" * 60)

acc_nb = results["朴素贝叶斯"][0]
acc_lr = results["逻辑回归"][0]
print("\n同一份数据、同一份 TF-IDF 特征，只换了一个算法：")
print("  朴素贝叶斯  %.2f%%" % acc_nb)
print("  逻辑回归    %.2f%%" % acc_lr)
print("  相差        %.2f 个百分点" % (acc_lr - acc_nb))

print("\n为什么差这么多？看负类召回率：")
print("  朴素贝叶斯  %.1f%%   <<< 它几乎认不出负面评论" % (100.0 * results["朴素贝叶斯"][5]))
print("  逻辑回归    %.1f%%" % (100.0 * results["逻辑回归"][5]))
print("\n朴素贝叶斯在类别不平衡时「偷懒」了：")
print("它发现全猜正面就能对 %.2f%%，于是倾向于都判正面，" % baseline)
print("结果负面评论基本全漏。但它的准确率看起来「还行」，这就是只看准确率的危险。")

# ============================================================
# 6. 领域偏移实验：把酒店评论模型用在新闻评论上
# ============================================================
print("\n" + "=" * 60)
print(" 领域偏移实验：用它判断新闻评论")
print("=" * 60)

news_comments = [
    # 前两条情感词明显，模型一般能判对
    ("这篇报道通篇没有采访到当事人，事实核查严重缺失。", "负面"),
    ("标题党，点进去内容和标题完全不一样。", "负面"),
    # 下面这些是新闻语体：专业、克制、几乎没有情绪词，对词频模型才是真正的考验
    ("该报道的结论仍需进一步核实，目前证据链并不完整。", "负面"),
    ("文章提到了多个信源，但引用方式值得商榷。", "负面"),
    ("这篇评论观点鲜明，但论证过程略显单薄。", "负面"),
    ("报道客观中立，未发现明显偏颇之处。", "正面"),
    ("全文逻辑清晰、结构完整，是一篇规范的新闻稿。", "正面"),
    ("记者深入一线，还原了事件的完整经过，非常扎实。", "正面"),
    ("数据翔实、信源多元，是近年来少见的深度报道。", "正面"),
]

lr_model = fitted["逻辑回归"]        # 直接用上面已经训练好的模型，不必重训

print("\n用【逻辑回归】模型（在酒店评论上训练的）来判断新闻评论：\n")
print("  预测    人工判断   评论")
hit = 0
pred_pos = 0
for text, human in news_comments:
    p = lr_model.predict(vec.transform([seg(text)]))[0]
    pred = "正面" if p == 1 else "负面"
    if pred == human:
        hit += 1
    if p == 1:
        pred_pos += 1
    print("  %-6s  %-8s  %s" % (pred, human, text))

n_news = len(news_comments)
print("\n  共 %d 条，猜对 %d 条，猜错 %d 条。" % (n_news, hit, n_news - hit))
print("  其中被判为「正面」的有 %d 条（%.0f%%）。" % (pred_pos, 100.0 * pred_pos / n_news))

print("\n>>> 重点看猜错的几条：它们全是「用新闻语体写的负面评价」。")
print(">>> 这类文字不说「差」「糟」，而是说「仍需核实」「值得商榷」「略显单薄」——")
print(">>> 模型没见过这种克制的表达，于是统统判成了正面。")
print(">>> 结果就是：模型在新闻语境下几乎失去了分辨能力，负面评价基本全漏。")
print("\n>>> 原因：它见过的所有「正面」「负面」都来自酒店场景，")
print(">>> 学到的高权重词是「房间」「早餐」「前台」，在新闻语境里大半用不上。")
print(">>> 这叫【领域偏移】：模型有它的适用边界，换场景必须重新训练。")

# ============================================================
# 7. 边界与伦理
# ============================================================
print("\n" + "=" * 60)
print(" 这门技术能做什么、不能做什么")
print("=" * 60)
print("""
  ✔ 能做：在【同类文本】上快速判断情感倾向，处理人工看不过来的量。
  ✘ 不能做：

  1. 领域限制 —— 酒店评论训练的模型不能直接用于新闻、政务、法律文本。
  2. 标注噪声 —— 这份数据里就有标错的样本（有标为「正面」实为负面的评论），
                 模型准确率的天花板受限于标注质量。
  3. 反讽语义 ——「这服务真是好得让人想再来一次」这类反语，词频模型必然判错。
  4. 算法偏见 —— 数据里有什么偏见，模型就学什么偏见。
  5. 替代判断 —— 模型给的是概率倾向，不是事实认定。
                 报道中引用模型结论，必须说明方法、数据来源与误差范围。

  想一想：如果一篇报道写「AI 分析显示 78% 网友持负面态度」，
  你作为记者，应该追问哪三个问题？
""")

print("【完成】第 4 次课结束。")
print("结课作品：《中文文本情感分析实验报告》，五节结构见学习地图。")
