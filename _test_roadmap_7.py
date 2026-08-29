# -*- coding: utf-8 -*-
"""تست مورد ۷ ROADMAP: جریمه عدم تطبیق نوع قطعه."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import product_search_engine as E

results = []
def check(name, cond, detail=""):
    results.append((name, cond))
    print(f"  {'✅' if cond else '❌'} {name}")
    if detail:
        print(f"     {detail}")

print("■ تابع خالص part_type_bonus")

b = E.part_type_bonus("oring", "oring")
check("نوع یکسان → ۱.۱", b == E.TYPE_MATCH_MULT, f"bonus={b}")

# سناریوی کلیدی مورد ۷: کوئری «اورینگ» در برابر تطبیق متنیِ «گسکت»
b = E.part_type_bonus("oring", "gasket")
check("نوع متفاوت → ۰.۸ (قبلاً بی‌جریمه بود)", b == E.TYPE_MISMATCH_MULT, f"bonus={round(b,2)}")

b = E.part_type_bonus("oring", None)
check("کاندید بی‌نوع → خنثی ۱.۰", b == 1.0, f"bonus={b}")

b = E.part_type_bonus(None, "gasket")
check("کوئری بی‌نوع → خنثی ۱.۰ (جریمه فقط با شواهد)", b == 1.0, f"bonus={b}")

print("\n■ اثر روی امتیاز نهایی")

def score(q, c):
    return E.final_score(
        E.normalize(q), E.normalize(c),
        query_dims=E.extract_dimensions(q),
        choice_dims=E.extract_dimensions(c),
        query_type=E.detect_part_type(q),
        choice_type=E.detect_part_type(c),
    )

s_same = score("اورینگ لاستیکی OD=36 ضخامت 3", "اورینگ لاستیکی قطر خارجی 36 ضخامت 3")
check("هم‌نوع (اورینگ/اورینگ) ← تقویت ۱.۱ اعمال", s_same >= 95,
      f"score={s_same}")

# گسکت در برابر اورینگ — متن مشابه ولی نوع متفاوت؛ جریمه ×۰.۸ نسبت به
# حالتِ بدون بونوس نوع باید کاملاً مشخص باشد (جفت بدون تقویت ابعاد)
q, c = "گسکت لاستیکی سیاه", "اورینگ لاستیکی سیاه"
qt, ct = E.detect_part_type(q), E.detect_part_type(c)
base = E.text_similarity(E.normalize(q), E.normalize(c), "blend")
s_diff = score(q, c)
expected = round(min(100.0, base * E.TYPE_MISMATCH_MULT), 2)
check("نوع متفاوت (gasket/oring) ← دقیقاً base×۰.۸",
      abs(s_diff - expected) < 0.05 and s_diff < base,
      f"type={qt}/{ct} | final={s_diff} == base({round(base,2)})×0.8={expected}")

print("\n■ رگرسیون — موارد قبلی:")

sc = E.final_score(E.normalize("پیچ M16"), E.normalize("پیچ M27"),
                   query_dims=E.extract_dimensions("پیچ M16"),
                   choice_dims=E.extract_dimensions("پیچ M27"))
check("جریمه رزوه متفاوت سر جایش است (<80)", sc < 80, f"score={sc}")

total = len(results)
passed = sum(1 for _, c in results if c)
print("\n" + "=" * 60)
print(f"نتیجه: {passed}/{total} تست موفق")
if passed < total:
    for name, cond in results:
        if not cond:
            print(f"   ❌ {name}")
sys.exit(0 if passed == total else 1)
