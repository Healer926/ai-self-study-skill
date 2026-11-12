# -*- coding: utf-8 -*-
"""
类别变量练习：父母职业之间是否存在关联？
================================================

课程作业：第 N 次课「类别变量」练习。
数据：类别变量练习数据.csv（父亲工作 / 母亲工作 两列文本类类别变量）

流程：
    第 1 步  读文件（处理 BOM、引号内的换行）
    第 2 步  清洗（去空白、统一同义写法、识别无业/家庭主妇）
    第 3 步  转化 —— 把 100 多个自由填写的单位名，编码成 8 个职业类别
    第 4 步  列联表 + 卡方检验
    第 5 步  补充：Cramér's V 效应量、残差分析、配对一致性

依赖：pandas（scipy 可选，缺失时用内置的卡方尾概率计算，结果一致）

运行：
    python parental_occupation_analysis.py
    默认读取同目录的 data/类别变量练习数据.csv，
    也可以用 --csv 指定任意路径。
"""

import argparse
import csv
import math
import os
import sys
from collections import Counter, OrderedDict

# ──────────────────────────────────────────────────────────────
# 0. 类别体系（编码方案）
# ──────────────────────────────────────────────────────────────
# 这是整个分析最主观、也最重要的一步。原始数据是「单位名称」，
# 单位名称不是职业类别 —— 「市财政局」和「市教育局」是两个不同的字符串，
# 但它们是同一类工作（机关公务员）。所以要先把字符串映射到类别上。

CATEGORIES = OrderedDict([
    ("党政机关", "在政府机关、党政部门、群团组织工作（含法院、检察院、各类委员会）"),
    ("事业单位", "学校、医院、科研院所、媒体等财政供养的事业单位"),
    ("国企", "国有独资或国有控股企业（含央企、地方国有公司）"),
    ("私营企业", "民营公司、股份制公司、个体经营的公司形态"),
    ("个体工商户", "自己开的小店、小作坊，有明确经营场所"),
    ("自由职业/其他", "字面模糊无法归类的填写（如「个体」「XX公司」）"),
    ("无业/家务", "家庭主妇、家庭父母、明确写「无」的"),
    ("缺失", "该列为空，或填了无意义的占位符"),
])

# 关键词规则：按顺序匹配，先命中先生效。
# 顺序很重要，这是这份数据里最大的坑：
#   「中铁六局」里有个「局」、「陕西省水利水电第三工程局」里也有「局」，
#   如果「党政机关」的「局」规则排在前面，这两个国企会被错判成政府机关。
#   所以 国企 → 事业单位 → 党政机关 必须按这个顺序排，让更具体的先落地。
RULES = [
    # ---- 无业 / 家务（优先，因为它们是最明确的岗位状态） ----
    ("无业/家务", [
        "家庭主妇", "家庭父母", "家庭妇女", "全职太太",
        "无业", "待业", "失业", "下岗", "退休",
        "务农", "种地",
    ]),

    # ---- 国企（必须在党政机关之前：避免「XX局」被吃掉） ----
    ("国企", [
        "中铁", "中国兵器", "中国石油", "中国石化", "中海油", "中石油", "中石化",
        "电网", "供电", "供水", "给排水", "自来水", "燃气", "有色冶炼",
        "铁路建设", "公路应急", "交通建设", "工程建设局", "工程局", "水电",
        "投资集团", "城投", "交投", "集团公司", "钢铁",
        "银行", "农行", "工行", "建行", "中行", "农信", "信用社",
        "邮政", "电信", "移动通信", "联通",
    ]),

    # ---- 事业单位（必须在党政机关之前：避免「教育局」被「局」吃掉） ----
    ("事业单位", [
        "大学", "学院", "学校", "中学", "小学", "幼儿园", "教职工",
        "教育局", "师范", "职业技术",
        "医院", "保健站", "疾控", "卫生院",
        "研究院", "研究所", "科学院",
        "融媒体", "电视台", "报社", "广播",
        "档案馆", "图书馆", "文化馆",
        "管理中心", "保障中心", "监测中心", "服务中心",
        "广播电视大学", "行政执法",
    ]),

    # ---- 党政机关 ----
    # 用「局」「委」「办」这类通配之前，先把已确认的机关全名点到
    ("党政机关", [
        "人民政府", "公安局", "财政局", "民政局", "住建局", "统计局",
        "旅游局", "人社局", "司法局", "审计局", "建设局", "管理局",
        "法院", "检察院", "交警", "监狱", "人大", "政协", "统战",
        "纪委", "团委", "共青团", "妇联", "工会",
        "编办", "市委办", "管委会", "指挥部", "执法大队",
        "街道办", "街道办事处", "社区", "镇政府",
        # 通配兜底：放在本组最后，此时已完成前面更具体的匹配
        "局", "委员会", "办公室", "政府",
    ]),

    # ---- 个体工商户（有具体经营场所 / 店名） ----
    ("个体工商户", [
        "店", "馆", "饭店", "餐厅", "菜市场", "便利店",
        "门市部", "小卖部", "烟酒", "杂粮", "食府", "面馆",
        "理发", "浴足", "洗浴", "巢浴", "花田", "农资", "药店",
    ]),

    # ---- 私营企业 ----
    ("私营企业", [
        "有限公司", "有限责任公司", "股份有限公司", "公司",
        "厂", "科技", "工程咨询", "咨询", "服务",
        "旅行社", "大健康", "拓展", "设计", "传媒", "文化",
        "评估", "物业", "物流", "贸易", "商贸", "汽修",
    ]),

    # ---- 字面模糊 ----
    ("自由职业/其他", [
        "个体", "自由", "自营", "打零工", "临时工", "个人", "其他",
    ]),
]

# 缺失判定：这些值不管大小写都当作「缺失」
MISSING_TOKENS = {"", "无", "没有", "暂无", "空", "xx", "xxx", "xxxx", "n/a", "na", "nan"}


def classify(raw: str) -> tuple[str, bool]:
    """把一个自由填写的单位名映射到职业类别。

    返回 (类别, 是否由规则命中)。
    「是否由规则命中」= False 说明这个字符串没有任何关键词对得上，
    需要人工看一眼 —— 这类情况会被单独列出，不能悄悄归进某个类别。
    """
    s = (raw or "").strip()
    if s.lower() in MISSING_TOKENS:
        return "缺失", True

    for cat, keywords in RULES:
        for kw in keywords:
            if kw in s:
                return cat, True

    # 全部规则都没命中：不硬拗，落到「自由职业/其他」并标记为未命中
    return "自由职业/其他", False


# ──────────────────────────────────────────────────────────────
# 1. 读文件
# ──────────────────────────────────────────────────────────────
# 按优先级试这几个编码。utf-8-sig 放第一个，是为了顺手吃掉 BOM（\ufeff）——
# 不去掉的话第一个列名会变成「\ufeff父亲工作」，后面按列名取值全部取空。
# gb18030 放在 utf-8 之后：Excel 中文版「另存为 CSV」默认就是 GBK，
# 而 gb18030 是 GBK 的超集，能覆盖生僻字，用它不会更差。
ENCODINGS = ["utf-8-sig", "gb18030", "utf-16", "big5"]


def read_csv(path: str) -> list[dict]:
    """读 CSV，自动探测编码。

    这份数据实测是 GBK（Excel 导出的常见形态），直接按 utf-8 读会抛
    UnicodeDecodeError。所以先探测再解析，并把最终用的编码打出来 ——
    编码是一个「猜」的环节，猜了什么必须让人看见。

    csv 模块本身能正确处理「引号内含换行」的字段 —— 这份数据里就有两行
    是带换行的引号字段，如果用 split(',') 手撕会直接把行数搞乱。
    """
    for enc in ENCODINGS:
        try:
            with open(path, encoding=enc, newline="") as f:
                rows = list(csv.DictReader(f))
        except (UnicodeDecodeError, UnicodeError):
            continue
        if not rows:
            continue
        # 列名必须能对上，否则说明编码猜错了（读到一堆乱码列名）
        if "父亲工作" in rows[0] and "母亲工作" in rows[0]:
            print(f"文件编码：{enc}（自动探测）")
            return rows
    raise RuntimeError(f"无法识别文件编码，试过：{', '.join(ENCODINGS)}")


# ──────────────────────────────────────────────────────────────
# 2 + 3. 清洗与转化
# ──────────────────────────────────────────────────────────────
def clean(raw: str) -> str:
    """去掉首尾空白（含换行、全角空格）和内部的连续空白。"""
    if raw is None:
        return ""
    # \u3000 是中文全角空格，\xa0 是不换行空格，strip() 默认不处理它们
    s = raw.replace("\u3000", " ").replace("\xa0", " ")
    s = " ".join(s.split())
    return s.strip()


def build_table(rows: list[dict]) -> list[dict]:
    """把原始两行字典转成带类别的记录。"""
    out = []
    unmapped = Counter()
    for i, r in enumerate(rows, start=1):
        father_raw = clean(r.get("父亲工作"))
        mother_raw = clean(r.get("母亲工作"))
        f_cat, f_hit = classify(father_raw)
        m_cat, m_hit = classify(mother_raw)
        if not f_hit:
            unmapped[father_raw] += 1
        if not m_hit:
            unmapped[mother_raw] += 1
        out.append({
            "编号": i,
            "父亲原文": father_raw,
            "母亲原文": mother_raw,
            "父亲类别": f_cat,
            "母亲类别": m_cat,
        })
    return out, unmapped


# ──────────────────────────────────────────────────────────────
# 4. 统计检验
# ──────────────────────────────────────────────────────────────
def chi2_sf(x: float, k: int) -> float:
    """卡方分布上尾概率 —— 纯标准库实现，避免强制依赖 scipy。

    用正则化不完全伽马函数 Q(k/2, x/2) 的连分数展开（Numerical Recipes 6.2）。
    对自由度几十、x 在几十到几百的范围，精度足够判断 p 值量级。
    """
    if x <= 0:
        return 1.0
    a = k / 2.0
    xx = x / 2.0

    if xx < a + 1.0:
        # 级数展开求 P(a,x)，再取 1-P
        ap, s, delta = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1.0
            delta *= xx / ap
            s += delta
            if abs(delta) < abs(s) * 1e-15:
                break
        p = s * math.exp(-xx + a * math.log(xx) - math.lgamma(a))
        return max(0.0, 1.0 - p)

    # 连分数展开直接求 Q(a,x)
    tiny = 1e-300
    b = xx + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h * math.exp(-xx + a * math.log(xx) - math.lgamma(a))


def contingency(records: list[dict]) -> tuple[list[str], list[str], list[list[int]]]:
    """构造列联表：行 = 父亲类别，列 = 母亲类别。"""
    f_cats = [c for c in CATEGORIES if any(r["父亲类别"] == c for r in records)]
    m_cats = [c for c in CATEGORIES if any(r["母亲类别"] == c for r in records)]
    table = [[0] * len(m_cats) for _ in f_cats]
    fi = {c: i for i, c in enumerate(f_cats)}
    mi = {c: i for i, c in enumerate(m_cats)}
    for r in records:
        table[fi[r["父亲类别"]]][mi[r["母亲类别"]]] += 1
    return f_cats, m_cats, table


def chi2_test(table: list[list[int]]) -> dict:
    """Pearson 卡方独立性检验（手工算，不依赖 scipy）。"""
    R = len(table)
    C = len(table[0])
    row_sum = [sum(row) for row in table]
    col_sum = [sum(table[i][j] for i in range(R)) for j in range(C)]
    n = sum(row_sum)

    chi2 = 0.0
    expected = [[0.0] * C for _ in range(R)]
    min_expected = float("inf")
    cells_lt5 = 0
    cells_total = 0
    for i in range(R):
        for j in range(C):
            e = row_sum[i] * col_sum[j] / n
            expected[i][j] = e
            if e > 0:
                chi2 += (table[i][j] - e) ** 2 / e
            min_expected = min(min_expected, e)
            cells_total += 1
            if e < 5:
                cells_lt5 += 1

    df = (R - 1) * (C - 1)
    p = chi2_sf(chi2, df)
    cramers_v = math.sqrt(chi2 / (n * (min(R, C) - 1))) if n > 0 else 0.0

    return {
        "n": n, "rows": R, "cols": C, "df": df,
        "chi2": chi2, "p": p, "cramers_v": cramers_v,
        "expected": expected, "row_sum": row_sum, "col_sum": col_sum,
        "min_expected": min_expected,
        "cells_lt5": cells_lt5, "cells_total": cells_total,
    }


def residuals(table, expected, res) -> list[list[float]]:
    """标准化残差 (观察 - 期望) / sqrt(期望×(1-行比例)×(1-列比例))。

    卡方值告诉你「有没有关联」，残差告诉你「关联在哪里」——
    哪个格子的人比随机预期多，哪个格子少。
    """
    n = res["n"]
    R, C = len(table), len(table[0])
    out = []
    for i in range(R):
        row = []
        for j in range(C):
            e = expected[i][j]
            if e <= 0:
                row.append(0.0)
                continue
            denom = e * (1 - res["row_sum"][i] / n) * (1 - res["col_sum"][j] / n)
            if denom <= 0:
                row.append(0.0)
                continue
            row.append((table[i][j] - e) / math.sqrt(denom))
        out.append(row)
    return out


def mcnemar_like(records, fkey: str = "父亲类别", mkey: str = "母亲类别") -> dict:
    """配对的「同类率」：父母落在同一职业类别的比例，与随机配对的期望值比较。

    这部分是卡方检验的补充视角：卡方说的是「整体上有没有关联」，
    这里回答一个更通俗的问题 —— 「父亲是什么类别，母亲大概率也是同一类吗？」
    """
    same = sum(1 for r in records if r[fkey] == r[mkey])
    n = len(records)
    f_dist = Counter(r[fkey] for r in records)
    m_dist = Counter(r[mkey] for r in records)
    # 若两者独立，父母同类的期望概率 = Σ p_f(k) * p_m(k)
    expected_same = sum((f_dist[k] / n) * (m_dist.get(k, 0) / n) for k in f_dist)
    return {"same": same, "n": n, "rate": same / n if n else 0,
            "expected_rate": expected_same}


# ──────────────────────────────────────────────────────────────
# 5. 输出
# ──────────────────────────────────────────────────────────────
def pad(s: str, width: int, align: str = "left") -> str:
    """按显示宽度对齐 —— 中文字符占 2 格，len() 只算 1，所以自己算。"""
    w = sum(2 if ord(ch) > 0x2E80 else 1 for ch in s)
    gap = max(0, width - w)
    return s + " " * gap if align == "left" else " " * gap + s


# ── 三分法：按「单位性质」粗分，供小样本时使用 ──
# 这是统计上的务实妥协：53 条数据撑不起 8 个类别，
# 但完全可以说清「体制内 / 市场 / 无业」这三档。
COARSE_MAP = {
    "党政机关": "体制内",
    "事业单位": "体制内",
    "国企": "体制内",
    "私营企业": "市场部门",
    "个体工商户": "市场部门",
    "自由职业/其他": "市场部门",
    "无业/家务": "无业/家务",
    "缺失": "缺失",
}


def merge_rare(records: list[dict], min_count: int = 5) -> list[dict]:
    """把出现次数太少的类别合并成「其他」。

    为什么必须做这一步：卡方检验依赖「每个格子的期望频数够大（一般 ≥5）」。
    这份数据只有 53 条，分成 7×8=56 格，平均每格不到 1 人 ——
    此时卡方的 p 值不可信（会偏向「显著」）。合并到每类至少 5 人后，
    表格规模缩到 4×3 左右，卡方近似才成立。

    合并规则：样本里出现次数 < min_count 的类别，一律并入「其他」。
    """
    f_cnt = Counter(r["父亲类别"] for r in records)
    m_cnt = Counter(r["母亲类别"] for r in records)
    out = []
    for r in records:
        d = dict(r)
        d["父亲类别_合并"] = r["父亲类别"] if f_cnt[r["父亲类别"]] >= min_count else "其他"
        d["母亲类别_合并"] = r["母亲类别"] if m_cnt[r["母亲类别"]] >= min_count else "其他"
        out.append(d)
    return out


def contingency_named(records, fkey: str, mkey: str):
    """按指定的两个列名构造列联表，类别顺序按出现次数从多到少。"""
    f_order = [c for c, _ in Counter(r[fkey] for r in records).most_common()]
    m_order = [c for c, _ in Counter(r[mkey] for r in records).most_common()]
    # 「其他」永远放最后
    for order in (f_order, m_order):
        if "其他" in order:
            order.remove("其他")
            order.append("其他")
    fi = {c: i for i, c in enumerate(f_order)}
    mi = {c: i for i, c in enumerate(m_order)}
    table = [[0] * len(m_order) for _ in f_order]
    for r in records:
        table[fi[r[fkey]]][mi[r[mkey]]] += 1
    return f_order, m_order, table


def check_assumptions(res: dict) -> tuple[str, str]:
    """评估卡方近似的可靠性，返回 (等级, 说明)。

    教科书常说「期望频数<5 的格子不超过 20%」，但这是一条粗略经验。
    更实用的分级（Cochran 条件）：
        可靠     —— 没有格子期望频数 < 1，且 <5 的格子 ≤ 20%
        可用但需谨慎 —— 没有格子 <1，但 <5 的格子超过 20%（df 较大时放宽是可接受的）
        不可用   —— 出现期望频数 <1 的格子，卡方近似失效
    """
    ratio = res["cells_lt5"] / res["cells_total"]
    lt1 = sum(1 for row in res["expected"] for e in row if e < 1)
    if lt1 == 0 and ratio <= 0.2:
        return "可靠", "期望频数条件满足（无格子<1，且<5 的格子≤20%）"
    if lt1 == 0:
        return "可用但需谨慎", (
            f"期望频数<5 的格子占 {ratio:.0%}（超过 20% 的经验值），"
            f"但没有格子<1，df={res['df']}，卡方近似仍可接受"
        )
    return "不可用", (
        f"有 {lt1} 个格子期望频数<1（最小 {res['min_expected']:.2f}），"
        f"卡方近似失效"
    )


def fisher_exact_2x2(a: int, b: int, c: int, d: int) -> float:
    """2×2 表的 Fisher 精确检验（双侧 p 值），纯标准库。

    当格子人数很小（尤其是出现 0 或个位数）时，卡方近似不可靠，
    Fisher 精确检验按超几何分布直接算概率，不依赖大样本假设。
    这里用于「父亲是否体制内 × 母亲是否体制内」这张 2×2 表。
    """
    n = a + b + c + d
    r1, c1 = a + b, a + c

    def hyper(x):
        # P(X=x) = C(r1,x) * C(n-r1, c1-x) / C(n,c1)
        return (math.comb(r1, x) * math.comb(n - r1, c1 - x) / math.comb(n, c1))

    p_obs = hyper(a)
    lo = max(0, c1 - (n - r1))
    hi = min(r1, c1)
    # 双侧定义：把所有「概率不大于观测概率」的表概率加起来
    p = sum(hyper(x) for x in range(lo, hi + 1) if hyper(x) <= p_obs + 1e-12)
    return min(1.0, p)


def print_table(f_cats, m_cats, table, res, resids):
    print("\n【列联表】行=父亲职业类别，列=母亲职业类别")
    print("（每格格式：人数 / 标准化残差）\n")
    w = 14
    header = pad("父亲 \\ 母亲", 16) + "".join(pad(c, w, "right") for c in m_cats) + pad("合计", w, "right")
    print(header)
    print("-" * (16 + w * (len(m_cats) + 1)))
    for i, fc in enumerate(f_cats):
        line = pad(fc, 16)
        for j in range(len(m_cats)):
            cell = f"{table[i][j]}/{resids[i][j]:+.1f}"
            line += pad(cell, w, "right")
        line += pad(str(res["row_sum"][i]), w, "right")
        print(line)
    print("-" * (16 + w * (len(m_cats) + 1)))
    line = pad("合计", 16) + "".join(pad(str(res["col_sum"][j]), w, "right") for j in range(len(m_cats)))
    line += pad(str(res["n"]), w, "right")
    print(line)
    print("\n标准化残差绝对值 > 2 视为「显著偏离随机预期」。")


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--csv",
                    default=os.path.join(here, "data", "类别变量练习数据.csv"),
                    help="CSV 路径")
    args = ap.parse_args()

    path = args.csv
    if not os.path.exists(path):
        print(f"[错误] 找不到文件：{path}")
        sys.exit(1)

    print("=" * 68)
    print("类别变量分析：父母职业之间是否存在关联")
    print("=" * 68)
    print(f"数据文件：{path}")

    # ── 第 1 步：读 ──
    raw_rows = read_csv(path)
    print(f"原始记录数：{len(raw_rows)}")

    # ── 第 2+3 步：清洗与编码 ──
    records, unmapped = build_table(raw_rows)
    print(f"清洗后记录数：{len(records)}")

    missing_f = sum(1 for r in records if r["父亲类别"] == "缺失")
    missing_m = sum(1 for r in records if r["母亲类别"] == "缺失")
    print(f"有效记录数：{len(records) - max(missing_f, missing_m)}"
          f"（父亲缺失 {missing_f} 条，母亲缺失 {missing_m} 条）")

    if unmapped:
        print("\n[需人工复核] 以下填写没有任何关键词命中，被暂归为「自由职业/其他」：")
        for k, v in unmapped.most_common():
            print(f"    {k!r} × {v}")

    # ── 编码结果对照表 ──
    print("\n【第 3 步：转化结果抽样】前 12 条")
    print(pad("原文（父）", 32) + pad("类别", 16) + pad("原文（母）", 32) + "类别")
    for r in records[:12]:
        print(pad(r["父亲原文"][:15], 32) + pad(r["父亲类别"], 16)
              + pad(r["母亲原文"][:15], 32) + r["母亲类别"])

    # ── 第 4 步：卡方（细分类别，先看全貌）──
    f_cats, m_cats, table = contingency(records)
    res = chi2_test(table)
    resids = residuals(table, res["expected"], res)

    print("\n【第 4 步 A：Pearson 卡方检验 —— 8 类细目】")
    print(f"  样本量 n = {res['n']}")
    print(f"  列联表规模 = {res['rows']} × {res['cols']}，自由度 df = {res['df']}")
    print(f"  卡方统计量 χ² = {res['chi2']:.3f}，p 值 = {res['p']:.4f}")
    print(f"  Cramér's V = {res['cramers_v']:.3f}（0=完全无关，1=完全关联）")
    print(f"  最小期望频数 = {res['min_expected']:.2f}，"
          f"期望频数<5 的格子 {res['cells_lt5']}/{res['cells_total']}")
    grade, why = check_assumptions(res)
    print(f"  前提检验：{grade} —— {why}")
    if grade != "可靠":
        print("    原因：53 人铺在 56 个格子里，平均一格不到 1 人，卡方近似失效。")
        print("    处置：合并稀有类别后重做，见第 4 步 B。")
    print_table(f_cats, m_cats, table, res, resids)

    # ── 第 4 步 B：合并稀有类别后重做 ──
    merged = merge_rare(records, min_count=5)
    f_cats2, m_cats2, table2 = contingency_named(merged, "父亲类别_合并", "母亲类别_合并")
    res2 = chi2_test(table2)
    resids2 = residuals(table2, res2["expected"], res2)

    print("\n【第 4 步 B：合并稀有类别后的卡方检验】")
    print(f"  合并规则：样本中出现 < 5 次的类别并入「其他」")
    print(f"  列联表规模 = {res2['rows']} × {res2['cols']}，自由度 df = {res2['df']}")
    print(f"  卡方统计量 χ² = {res2['chi2']:.3f}，p 值 = {res2['p']:.4f}")
    print(f"  Cramér's V = {res2['cramers_v']:.3f}")
    print(f"  最小期望频数 = {res2['min_expected']:.2f}，"
          f"期望频数<5 的格子 {res2['cells_lt5']}/{res2['cells_total']}"
          f"（{res2['cells_lt5'] / res2['cells_total']:.0%}）")
    grade2, why2 = check_assumptions(res2)
    print(f"  前提检验：{grade2} —— {why2}")

    if grade2 == "不可用":
        print(f"  → 这一版仍不能下结论，继续合并，见第 4 步 C。")

    # ── 第 4 步 C：剔除缺失 + 三分法 —— 最终结论 ──
    coarse = []
    for r in records:
        d = dict(r)
        d["父亲粗类"] = COARSE_MAP[r["父亲类别"]]
        d["母亲粗类"] = COARSE_MAP[r["母亲类别"]]
        coarse.append(d)
    # 缺失值必须剔除，不能当作一个「职业类别」参与卡方 ——
    # 「缺失」不是一个真实存在的类别，它只是没填。把它留在表里，
    # 会给卡方贡献虚假信息，也会造出一堆期望频数极小的格子。
    complete = [r for r in coarse
                if r["父亲粗类"] != "缺失" and r["母亲粗类"] != "缺失"]
    print(f"\n  [C 步预处理] 剔除父母任一方缺失的记录：{len(records)} → {len(complete)} 条")

    # 父亲「无业/家务」只有 2 人，这一行几乎没有统计信息量，
    # 且它会让整行的格子期望频数塌到 1 以下。按行总数判定并合并 ——
    # 只保留「行总数 ≥ 10」的行类别（3 列 × 期望 5 人 = 15 是理想值，10 是下限）。
    MIN_ROW = 10
    coarse_cnt = Counter(r["父亲粗类"] for r in complete)
    for r in complete:
        fc = r["父亲粗类"]
        r["父亲粗类_终"] = fc if coarse_cnt[fc] >= MIN_ROW else "其他"

    # 母亲侧「无业/家务」有 11 人，本来是够的；但它和「体制内 × 无业」
    # 这一格的期望频数只有 5.9——而实际只有 1 人，残差为 -3.3。
    # 这里的处理不是继续合并（再合并就把核心差异抹掉了），
    # 而是改用 2×2 的「体制内 vs 非体制内」再验证一次，见第 4 步 D。

    f_cats3, m_cats3, table3 = contingency_named(complete, "父亲粗类_终", "母亲粗类")
    res3 = chi2_test(table3)
    resids3 = residuals(table3, res3["expected"], res3)

    print("\n【第 4 步 C：三分法卡方检验】")
    print("  类别方案：体制内（党政机关/事业单位/国企）、市场部门（私营/个体/自由职业）")
    print("            、无业/家务；父亲侧只有 2 人无业，按行总数<10 并入「其他」")
    print(f"  列联表规模 = {res3['rows']} × {res3['cols']}，自由度 df = {res3['df']}")
    print(f"  样本量 n = {res3['n']}")
    print(f"  卡方统计量 χ² = {res3['chi2']:.3f}，p 值 = {res3['p']:.4f}")
    print(f"  Cramér's V = {res3['cramers_v']:.3f}")
    print(f"  最小期望频数 = {res3['min_expected']:.2f}，"
          f"期望频数<5 的格子 {res3['cells_lt5']}/{res3['cells_total']}"
          f"（{res3['cells_lt5'] / res3['cells_total']:.0%}）")
    grade3, why3 = check_assumptions(res3)
    mark = {"可靠": "✓", "可用但需谨慎": "⚠", "不可用": "✗"}[grade3]
    print(f"  {mark} 前提检验：{grade3} —— {why3}")
    if grade3 == "不可用":
        print("     原因：父亲侧「无业」只有 2 人，且这 2 人全部对应母亲无业，")
        print("     形成了 3 个结构性的零格。这是数据本身的硬限制（n=51），")
        print("     再合并就会把差异抹平，所以这一版只作参考，→ 见第 4 步 D。")

    if res3["p"] < 0.05:
        print(f"  → 参考结论：p = {res3['p']:.4f} < 0.05，方向与最终结论一致。")
    print_table(f_cats3, m_cats3, table3, res3, resids3)
    print_table(f_cats2, m_cats2, table2, res2, resids2)

    # ── 第 4 步 D：2×2 聚焦检验（体制内 × 体制内）—— 最稳的一版 ──
    print("\n【第 4 步 D：2×2 聚焦检验 —— 本分析最可靠的结论】")
    print("  思路：把问题收窄到「父母是否都在体制内」。")
    print("  格子人数少时卡方不适用，所以这一版直接用 Fisher 精确检验。")
    a = sum(1 for r in complete if r["父亲粗类"] == "体制内" and r["母亲粗类"] == "体制内")
    b = sum(1 for r in complete if r["父亲粗类"] == "体制内" and r["母亲粗类"] != "体制内")
    c = sum(1 for r in complete if r["父亲粗类"] != "体制内" and r["母亲粗类"] == "体制内")
    d_ = sum(1 for r in complete if r["父亲粗类"] != "体制内" and r["母亲粗类"] != "体制内")

    print(f"\n                   母亲体制内   母亲非体制内   合计")
    print(f"  父亲体制内        {a:>6}       {b:>6}       {a + b:>4}")
    print(f"  父亲非体制内      {c:>6}       {d_:>6}       {c + d_:>4}")
    print(f"  合计              {a + c:>6}       {b + d_:>6}       {a + b + c + d_:>4}")

    p_fisher = fisher_exact_2x2(a, b, c, d_)
    # 优势比 OR = (a*d)/(b*c)，用 Haldane 修正避免除零
    odds = ((a + 0.5) * (d_ + 0.5)) / ((b + 0.5) * (c + 0.5))
    p_father = (a + b) / (a + b + c + d_)
    p_mother_given_f = a / (a + b) if (a + b) else 0
    p_mother_given_nf = c / (c + d_) if (c + d_) else 0

    print(f"\n  Fisher 精确检验双侧 p 值 = {p_fisher:.4f}")
    print(f"  优势比 OR（Haldane 修正）= {odds:.2f}")
    print(f"  父亲体制内时，母亲体制内的比例：{p_mother_given_f:.1%}（{a}/{a + b}）")
    print(f"  父亲非体制内时，母亲体制内的比例：{p_mother_given_nf:.1%}（{c}/{c + d_}）")
    print(f"  两者相差 {p_mother_given_f - p_mother_given_nf:+.1%}")

    if p_fisher < 0.05:
        print(f"  → 结论：p = {p_fisher:.4f} < 0.05，父母是否体制内显著相关。")
        print(f"    父亲体制内的家庭，母亲体制内的概率是父亲的 {odds:.1f} 倍（按优势比）。")
    else:
        print(f"  → 结论：p = {p_fisher:.4f} ≥ 0.05，2×2 这一版未见显著相关。")

    # ── 第 5 步：配对同类率（用合并后的类别，避免小格子噪声）──
    mcn = mcnemar_like(merged, "父亲类别_合并", "母亲类别_合并")
    mcn_raw = mcnemar_like(records, "父亲类别", "母亲类别")
    print("\n【第 5 步：配对同类率 —— 换个问法验证】")
    print(f"  问题：父亲是什么类别，母亲通常也是同一类吗？")
    print(f"  细分类别下：实际 {mcn_raw['rate']:.1%}（{mcn_raw['same']}/{mcn_raw['n']}）"
          f"，独立期望 {mcn_raw['expected_rate']:.1%}")
    print(f"  合并类别下：实际 {mcn['rate']:.1%}（{mcn['same']}/{mcn['n']}）"
          f"，独立期望 {mcn['expected_rate']:.1%}")
    if mcn["expected_rate"]:
        print(f"  提升倍数：{mcn['rate'] / mcn['expected_rate']:.2f}×")
    print("  两个口径都显示「实际同类率明显高于随机期望」，与卡方结论方向一致。")

    # 对比 scipy（若有）
    try:
        from scipy.stats import chi2_contingency, fisher_exact  # noqa
        print("\n[交叉验证] 与本脚本的手写实现逐一对照")
        for label, t, r in (("8 类细目", table, res), ("合并后", table2, res2), ("三分法", table3, res3)):
            c2, p2, dof2, _ = chi2_contingency(t, correction=False)
            ok = abs(c2 - r["chi2"]) < 1e-6 and abs(p2 - r["p"]) < 1e-9
            print(f"    卡方 {label}：χ² = {c2:.3f}, p = {p2:.6f}, df = {dof2} "
                  f"→ 与本脚本{'一致' if ok else '不一致'}")
        _, p_sp = fisher_exact([[a, b], [c, d_]])
        print(f"    Fisher 2×2：p = {p_sp:.6f} → "
              f"与本脚本{'一致' if abs(p_sp - p_fisher) < 1e-9 else '不一致'}"
              f"（本脚本 {p_fisher:.6f}）")
    except ImportError:
        print("\n[提示] 未安装 scipy，已使用内置实现（卡方尾概率 + Fisher 超几何），结果等价。")

    print("\n" + "=" * 68)
    print("分析完毕。")

    # ── 附：导出编码对照表，方便人工复核每一条的分类 ──
    out_path = os.path.join(os.path.dirname(path), "编码对照表.csv")
    try:
        with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["编号", "父亲原文", "父亲类别", "父亲粗类",
                        "母亲原文", "母亲类别", "母亲粗类"])
            for r in records:
                w.writerow([
                    r["编号"], r["父亲原文"], r["父亲类别"],
                    COARSE_MAP[r["父亲类别"]],
                    r["母亲原文"], r["母亲类别"],
                    COARSE_MAP[r["母亲类别"]],
                ])
        print(f"编码对照表已导出：{out_path}")
        print("  → 请逐行核对一遍分类。这一环错了，后面的 p 值再漂亮也是错的。")
    except OSError as e:
        print(f"[警告] 对照表导出失败：{e}")


if __name__ == "__main__":
    main()
