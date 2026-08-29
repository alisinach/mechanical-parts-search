# -*- coding: utf-8 -*-
"""تست مورد ۱۰ ROADMAP: تبدیل واحد (اینچ/سانتی‌متر/متر ← mm) در استخراج ابعاد."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import product_search_engine as E

results = []
def check(name, cond, detail=""):
    results.append((name, cond))
    print(f"  {'✅' if cond else '❌'} {name}")
    if detail:
        print(f"     {detail}")

def dim(text):
    return E.extract_dimensions(text)

print("■ ۱) تبدیل واحد در مسیر کلید:مقدار")

d = dim("طول 6 اینچ")
check("اینچ ← mm (6 اینچ = 152.4)", d.length == 152.4, f"length={d.length}")

d = dim("length=150mm")
check("واحد چسبیده mm (length=150mm)", d.length == 150.0, f"length={d.length}")

d = dim("ضخامت 10mm")
check("واحد چسبیده فارسی‌کلید (ضخامت 10mm)", d.thickness == 10.0, f"t={d.thickness}")

d = dim("قطر خارجی 2 اینچ")
check("od با اینچ (2 اینچ = 50.8)", d.od == 50.8, f"od={d.od}")

d = dim("طول 5 سانتی متر")
check("سانتی‌متر ← mm (5 سانتی‌متر = 50)", d.length == 50.0, f"length={d.length}")

d = dim("طول 2 متر")
check("متر ← mm (2 متر = 2000)", d.length == 2000.0, f"length={d.length}")

print("\n■ ۲) واحدهای غیرطولی تبدیل نمی‌شوند")

d = dim("وزن 2 کیلوگرم")
check("وزن دست‌نخورده می‌ماند (kg)", d.weight == 2.0, f"weight={d.weight}")

d = dim("فشار 10 bar")
check("فشار دست‌نخورده می‌ماند (bar)", d.pressure == 10.0, f"pressure={d.pressure}")

print("\n■ ۳) مسیر چندبُعدی با پسوند واحد")
# نکته: جداکننده x استفاده میشود چون normalize علامت * را حذف میکند
# (محدودیت از پیش موجود — مسیر چندبُعدی فقط با x/× کار میکند)

d = dim("اورینگ 7x60x45 میلی متر")
check("L×W×H با پسوند میلی‌متر", d.length == 7.0 and d.width == 60.0 and d.height == 45.0,
      f"l/w/h={d.length}/{d.width}/{d.height}")

d = dim("اورینگ 2x0.5 اینچ")
check("دوجزئی با پسوند اینچ (2x0.5 → od=50.8 id=12.7)",
      d.od == 50.8 and d.id == 12.7, f"od/id={d.od}/{d.id}")

d = dim("اورینگ 190x150x25mm")
check("واحد چسبیده mm در چندبُعدی", d.length == 190.0 and d.height == 25.0,
      f"l/w/h={d.length}/{d.width}/{d.height}")

d = dim("اورینگ 7x60x45")
check("بدون پسوند ← بدون تبدیل (رگرسیون)", d.length == 7.0 and d.height == 45.0,
      f"l/w/h={d.length}/{d.width}/{d.height}")

print("\n■ ۴) محافظت در برابر تطبیق اشتباه واحد")

d = dim("طول 2 internal")
check("«2 internal» اشتباهاً اینچ نمی‌گیرد", d.length == 2.0, f"length={d.length}")

print("\n■ ۵) اعداد خام تبدیل نمی‌شوند (مسیر مقایسه متنی)")

d = dim("طول 6 اینچ")
check("raw_numbers فقط عدد اصلی دارد (نه 152.4)",
      d.raw_numbers == {"6"}, f"raw={d.raw_numbers}")

print("\n■ ۶) اثر روی امتیازدهی — تطبیق واحد-متفاوت")

# کوئری اینچی در برابر عنوان میلی‌متری: توافق ساختاریافته روی length
qd = dim("طول 6 اینچ")
cd = dim("طول 152.4")
b = E.dimension_bonus(qd, cd)
check("dimension_bonus: 6 اینچ ≡ 152.4 → توافق کامل (DIM_MAX)",
      abs(b - E.DIM_MAX) < 1e-9, f"bonus={b}")

# بدون تبدیل واحد، این دو «مختلف» تشخیص داده می‌شدند (6 در برابر 152.4)
qd2 = dim("طول 6")
b2 = E.dimension_bonus(qd2, cd)
check("کنترل: 6 (بدون واحد) در برابر 152.4 → عدم توافق (DIM_FLOOR)",
      abs(b2 - E.DIM_FLOOR) < 1e-9, f"bonus={b2}")

print("\n■ ۷) رگرسیون — موارد قبلی")

d = dim("پیچ M16")
check("رزوه M16 هنوز رشته‌ای است", d.thread == "m16", f"thread={d.thread}")

d = dim("npt 3/4")
check("رگرسیون npt/bsp: thread=npt3/4 (نه عدد)", d.thread == "npt3/4", f"thread={d.thread}")

d = dim("اورینگ لاستیکی قطر داخلی 141mm و ضخامت 4mm")
check("رگرسیون عنوان واقعی: id=141 t=4", d.id == 141.0 and d.thickness == 4.0,
      f"id={d.id} t={d.thickness}")

total = len(results)
passed = sum(1 for _, c in results if c)
print("\n" + "=" * 60)
print(f"نتیجه: {passed}/{total} تست موفق")
if passed < total:
    for name, cond in results:
        if not cond:
            print(f"   ❌ {name}")
sys.exit(0 if passed == total else 1)
