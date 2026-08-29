# -*- coding: utf-8 -*-
"""تست مورد ۱۱ ROADMAP: موتور واحد — حذف موتور موازی قدیمی.

match_form_to_total.py دیگر منطق مستقل ندارد؛ پوسته‌ای نازک روی
product_search_engine است. این تستها تأیید میکنند که:
  ۱) هیچ کپی منشعبی از منطق (نرمالسازی/ایندکس/امتیازدهی) باقی نمانده
  ۲) wrapper همان نقطه‌ورودی موتور واحد است
  ۳) رفتار CLI قدیمی (اجرای بدون آرگومان) حفظ شده
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import inspect

import match_form_to_total as M
import product_search_engine as E

results = []
def check(name, cond, detail=""):
    results.append((name, cond))
    print(f"  {'✅' if cond else '❌'} {name}")
    if detail:
        print(f"     {detail}")

print("■ ۱) موتور قدیم دیگر منطق مستقل ندارد")

src = inspect.getsource(M)
check("کلاس Index مستقل حذف شده", "class Index" not in src)
check("build_index مستقل حذف شده", "def build_index" not in src)
check("final_score مستقل حذف شده", "def final_score" not in src)
check("normalize مستقل حذف شده", "def normalize" not in src)
check("process_form مستقل حذف شده", "def process_form" not in src)
check("ایندکس معکوس مستقل حذف شده", "_build_inverted_index" not in src)
check("pickle/کش مستقل حذف شده", "pickle" not in src)

print("\n■ ۲) wrapper به موتور واحد وصل است")

check("build_index همان موتور واحد است", M.build_index is E.build_index)
check("process_form همان موتور واحد است", M.process_form is E.process_form)
check("write_csv همان موتور واحد است", M.write_csv is E.write_csv)
check("SearchIndex از موتور واحد می‌آید", M.SearchIndex is E.SearchIndex)
check("normalize از موتور واحد می‌آید", M.normalize is E.normalize)
check("extract_dimensions از موتور واحد می‌آید",
      M.extract_dimensions is E.extract_dimensions)

print("\n■ ۳) سازگاری ثابتها و CLI قدیمی")

check("THRESHOLD قدیمی = آستانه پیشفرض موتور", M.THRESHOLD == E.DEFAULT_THRESHOLD,
      f"THRESHOLD={M.THRESHOLD}")
check("TOP_N قدیمی = TOP-N پیشفرض موتور", M.TOP_N == E.DEFAULT_TOP_N,
      f"TOP_N={M.TOP_N}")
check("SCORER قدیمی = scorer پیشفرض موتور", M.SCORER == E.DEFAULT_SCORER,
      f"SCORER={M.SCORER}")
check("FORM_FILE قدیمی = فرم پیشفرض موتور",
      M.FORM_FILE == E.DEFAULT_FORM_FILE, f"FORM_FILE={M.FORM_FILE}")
check("main() در wrapper تعریف شده", callable(getattr(M, "main", None)))

print("\n■ ۴) نرمالسازی واحد — باگهای قدیمی در مسیر wrapper نیستند")

# موتور قدیم ارقام عربی را حذف میکرد (باگ مورد ۱) و کسر را خراب میکرد (مورد ۳)
check("ارقام عربی تبدیل میشوند (نه حذف)",
      M.normalize("قطر ٣٦") == "قطر 36", f"norm={M.normalize('قطر ٣٦')!r}")
check("کسر اینچی درست تبدیل میشود (1/2 → 0.5)",
      "0.5" in M.normalize('لوله 1/2'), f"norm={M.normalize('لوله 1/2')!r}")
check("نیمفاصله → فاصله",
      M.normalize("کاسه‌نمد") == "کاسه نمد", f"norm={M.normalize('کاسه‌نمد')!r}")

print("\n■ ۵) امتیازدهی واحد — مسیر wrapper همه ضریبهای جدید را دارد")

qd = E.extract_dimensions("اورینگ قطر خارجی 36 ضخامت 3")
cd = E.extract_dimensions("اورینگ قطر خارجی 36 ضخامت 3")
s_match = E.final_score("اورینگ قطر خارجی 36 ضخامت 3",
                        "اورینگ قطر خارجی 36 ضخامت 3",
                        90.0, "blend", qd, cd, "seal", "seal")
s_mismatch = E.final_score("اورینگ قطر خارجی 36 ضخامت 3",
                           "اورینگ قطر خارجی 44 ضخامت 3.5",
                           90.0, "blend", qd,
                           E.extract_dimensions("اورینگ قطر خارجی 44 ضخامت 3.5"),
                           "seal", "seal")
check("ابعاد همسان تقویت میشوند (> پایه 90)", s_match > 90.0, f"score={s_match}")
check("ابعاد متفاوت جریمه میشوند (< پایه 90)", s_mismatch < 90.0,
      f"score={s_mismatch}")

total = len(results)
passed = sum(1 for _, c in results if c)
print("\n" + "=" * 60)
print(f"نتیجه: {passed}/{total} تست موفق")
if passed < total:
    for name, cond in results:
        if not cond:
            print(f"   ❌ {name}")
sys.exit(0 if passed == total else 1)
