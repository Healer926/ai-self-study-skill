# -*- coding: utf-8 -*-
"""
课程环境自检
运行：python check_env.py

第一次上课前先跑一次，确认环境没问题。它会检查 Python 版本、
依赖库、数据文件、中文显示是否正常，并给出修复命令。
"""

import os
import sys
import importlib

print("=" * 58)
print(" Python × AI 四课 · 环境自检")
print("=" * 58)

passed = 0
failed = 0

# ============================================================
# 1. Python 版本
# ============================================================
print("\n[1/5] Python 版本")
v = sys.version_info
print("      当前：Python %d.%d.%d" % (v.major, v.minor, v.micro))
print("      位置：%s" % sys.executable)
if v.major == 3 and v.minor >= 8:
    print("      ✓ 可用（本课程需要 3.8 及以上）")
    passed += 1
else:
    print("      ✗ 版本过低。请到 python.org 下载 3.8 以上版本")
    failed += 1

# ============================================================
# 2. 第三方库
# ============================================================
print("\n[2/5] 第三方库")
pkgs = [
    ("matplotlib", "第 2 次课：画标签分布图"),
    ("snownlp", "第 3 次课：现成情感分析模型"),
    ("jieba", "第 4 次课：中文分词"),
    ("sklearn", "第 4 次课：训练分类器"),
]
missing = []
for mod_name, purpose in pkgs:
    try:
        m = importlib.import_module(mod_name)
        ver = getattr(m, "__version__", "?")
        print("      ✓ %-12s %-10s %s" % (mod_name, ver, purpose))
        passed += 1
    except ImportError:
        print("      ✗ %-12s %-10s %s" % (mod_name, "未安装", purpose))
        missing.append("scikit-learn" if mod_name == "sklearn" else mod_name)
        failed += 1

if missing:
    print("\n      修复命令（复制到终端执行）：")
    print("      pip install %s" % " ".join(missing))
    print("      下载慢就加国内镜像：")
    print("      pip install %s -i https://pypi.tuna.tsinghua.edu.cn/simple" % " ".join(missing))

# ============================================================
# 3. 数据文件
# ============================================================
print("\n[3/5] 数据文件")
HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "..", "data", "ChnSentiCorp_htl_all.csv")

if not os.path.exists(CSV_PATH):
    print("      ✗ 找不到数据文件：%s" % os.path.normpath(CSV_PATH))
    print("      请确认 data 目录与 code 目录在同一层")
    failed += 1
else:
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        lines = f.readlines()
    body = [ln for ln in lines[1:] if ln.strip()]
    n_pos = sum(1 for ln in body if ln.strip().startswith("1,"))
    n_neg = sum(1 for ln in body if ln.strip().startswith("0,"))
    print("      ✓ 找到：%s" % os.path.normpath(CSV_PATH))
    print("        文件大小：%.1f MB" % (os.path.getsize(CSV_PATH) / 1024 / 1024))
    print("        数据行数：%d（应为 7766）" % len(body))
    print("        正面 %d 条 / 负面 %d 条（应为 5322 / 2444）" % (n_pos, n_neg))

    if len(body) == 7766 and n_pos == 5322:
        print("      ✓ 数据完整")
        passed += 1
    else:
        print("      ! 数据行数与预期不符，请检查文件是否被改动过")
        failed += 1

    # 顺带检查解析陷阱是否还在
    bad = sum(1 for ln in body if len(ln.strip().split(",")) != 2)
    print("\n      [附] 解析陷阱检查：")
    print("           用 split(\",\")  会损坏 %d 行（%.1f%%）" % (bad, 100.0 * bad / len(body)))
    print("           用 split(\",\", 1) 会损坏 0 行")
    print("           → 记住要写 split(\",\", 1)")

# ============================================================
# 4. 中文显示与字体
# ============================================================
print("\n[4/5] 中文显示")
try:
    print("      测试输出：房间很大，服务不错 —— 如果你能正常看到这句话，说明控制台中文没问题")
    passed += 1
except Exception as e:
    print("      ✗ 中文输出异常：%s" % e)
    print("        修复：运行前执行 set PYTHONIOENCODING=utf-8")
    failed += 1

if "matplotlib" not in missing:
    from matplotlib import font_manager
    available = {f.name for f in font_manager.fontManager.ttflist}
    found = [n for n in ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "PingFang SC"] if n in available]
    if found:
        print("      ✓ 图表中文字体可用：%s" % "、".join(found))
        passed += 1
    else:
        print("      ✗ 没找到中文字体，图表里的中文会显示成方块")
        print("        Windows 一般自带 SimHei（黑体）；Mac 可用 Arial Unicode MS")
        failed += 1

# ============================================================
# 5. 快速实跑：能不能真的预测出情感
# ============================================================
print("\n[5/5] 功能试跑")
if "snownlp" in missing:
    print("      - 跳过（snownlp 未安装）")
else:
    try:
        from snownlp import SnowNLP
        s1 = SnowNLP("房间很大，很干净，服务态度也好").sentiments
        s2 = SnowNLP("空调不制冷，投诉也没人管").sentiments
        print("      ✓ SnowNLP 可用")
        print('        "房间很大很干净" → %.3f（越接近 1 越正面）' % s1)
        print('        "空调不制冷"     → %.3f（越接近 0 越负面）' % s2)
        if s1 > s2:
            print("      ✓ 判断方向正确")
            passed += 1
        else:
            print("      ! 判断方向异常，请检查安装是否完整")
            failed += 1
    except Exception as e:
        print("      ✗ 试跑失败：%s: %s" % (type(e).__name__, e))
        failed += 1

# ============================================================
# 汇总
# ============================================================
print("\n" + "=" * 58)
print(" 自检结果：通过 %d 项，失败 %d 项" % (passed, failed))
if failed == 0:
    print(" ✓ 环境就绪，可以开始上课了")
    print("   建议从 lesson1_clean.py 开始跑")
else:
    print(" ! 请按上面的提示修复后重新运行本脚本")
print("=" * 58)
