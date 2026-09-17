# 配套代码说明

这里是学习地图四次课的完整可运行代码。文档里的代码是分散的片段，这些脚本是能直接跑通的完整版本。

## 一、先装依赖

```bash
pip install jieba snownlp scikit-learn matplotlib
```

如果下载慢，加国内镜像：

```bash
pip install jieba snownlp scikit-learn matplotlib -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> 第 1 课不需要任何第三方库，装好 Python 就能跑。

## 二、文件清单

| 文件 | 对应课次 | 依赖 | 会产出什么 |
| --- | --- | --- | --- |
| `check_env.py` | **开课前体检** | 无（缺库也能跑） | 控制台输出：环境自检报告 |
| `lesson1_clean.py` | 第 1 次课 | 无 | 控制台输出：评论清洗与排序结果 |
| `lesson2_load.py` | 第 2 次课 | matplotlib | `label_distribution.png` 标签分布图 |
| `lesson3_snownlp.py` | 第 3 次课 | snownlp | `snownlp_predictions.csv` 逐条预测结果 |
| `lesson4_train.py` | 第 4 次课 | jieba、scikit-learn | 控制台输出：模型对比 + 领域偏移实验 |

## 三、怎么运行

**第 0 步，先做环境体检。** 这个脚本会检查 Python 版本、四个第三方库、数据文件完整性、中文字体、以及 SnowNLP 能不能真正跑出结果。哪一项没过，它会直接告诉你缺什么、怎么补。

```bash
cd code
python check_env.py
```

体检通过后再依次运行四次课的脚本：

```bash
python lesson1_clean.py
python lesson2_load.py
python lesson3_snownlp.py
python lesson4_train.py
```

脚本内部用相对自身位置的方式定位数据文件，所以在任何目录下运行都能找到 `../data/ChnSentiCorp_htl_all.csv`，不用手动改路径。

## 四、运行耗时参考

| 脚本 | 耗时 | 说明 |
| --- | --- | --- |
| `check_env.py` | 约 1 秒 | 环境体检，开课前跑一次 |
| `lesson1_clean.py` | 不到 1 秒 | 纯字符串操作 |
| `lesson2_load.py` | 约 5 秒 | 主要是 matplotlib 首次加载 |
| `lesson3_snownlp.py` | 约 50 秒 | SnowNLP 逐条预测 1553 条，约 26 毫秒/条 |
| `lesson4_train.py` | 约 15 秒 | jieba 分词全量约 6 秒 + 训练两次 |

## 五、实测基准数据（可以对答案）

统一口径：7765 条样本，随机划分 8:2，`random.seed(42)`，测试集 1553 条。

| 方法 | 准确率 | 负类召回 | 混淆矩阵 `[[TN,FP],[FN,TP]]` |
| --- | --- | --- | --- |
| 多数类基线（全猜正面） | 68.38% | 0% | — |
| SnowNLP 现成模型 | 71.41% | 98.2% | `[[482, 9], [435, 627]]` |
| 自训 · 朴素贝叶斯 | 76.75% | 27.5% | `[[135, 356], [5, 1057]]` |
| 自训 · 逻辑回归 | 86.67% | 72.5% | `[[356, 135], [72, 990]]` |

> 你的运行结果应该和上面一致。如果差得比较多，先检查是不是改了随机种子或者划分比例。

领域偏移实验（9 条新闻评论）：猜对 6 条、猜错 3 条，其中 7 条被判成正面。猜错的 3 条都是新闻语体的负面评价。

## 六、两个必须注意的坑

### 1. `split(",")` 会静默损坏 25.8% 的数据

数据集里有 2000 行（25.8%）的评论正文本身含逗号。用 `split(",")` 拆分会把它们拆坏，而且**程序不会报错**：

```python
line = '1,"距离川沙公路较近,但是公交指示不对,建议用别的路线."'

line.split(",")      # 拆成 4 段，数据全乱
line.split(",", 1)   # 拆成 2 段，正确
```

`lesson2_load.py` 会把这两种写法的损坏行数都打印出来，亲眼看一下更直观。

### 2. 必须先打乱再划分

这个数据集是**严格按标签排序**的：前 5000 条全是正面，6001 条之后全是负面。

如果直接 `data[:6212]` 当训练集、`data[6212:]` 当测试集，结果会是：

```
训练集正面占比 85.7%，测试集正面占比 0.0%
→ 模型在测试集上准确率 0%，彻底失效
```

所以必须 `random.shuffle` 后再划分，并固定 `random.seed(42)` 保证结果可复现。`lesson4_train.py` 开头会先把这个对比打印出来。

## 七、常见问题

**Q：中文输出成乱码怎么办？**

Windows 的 cmd 有时会出现。用 VS Code 的终端、或 Windows Terminal 一般正常。若仍然乱码，运行前设置：

```bash
set PYTHONIOENCODING=utf-8     # Windows cmd
export PYTHONIOENCODING=utf-8   # Git Bash / macOS
```

**Q：图表里的中文显示成方块？**

`lesson2_load.py` 里已经设置了：

```python
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS"]
```

Windows 用 SimHei；macOS 如果没有 SimHei 会自动回退到 Arial Unicode MS。

**Q：想改数据集大小或划分比例？**

改 `lesson3_snownlp.py` / `lesson4_train.py` 里的 `cut = int(len(data) * 0.8)`。但改完之后数字就会和上面对不上了，记得在实验报告里注明。
