# -*- coding: utf-8 -*-
"""تست مورد ۸ ROADMAP: جریمه عدم تعادل طول + سیگنال ابهام."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import product_search_engine as E

results = []
def check(name, cond, detail=""):
    results.append((name, cond))
    print(f"  {'✅' if cond else '❌'} {name}")
    if detail:
        print(f"     {detail}")

print("■ ۸-الف: جریمه عدم تعادل طول")

# تابع خالص: نسبت طول ≥ 0.5 → بدون جریمه
p = E.length_balance_penalty("اورینگ لاستیکی قطر خارجی 36", "اورینگ لاستیکی قطر خارجی 36 ضخامت 3")
check("طول متعادل (نسبت≥۰.۵) → جریمه ۱.۰", p == 1.0, f"penalty={p}")

# کوئری کوتاه در برابر عنوان بلند → جریمه پیوسته بین ۰.۷ و ۱.۰
p = E.length_balance_penalty("اورینگ", "اورینگ لاستیکی NBR قطر خارجی 36 میلی متر ضخامت 3")
check("کوئری خیلی کوتاه → جریمه پیوسته در [۰.۷، ۱)", 0.7 <= p < 0.8, f"penalty={round(p,3)}")

# ── سناریوی کلیدی مورد ۸: قبلاً این کوئری راحت ~۱۰۰ می‌گرفت ──
sc = E.final_score(
    "اورینگ",
    "اورینگ لاستیکی NBR قطر خارجی 36 میلی متر ضخامت 3 میل",
)
check("«اورینگ» تنها، زیرمجموعه عنوان بلند ← امتیاز پایین‌تر از آستانه ۹۵", sc < 95,
      f"final_score={sc}")

# عنوان با طول مشابه همچنان بالای آستانه
sc = E.final_score(
    "اورینگ لاستیکی OD=36 ضخامت 3",
    "اورینگ لاستیکی OD=36 ضخامت 3",
)
check("عنوان یکسان هم‌طول = امتیاز بالا (بدون جریمه ناعوان)", sc >= 95,
      f"final_score={sc}")

print("\n■ ۸-ب: سیگنال ابهام (فاصله رتبه ۱ و ۲)")

# فاصله کم → مبهم
check("فاصله رتبه ۱و۲ کم (1.5) → مبهم",
      E.is_ambiguous([("a", 96.0), ("b", 94.5)]) is True)
# فاصله زیاد → قطعی
check("فاصله رتبه ۱و۲ زیاد (10) → غیرمبهم",
      E.is_ambiguous([("a", 96.0), ("b", 86.0)]) is False)
# تک‌نتیجه → غیرمبهم
check("تک‌نتیجه → غیرمبهم",
      E.is_ambiguous([("a", 90.0)]) is False)

# روی ایندکس آزمایشی: دو نامزد هم‌امتیاز → مبهم
titles = [
    "مهره شش گوش آهنی M16",
    "مهره شش گوش استیل M16",
    "پیچ سر شش گوش آهنی 8.8 M16 طول 50",
    "اورینگ لاستیکی NBR قطر خارجی 36 ضخامت 3",
]
code_map = {t: [("C%02d" % i, "")] for i, t in enumerate(titles)}
raw_map = {t: t for t in titles}
dims_map = {t: E.extract_dimensions(t) for t in titles}
types_map = {t: E.detect_part_type(t) for t in titles}
idx = E.SearchIndex(list(code_map.keys()), code_map, raw_map, dims_map, types_map)

res = idx.search(E.normalize("مهره شش گوش M16"))
top_two_gap = res[0][1] - res[1][1] if len(res) > 1 else None
check("دو مهره هم‌امتیاز ← ابهام شناسایی می‌شود",
      len(res) > 1 and E.is_ambiguous(res),
      f"gap={top_two_gap:.2f} | top2={[t for t,_ in res[:2]]}")

res = idx.search(E.normalize("اورینگ NBR 36"))
check("تطبیق منحصربه‌فرد ← غیرمبهم",
      res and not E.is_ambiguous(res[:5]),
      f"top2={[(t, round(s,1)) for t,s in res[:2]]}")

print("\n■ رگرسیون — موارد قبلی:")
# تست‌های قبلی نباید بشکنند
sc = E.final_score(
    E.normalize("پیچ M16"), E.normalize("پیچ M27"),
    query_dims=E.extract_dimensions("پیچ M16"),
    choice_dims=E.extract_dimensions("پیچ M27"),
)
check("جریمه رزوه متفاوت سر جایش است", sc < 80, f"score={sc}")

total = len(results)
passed = sum(1 for _, c in results if c)
print("\n" + "=" * 60)
print(f"نتیجه: {passed}/{total} تست موفق")
if passed < total:
    for name, cond in results:
        if not cond:
            print(f"   ❌ {name}")
sys.exit(0 if passed == total else 1)
