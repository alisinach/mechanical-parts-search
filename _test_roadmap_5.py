# -*- coding: utf-8 -*-
"""تست مورد ۵ ROADMAP: بازیابی نامزد (trigram + مترادف + IDF)."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import product_search_engine as E

results = []
def check(name, cond, detail=""):
    results.append((name, cond))
    print(f"  {'✅' if cond else '❌'} {name}")
    if detail:
        print(f"     {detail}")

# ─────────────────────── ساخت ایندکس کوچک آزمایشی ───────────────────────
titles = [
    "پیچ سر شش گوش آهنی 8.8 M16 طول 50",
    "پیچ سر شش گوش آهنی 8.8 M12 طول 40",
    "مهره شش گوش آهنی M16",
    "اورینگ لاستیکی NBR قطر خارجی 36 ضخامت 3",
    "اورینگ لاستیکی ویتون قطر خارجی 50 ضخامت 4",
    "کاسه نمد شفت پمپ سایز 30",
    "گسکت گرافیتی دوردار RF قطر خارجی 100 قطر داخلی 89",
    "بلبرینگ شیار عمیق 6205",
    "لوله گالوانیزه سایز 1/2 اینچ",
    "لوله فولادی بی درز قطر خارجی 114",
    "زانوی PVC سایز 25",
    "شیر توپی برنجی سایز 1/2",
]
code_map = {t: [("C%02d" % i, "")] for i, t in enumerate(titles)}
raw_map = {t: t for t in titles}
dims_map = {t: E.extract_dimensions(t) for t in titles}
types_map = {t: E.detect_part_type(t) for t in titles}
idx = E.SearchIndex(list(code_map.keys()), code_map, raw_map, dims_map, types_map)

print("■ ۵-الف: تحمل غلط املایی (trigram)")
# «پیچ» با غلط املایی شدید → قبلاً صفر نامزد می‌داد
res = idx.search(E.normalize("پيچ سر شش گوش M16"))
top = res[0][0] if res else None
check("«پیخ/پيچ» با غلط املایی نامزد پیدا می‌کند", len(res) > 0,
      f"{len(res)} نامزد | بهترین: {top}")

res = idx.search(E.normalize("اورینگ لاستیک NBR 36"))   # «لاستیک» بدون ی
check("کوئری با غلط جزئی هم جواب می‌دهد (رتبه ۱ درست)",
      len(res) > 0 and "NBR" in res[0][0],
      f"بهترین: {res[0] if res else '—'}")

print("\n■ ۵-ب: بسط مترادف در بازیابی")
# کوئری «o-ring» باید مستقیم به عنوان فارسی «اورینگ ...» برسد
res = idx.search(E.normalize("o-ring NBR"))
found = any("اورینگ" in t for t, s in res[:3])
check("«o-ring» به «اورینگ» فارسی می‌رسد", found,
      f"بهترین ۳: {[t for t, _ in res[:3]]}")

# کوئری «oil seal» → کاسه نمد
res = idx.search(E.normalize("oil seal شفت 30"))
found = any("کاسه نمد" in t for t, s in res[:3])
check("«oil seal» به «کاسه نمد» می‌رسد", found,
      f"بهترین ۳: {[t for t, _ in res[:3]]}")

# کوئری «washer flat» → واشر تخت (در داده نیست ولی گسکت/واشر گروه مشترک)
res = idx.search(E.normalize("ball bearing 6205"))
check("«ball bearing» → بلبرینگ", any("بلبرینگ" in t for t, _ in res[:3]),
      f"بهترین: {res[0][0] if res else '—'}")

print("\n■ ۵-ج: وزن IDF (توکن پرتکرار حذف نمی‌شود)")
# کوئری فقط «پیچ» — قبلاً حذف کامل می‌شد چون پرتکرار است؛ حالا کم‌وزن می‌ماند
res = idx.search(E.normalize("پیچ"))
check("کوئری تک‌توکنی «پیچ» نتایج می‌دهد", len(res) > 0,
      f"{len(res)} نتیجه | بهترین: {res[0] if res else '—'}")

res = idx.search(E.normalize("لوله"))
check("کوئری تک‌توکنی «لوله» نتایج می‌دهد", len(res) > 0 and "لوله" in res[0][0],
      f"بهترین: {res[0][0] if res else '—'}")

# توکن کمیاب هنوز غالب است: «6205» باید بلبرینگ را اول بیاورد
res = idx.search(E.normalize("6205"))
check("توکن کمیاب «6205» غالب است", res and "بلبرینگ" in res[0][0],
      f"بهترین: {res[0][0] if res else '—'}")

# ─────────────────────── رگرسیون: رفتار قبلی حفظ شده؟ ───────────────────────
print("\n■ رگرسیون — امتیازدهی ابعادی/رزوه دست نخورده:")
sc = E.final_score(
    E.normalize("پیچ M16"), E.normalize("پیچ M27"),
    query_dims=E.extract_dimensions("پیچ M16"),
    choice_dims=E.extract_dimensions("پیچ M27"),
)
check("رزوه متفاوت همچنان جریمه دارد", sc < 80, f"score={sc}")

sc = E.final_score(
    E.normalize("اورینگ OD=36 ضخامت 3"), E.normalize("اورینگ OD=36 ضخامت 3"),
)
check("عنوان یکسان = امتیاز بالا", sc >= 95, f"score={sc}")

total = len(results)
passed = sum(1 for _, c in results if c)
print("\n" + "=" * 60)
print(f"نتیجه: {passed}/{total} تست موفق")
if passed < total:
    for name, cond in results:
        if not cond:
            print(f"   ❌ {name}")
sys.exit(0 if passed == total else 1)
