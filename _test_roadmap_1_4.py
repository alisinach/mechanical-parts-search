# -*- coding: utf-8 -*-
"""تست موارد ۱ تا ۴ ROADMAP.md — تأیید رفتاری هر ۴ اصلاح."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import product_search_engine as E
from synonyms import SYNONYM_INDEX

PASS = "✅"
FAIL = "❌"
results = []

def check(item, name, cond, detail=""):
    status = PASS if cond else FAIL
    results.append((item, name, cond))
    print(f"  {status} {name}")
    if detail:
        print(f"     {detail}")

# ═══════════════════════════════════════════════════════════════
# مورد ۱: نیم‌فاصله (ZWNJ) و ارقام عربی
# ═════════ _STRIP_CHARS نباید ارقام عربی را حذف کند؛ ZWNJ → فاصله
# ═══════════════════════════════ digits survive, ZWNJ becomes space

print("\n■ مورد ۱: نیم‌فاصله و ارقام عربی")

# الف) ارقام عربی باید به لاتین تبدیل شوند (نه حذف)
s = E.normalize("قطر ٣٤ میلی")   # ٣۴ = ارقام عربی U+0663 U+0664
check("1a", "ارقام عربی ٣٤ → 34", "34" in s, f"normalize('قطر ٣٤ میلی') = '{s}'")

# ب) ممیز عربی ٫ نباید حذف شود
s = E.normalize("قطر ١٫٥")
check("1b", "ممیز عربی ١٫٥ → 1.5", "1.5" in s, f"'{s}'")

# ج) نیم‌فاصله باید به فاصله تبدیل شود (نه حذف، نه چسبیده)
s = E.normalize("کاسه‌نمد")
check("1c", "کاسه‌نمد → «کاسه نمد» (با فاصله)", s == "کاسه نمد", f"'{s}'")

# د) شکل با نیمفاصله و با فاصله یکسان نرمال می‌شوند؛
#    شکل چسبیده («کاسهنمد») از طریق SYNONYM_INDEX پوشش داده می‌شود.
n1 = E.normalize("کاسه‌نمد")     # با نیمفاصله
n2 = E.normalize("کاسه نمد")          # با فاصله
same = n1 == n2 == "کاسه نمد"
check("1d-1", "کاسه‌نمد و کاسه نمد یکسان نرمال می‌شوند", same,
      f"'{n1}' | '{n2}'")
t = E.detect_part_type("کاسهنمد صنعتی")
check("1d-2", "شکل چسبیده «کاسهنمد» هم seal تشخیص داده می‌شود", t == "seal",
      f"type={t}")

# هـ) اعراب عربی همچنان حذف شوند (رفتار قبلی حفظ شده)
s = E.normalize("پیچً آهنی")
check("1e", "اعراب (فتحه U+064B) حذف می‌شود", "ً" not in s and "پیچ" in s, f"'{s}'")

# ═══════════════════════════════════════════════════════════════
# مورد ۲: استخراج اندازه رزوه بدون دو نقطه
# ═══════════════════════════════ M16 / G1/2 / NPT از عنوان ساده

print("\n■ مورد ۲: استخراج رزوه (M16/G/NPT)")

d = E.extract_dimensions("پیچ M16 آهنی")
check("2a", "'پیچ M16' → thread='m16'", d.thread == "m16",
      f"thread={d.thread!r}")

d = E.extract_dimensions("مغزی G 1/2")
check("2b", "'مغزی G 1/2' → thread='g1/2'", d.thread == "g1/2",
      f"thread={d.thread!r}")

d = E.extract_dimensions("زانو NPT 3/4")
check("2c", "'NPT 3/4' → thread='npt3/4'", d.thread == "npt3/4",
      f"thread={d.thread!r}")

d = E.extract_dimensions("اتصال BSP 1/2 اینچ")
check("2d", "'BSP 1/2' → thread='bsp1/2'", d.thread == "bsp1/2",
      f"thread={d.thread!r}")

# رزوه متفاوت باید جریمه بگیرد در dimension_bonus
dq = E.extract_dimensions("پیچ M16")
dc = E.extract_dimensions("پیچ M20")
bonus = E.dimension_bonus(dq, dc)
check("2e", "رزوه متفاوت (M16 vs M20) → ضریب 0.5", bonus <= 0.55,
      f"dimension_bonus={bonus}")

# ═══════════════════════════════════════════════════ high score check
sc = E.final_score(
    E.normalize("پیچ M16"), E.normalize("پیچ M27"),
    query_dims=E.extract_dimensions("پیچ M16"),
    choice_dims=E.extract_dimensions("پیچ M27"),
)
check("2f", "«پیچ M16» در برابر «پیچ M27» امتیاز بالا نگیرد (<80)", sc < 80,
      f"final_score={sc}")

# ═══════════════════════════════════════════════════════════════
# مورد ۳: کسرهای اینچی
# ═══════════════════ 1/2 → 0.5 نه 1.2؛ و کسر بعد از کلید رزوه دست نخورده

print("\n■ مورد ۳: کسرهای اینچی")

s = E.normalize('لوله سایز 1/2 اینچ')
nums = E.extract_numbers(s)
check("3a", '1/2 → 0.5 (نه 1.2)', "0.5" in nums and "1.2" not in nums,
      f"numbers={sorted(nums)}")

s = E.normalize('شیر 3/4')
nums = E.extract_numbers(s)
check("3b", '3/4 → 0.75', "0.75" in nums and "3.4" not in nums,
      f"numbers={sorted(nums)}")

s = E.normalize('مغزی G 1/2')
check("3c", 'G 1/2 دست نخورده (رزوه)', "g 1/2" in s or "g1/2" in s, f"'{s}'")

# ممیز فارسی هنوز کار می‌کند
s = E.normalize('قطر 9/5')
nums = E.extract_numbers(s)
check("3d", 'ممیز فارسی 9/5 → 9.5', "9.5" in nums, f"numbers={sorted(nums)}")

# ═══════════════════════════════════════════════════════════════
# مورد ۴: داده‌های فاسد synonyms.py
# ═══════════════════════════════ آبbindه/sixteenth/فولایی/natal حذف شده؟

print("\n■ مورد ۴: پاکسازی synonyms.py")

bad_terms = [
    ("آبbindه مکانیکی", "آبbindه"),
    ("sixteenth انتقال", "sixteenth انتقال"),
    ("ورق فولایی", "فولایی"),
    ("بلوک فولایی", "فولایی"),
    ("واشر natal", "natal"),
]
for label, needle in bad_terms:
    all_forms = " | ".join(
        form for _, forms in __import__("synonyms").SYNONYM_GROUPS for form in forms
    )
    ok = needle.lower() not in all_forms.lower()
    check("4", f"حذف «{label}»", ok)

# شکل‌های صحیح جایگزین باید موجود باشند
required_forms = {
    "oring": ["اورینگ"],
    "seal": ["کاسه نمد", "oil seal", "مکانیکال سیل"],
    "plate": ["ورق فولادی"],
    "block": ["بلوک فولادی"],
    "shaft": ["شفت انتقال"],
}
groups = dict(__import__("synonyms").SYNONYM_GROUPS)
for canonical, forms_needed in required_forms.items():
    have = groups.get(canonical, [])
    missing = [f for f in forms_needed if f.lower() not in [x.lower() for x in have]]
    check("4+", f"گروه {canonical}: شکل‌های صحیح موجود", not missing,
          f"missing={missing}" if missing else "")

# تشخیص نوع قطعه برای موارد قبلاً خراب
t = E.detect_part_type("ورق فولادی 100×50")
check("4t1", "detect_part_type('ورق فولادی') → plate", t == "plate", f"type={t}")
t = E.detect_part_type("بلوک فولادی")
check("4t2", "detect_part_type('بلوک فولادی') → block", t == "block", f"type={t}")
t = E.detect_part_type("کاسه‌نمد شفت")
check("4t3", "detect_part_type('کاسه‌نمد شفت') → seal", t == "seal", f"type={t}")
t = E.detect_part_type("اورینگ لاستیکی OD=36")
check("4t4", "detect_part_type('اورینگ...') → oring", t == "oring", f"type={t}")

# ─────────────────────────── خلاصه ───────────────────────────
total = len(results)
passed = sum(1 for _, _, c in results if c)
print("\n" + "=" * 60)
print(f"نتیجه: {passed}/{total} تست موفق")
if passed == total:
    print("✅ همه موارد ۱ تا ۴ ROADMAP تأیید شد.")
else:
    print("❌ موارد زیر شکست خوردند:")
    for item, name, cond in results:
        if not cond:
            print(f"   - [{item}] {name}")
sys.exit(0 if passed == total else 1)
