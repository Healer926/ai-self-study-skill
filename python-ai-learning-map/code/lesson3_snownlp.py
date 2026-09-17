# -*- coding: utf-8 -*-
"""
第 3 次课 · 用现成模型做情感分析
运行：python lesson3_snownlp.py

依赖：snownlp
    pip install snownlp
    （若下载慢，加国内镜像：pip install snownlp -i https://pypi.tuna.tsinghua.edu.cn/simple）
对应学习地图第 3 次课：第三方库调用 + 批量预测 + 混淆矩阵与四个指标。
"""

import os
import csv
import time
import random

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "..", "data", "ChnSentiCorp_htl_all.csv")

print("=" * 56)
print(" 第 3 次课 · 用现成模型（SnowNLP）做情感分析")
print("=" * 56)

# ============================================================
# 上半场 1. 调用现成模型：先试一条
# ============================================================
print("\n【上半场 1】先对单条评论试一下\n")

from snownlp import SnowNLP

demo = [
    "房间很大，很干净，服务态度也好",
    "空调不制冷，投诉也没人管",
    "还行吧，凑合住一晚",
]

for text in demo:
    score = SnowNLP(text).sentiments
    tag = "正面" if score >= 0.5 else "负面"
    print("  %.3f  %s  | %s" % (score, tag, text))

print("\n>>> s.sentiments 返回 0~1 的分数，越接近 1 越正面。")
print(">>> 注意「还行吧，凑合住一晚」这种中性表达，模型也得硬选一个。")

# ============================================================
# 上半场 2. 加载数据并划分（随机 + 固定种子，保证可复现）
# ============================================================
print("\n【上半场 2】加载数据并划分\n")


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
print("有效样本：", len(data))

# 固定的随机划分方式 —— 必须打乱，不能直接对半切
random.seed(42)
order = list(range(len(data)))
random.shuffle(order)
cut = int(len(data) * 0.8)
train = [data[i] for i in order[:cut]]
test = [data[i] for i in order[cut:]]

print("训练集：", len(train), "条")
print("测试集：", len(test), "条")

y_test = [lab for lab, _ in test]
baseline = 100.0 * sum(1 for l in y_test if l == 1) / len(y_test)
print("\n【基线】测试集里全猜正面 = %.2f%%" % baseline)
print(">>> 这个数字要记住。任何模型的准确率都必须和它比。")

# ============================================================
# 上半场 3. 批量预测
# ============================================================
print("\n【上半场 3】批量预测整个测试集\n")


def predict(text):
    """返回 (预测类别, 情感分数)"""
    try:
        score = SnowNLP(text).sentiments
    except Exception:
        score = 0.5                    # 遇到异常文本，返回中性分兜底
    return (1 if score >= 0.5 else 0), score


t0 = time.time()
results = []
correct = 0

for i, (true_label, review) in enumerate(test):
    pred, score = predict(review)
    results.append((true_label, pred, round(score, 3)))
    if pred == true_label:
        correct += 1
    if (i + 1) % 400 == 0:             # 进度提示
        print("  已处理 %d / %d ..." % (i + 1, len(test)))

elapsed = time.time() - t0
acc = 100.0 * correct / len(test)
print("\n准确率：%.2f%%" % acc)
print("耗时：%.1f 秒（平均每条 %.1f 毫秒）" % (elapsed, elapsed * 1000 / len(test)))
print(">>> 换算一下：7765 条全量约需 %.1f 分钟。这就是推理成本。" % (elapsed / len(test) * 7765 / 60))

# ============================================================
# 下半场 4. 混淆矩阵：手算四个格子
# ============================================================
print("\n" + "=" * 56)
print("【下半场 4】混淆矩阵")
print("=" * 56 + "\n")

tp = fp = fn = tn = 0
for true_label, pred, _ in results:
    if true_label == 1 and pred == 1:
        tp += 1            # 真是正面，也判正面
    elif true_label == 0 and pred == 1:
        fp += 1            # 实为负面，误判成正面（误报）
    elif true_label == 1 and pred == 0:
        fn += 1            # 实为正面，漏判成负面（漏报）
    else:
        tn += 1            # 真是负面，也判负面

print("                预测正面   预测负面")
print("  实际正面      TP=%-7d FN=%-7d" % (tp, fn))
print("  实际负面      FP=%-7d TN=%-7d" % (fp, tn))

precision = tp / (tp + fp) if (tp + fp) else 0
recall = tp / (tp + fn) if (tp + fn) else 0
f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0

print("\n准确率 accuracy  = %.3f   （总共猜对了几成）" % (acc / 100))
print("精确率 precision = %.3f   （判为正面的里面，有几成确实是）" % precision)
print("召回率 recall    = %.3f   （真正面里，抓出来了几成）" % recall)
print("F1               = %.3f   （精确率与召回率的平衡分）" % f1)

n_pos_pred = tp + fp
print("\n它判为「正面」的比例：%.1f%%" % (100.0 * n_pos_pred / len(results)))
print("而测试集里真实的正面比例：%.1f%%" % baseline)
print(">>> 两个数字差得越远，说明模型的判断标准和我们的数据越不一致。")

# ============================================================
# 下半场 5. 啊哈时刻 2
# ============================================================
print("\n" + "=" * 56)
print(" 啊哈时刻 2：现成模型不一定好用")
print("=" * 56)
print("\nSnowNLP 准确率 %.2f%%，比「什么都不做」的基线 %.2f%%" % (acc, baseline))
print("只高出 %.2f 个百分点。" % (acc - baseline))
print("\n原因：SnowNLP 的情感模型是在【购物评论】语料上训练的，")
print("而我们的数据是【酒店评论】。这叫【领域不匹配】。")
print("它学到的词汇权重换一个场景就大半用不上了。")

# ============================================================
# 上半场 6. 把预测结果存成文件
# ============================================================
out_csv = os.path.join(HERE, "snownlp_predictions.csv")
with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["真实标签", "预测标签", "情感分数", "预测是否正确", "评论"])
    for (true_label, pred, score), (_, review) in zip(results, test):
        w.writerow([true_label, pred, score, "对" if true_label == pred else "错", review])

print("\n预测结果已保存：", os.path.normpath(out_csv))
print(">>> 打开这个文件，筛选「预测是否正确=错」的行，逐条读一读，")
print(">>> 试着归纳：模型到底错在哪一类文本上？这是课后作业。")

print("\n【完成】第 3 次课结束。")
