# -*- coding: utf-8 -*-
"""تست مورد ۶ ROADMAP: امتیازدهی ابعاد پیوسته و ساختاریافته."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import product_search_engine as E

results = []
def check(name, cond, detail=""):
    results.append((name, cond))
    print(f"  {'✅' if cond else '❌'} {name}")
    if detail:
        print(f"     {detail}")

print("■ تفکیک اعداد کد/سریال/تاریخ از ابعاد")

# «SPC4500-04022019» — عدد ۸ رقمی تاریخ/سریال است نه بُعد
d = E.extract_dimensions("تسمه SPC4500-04022019")
dims, codes = E._split_code_numbers(d.raw_numbers)
check("04022019 (۸ رقم) → کد/تاریخ، نه ابعاد",
      any(c.split(".")[0] == "04022019" for c in codes) and "04022019" not in dims,
      f"dims={sorted(dims)} | codes={sorted(codes)}")
check("4500 (۴ رقم) → همچنان ابعادی", "4500" in dims,
      f"(مدل تسمه — عمداً ابعادی می‌ماند)")

d = E.extract_dimensions("بلبرینگ 6205")
dims, _ = E._split_code_numbers(d.raw_numbers)
check("6205 (مدل بلبرینگ، ۴ رقم) → ابعادی می‌ماند", "6205" in dims)

print("\n■ نگاشت پیوسته (به‌جای پله‌ای)")

def bonus(q, c):
    return E.dimension_bonus(E.extract_dimensions(q), E.extract_dimensions(c))

b_all = bonus("گسکت OD=100 ID=89 ضخامت 5", "گسکت قطر خارجی 100 قطر داخلی 89 ضخامت 5")
check("همه ابعاد منطبق → حداکثر تقویت ۱.۲۵", abs(b_all - E.DIM_MAX) < 1e-9,
      f"bonus={round(b_all,3)}")

b_half = bonus("گسکت OD=100 ID=89 ضخامت 5", "گسکت قطر خارجی 100 قطر داخلی 50 ضخامت 3")
check("نصف ابعاد منطبق → مقدار بین FLOOR و MAX", E.DIM_FLOOR < b_half < E.DIM_MAX,
      f"bonus={round(b_half,3)}")

b_none = bonus("گسکت OD=100 ID=89 ضخامت 5", "گسکت قطر خارجی 200 قطر داخلی 180 ضخامت 8")
check("هیچ بُعدی منطبق نیست → کف ۰.۳۵", abs(b_none - E.DIM_FLOOR) < 1e-9,
      f"bonus={round(b_none,3)}")

# پیوستگی: دو حالت با توافق نزدیک باید امتیاز نزدیک بگیرند (نه پرش پله)
b60 = bonus("گسکت OD=100 ID=90 ضخامت 5", "گسکت OD=100 ID=90 ضخامت 4")
b80 = bonus("گسکت OD=100 ID=90 ضخامت 5", "گسکت OD=100 ID=90 ضخامت 5")
check("منحنی پیوسته است (بدون پرش پله)", b60 < b80 and b60 > E.DIM_FLOOR,
      f"agree2/3={round(b60,3)} < agree3/3={round(b80,3)}")

print("\n■ فیلدهای ساختاریافته بر اعداد خام مقدم‌اند")

# سناریوی مشکل اصلی ROADMAP: عدد سال هم‌وزن قطر بود؛ حالا ساختاریافته غالب است
q = "گسکت گرافیتی RF؛ OD=100، ID=89، ضخامت 5"
c_same = "گسکت گرافیتی RF؛ قطر خارجی 100 قطر داخلی 89 ضخامت 5"
c_diff = "گسکت گرافیتی RF؛ قطر خارجی 110 قطر داخلی 99 ضخامت 5"
check("ابعاد یکسان → بالاتر از ابعاد متفاوت", bonus(q, c_same) > bonus(q, c_diff),
      f"same={round(bonus(q,c_same),3)} | diff={round(bonus(q,c_diff),3)}")

# ابعاد ناهم‌جنس: od=10 در برابر length=10 — عدد یکی ولی فیلد فرق دارد؛
# بدون جریمه، تطبیق کامل اعداد خام (۱.۲۵) می‌گرفت؛ با جریمه ← ۱.۲۵×۰.۸۵
b_cross = bonus("گسکت OD=10", "بوش length: 10")
check("ابعاد ناهم‌جنس (od=10 vs length=10) جریمه ×۰.۸۵",
      abs(b_cross - E.DIM_MAX * E.DIM_CROSS_MULT) < 1e-9,
      f"cross={round(b_cross,4)} (انتظار {round(E.DIM_MAX*E.DIM_CROSS_MULT,4)})")

# کوئری بدون عدد ابعادی → بی‌تأثیر
check("کوئری بی‌عدد → ضریب ۱.۰", bonus("پیچ آهنی", "لوله گالوانیزه سایز 2") == 1.0)

print("\n■ رگرسیون — رفتارهای تثبیت‌شده:")

# جفت هم‌فرمت (شباهت متنی بالا) — اثر ابعاد باید تقویت‌کننده باشد
q = "اورینگ لاستیکی OD=36 ضخامت 3"
c = "اورینگ لاستیکی قطر خارجی 36 ضخامت 3"
sc = E.final_score(
    E.normalize(q), E.normalize(c),
    query_dims=E.extract_dimensions(q),
    choice_dims=E.extract_dimensions(c),
)
check("هم‌ابعاد و متنی مشابه ← امتیاز بالا (≥۹۵)", sc >= 95, f"score={sc}")

# بدون ضریب ابعاد، همان جفت: ضریب ۱.۲۵ باید امتیاز را بالاتر ببرد
base = E.text_similarity(E.normalize(q), E.normalize(c), "blend")
check("ضریب ابعادِ ۱.۲۵ واقعاً اعمال شده",
      abs(sc - min(100.0, base * E.DIM_MAX)) < 0.05,
      f"final={sc} | base={round(base,2)}×1.25={round(min(100.0, base*E.DIM_MAX),2)}")

sc = E.final_score(
    E.normalize("اورینگ لاستیکی OD=36 ضخامت 3"),
    E.normalize("اورینگ قطر خارجی 44میلی ضخامت 3.5میلی"),
    query_dims=E.extract_dimensions("اورینگ لاستیکی OD=36 ضخامت 3"),
    choice_dims=E.extract_dimensions("اورینگ قطر خارجی 44میلی ضخامت 3.5میلی"),
)
check("ابعاد متفاوت ← امتیاز پایین (<۷۵)", sc < 75, f"score={sc}")

qt, ct = E.extract_dimensions("پیچ M16"), E.extract_dimensions("پیچ M20")
check("رزوه متفاوت هنوز ×۰.۵", E.dimension_bonus(qt, ct) <= 0.35 * 0.5 + 1e-9,
      f"bonus={round(E.dimension_bonus(qt,ct),4)}")

total = len(results)
passed = sum(1 for _, c in results if c)
print("\n" + "=" * 60)
print(f"نتیجه: {passed}/{total} تست موفق")
if passed < total:
    for name, cond in results:
        if not cond:
            print(f"   ❌ {name}")
sys.exit(0 if passed == total else 1)
