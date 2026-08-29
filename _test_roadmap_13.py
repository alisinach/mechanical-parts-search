# -*- coding: utf-8 -*-
"""تست مورد ۱۳ ROADMAP: سیگنال جنس/متریال در امتیازدهی.

هدف: کلمه جنس (وایتون، NBR، لاستیک، فولادی و...) در رتبه‌بندی اثر بگذارد؛
  ۱) جنس یکسان → تقویت ملایم (MAT_MATCH_MULT)
  ۲) عامِ خانواده (لاستیک) با خاص همخانواده (NBR) سازگار است → بدون جریمه
  ۳) دو جنس خاص متفاوت (NBR در برابر وایتون) → جریمه (MAT_MISMATCH_MULT)
  ۴) در امتیاز برابر (سقف ۱۰۰)، نامزد هم‌جنس با کوئری مقدم است (شکست تساوی)
سناریوی کلیدی: G15 — «o-ring وایتون سایز 12*2» باید 372397 (وایتون) را
اول بیاورد نه 184556 (O-RING 12*2 بدون جنس) را.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import synonyms as S
import product_search_engine as E

results = []
def check(name, cond, detail=""):
    results.append((name, cond))
    print(f"  {'✅' if cond else '❌'} {name}")
    if detail:
        print(f"     {detail}")

print("■ ۱) ساختار MATERIAL_GROUPS / MATERIAL_INDEX در synonyms.py")

check("MATERIAL_GROUPS تعریف شده", hasattr(S, "MATERIAL_GROUPS"))
check("MATERIAL_INDEX تعریف شده", hasattr(S, "MATERIAL_INDEX"))
check("هر گروه ۴ عضوی است (canonical, family, is_generic, forms)",
      all(len(g) == 4 for g in S.MATERIAL_GROUPS))
check("وایتون → viton", S.MATERIAL_INDEX.get("وایتون", (None,))[0] == "viton")
check("fpm → viton", S.MATERIAL_INDEX.get("fpm", (None,))[0] == "viton")
check("لاستیک → rubber و عام است",
      S.MATERIAL_INDEX.get("لاستیک") == ("rubber", "elastomer", True))
check("nbr خاص است",
      S.MATERIAL_INDEX.get("nbr") == ("nbr", "elastomer", False))
check("کربن استیل (بیگرام) در ایندکس است", "کربن استیل" in S.MATERIAL_INDEX)
check("خانواده‌ها پوشش دارند: elastomer/metal/plastic/seal_mat",
      {fam for _, fam, _, _ in S.MATERIAL_GROUPS} ==
      {"elastomer", "metal", "plastic", "seal_mat"})

print("\n■ ۲) detect_material در موتور")

check("«اورینگ وایتون سایز 12*2*8» → viton",
      (E.detect_material("اورینگ وایتون سایز 12*2*8") or (None,))[0] == "viton")
check("«o ring nbr 70*56*7» → nbr",
      (E.detect_material("o ring nbr 70*56*7") or (None,))[0] == "nbr")
check("«اورینگ لاستیکی» → rubber (عام)",
      E.detect_material("اورینگ لاستیکی") == ("rubber", "elastomer", True))
check("«واشر گرافیتی سایز ۵۰» → graphite",
      (E.detect_material("واشر گرافیتی سایز 50") or (None,))[0] == "graphite")
check("«پیچ فولادی» → steel",
      (E.detect_material("پیچ فولادی") or (None,))[0] == "steel")
check("بیگرام «کربن استیل» تشخیص داده میشود",
      (E.detect_material("لوله کربن استیل") or (None,))[0] == "steel")
check("«تفلون» → ptfe",
      (E.detect_material("نوار تفلون") or (None,))[0] == "ptfe")
check("متن بدون جنس → None",
      E.detect_material("بلبرینگ 6204") is None)

print("\n■ ۳) material_bonus — منطق سازگاری")

viton = S.MATERIAL_INDEX["viton"]
nbr = S.MATERIAL_INDEX["nbr"]
rubber = S.MATERIAL_INDEX["لاستیک"]
steel = S.MATERIAL_INDEX["steel"]

check("جنس یکسان → MAT_MATCH_MULT",
      E.material_bonus(viton, viton) == E.MAT_MATCH_MULT)
check("دو خاص متفاوت (viton/nbr) → MAT_MISMATCH_MULT",
      E.material_bonus(viton, nbr) == E.MAT_MISMATCH_MULT)
check("عام لاستیک با NBR سازگار است → ۱.۰ (رگرسیون G13)",
      E.material_bonus(rubber, nbr) == 1.0)
check("NBR با عام لاستیک سازگار است → ۱.۰",
      E.material_bonus(nbr, rubber) == 1.0)
check("عام در برابر خانواده دیگر (لاستیک/فولاد) → خنثی ۱.۰",
      E.material_bonus(rubber, steel) == 1.0)
check("کوئری بدون جنس → ۱.۰", E.material_bonus(None, viton) == 1.0)
check("نامزد بدون جنس → ۱.۰", E.material_bonus(viton, None) == 1.0)
check("هر دو بدون جنس → ۱.۰", E.material_bonus(None, None) == 1.0)

print("\n■ ۴) final_score با پارامترهای جنس (سازگار با امضای قدیم)")

q = "اورینگ وایتون سایز 12*2"
c_match = "اورینگ وایتون سایز 12*2*8"
c_other = "اورینگ nbr سایز 12*2*8"

s_no_mat = E.final_score(q, c_match, 90.0)
s_none_explicit = E.final_score(q, c_match, 90.0,
                                query_material=None, choice_material=None)
check("بدون جنس = رفتار قدیمی (امضای قدیمی هنوز کار میکند)",
      s_no_mat == s_none_explicit, f"{s_no_mat} == {s_none_explicit}")

s_match = E.final_score(q, c_match, 90.0, query_material=viton, choice_material=viton)
s_mismatch = E.final_score(q, c_other, 90.0, query_material=viton, choice_material=nbr)
check("جنس موافق امتیاز را بالا میبرد", s_match > s_no_mat,
      f"{s_match} > {s_no_mat}")
check("جنس مخالف امتیاز را پایین میآورد", s_mismatch < s_no_mat,
      f"{s_mismatch} < {s_no_mat}")

print("\n■ ۵) SearchIndex — سازگاری عقبگرد + materials_map")

check("ساخت با ۵ آرگومان موقعیتی (مثل تستهای قدیم) هنوز کار میکند",
      E.SearchIndex([], {}, {}, {}, {}).materials_map == {})
idx_empty = E.SearchIndex([], {}, {}, {}, {}, {"k": viton})
check("آرگومان ششم materials_map ذخیره میشود",
      idx_empty.materials_map == {"k": viton})
check("CACHE_VERSION به ۷ ارتقا یافته (کش قدیمی خودبه‌خود باطل میشود)",
      E.CACHE_VERSION == 7)

print("\n■ ۶) شکست تساوی در search() — سناریوی G15")

# دو نامزد واقعی G15: هر دو سقف ۱۰۰ میگیرند؛ فقط جنس تمایز میدهد.
raws = ["O-RING 12*2", "اورینگ وایتون سایز 12*2*8"]
codes = ["184556", "372397"]
keys = [E.normalize(t) for t in raws]
code_map = {k: [(c, "")] for k, c in zip(keys, codes)}
raw_map = dict(zip(keys, raws))
dims_map = {k: E.extract_dimensions(k) for k in keys}
types_map = {k: E.detect_part_type(k) for k in keys}
materials_map = {}
for k in keys:
    m = E.detect_material(k)
    if m is not None:
        materials_map[k] = m

idx = E.SearchIndex(keys, code_map, raw_map, dims_map, types_map, materials_map)
res = idx.search(E.normalize("o-ring وایتون سایز 12*2"))

check("هر دو نامزد در نتایج هستند", len(res) >= 2,
      f"{len(res)} نتیجه")
if len(res) >= 2:
    top_key, top_score = res[0]
    check("رتبه ۱ = نامزد وایتون (372397) نه O-RING خالی (184556)",
          top_key == keys[1],
          f"رتبه۱: {raw_map.get(top_key, top_key)} ({top_score:g})")
    check("جنس کوئری خودکار تشخیص داده شد (بدون آرگومان query_material)",
          top_key == keys[1] and materials_map.get(top_key) == viton)
    # اگر هر دو سقف ۱۰۰ باشند، فقط شکست تساوی میتواند ترتیب را درست کند
    if res[0][1] == res[1][1]:
        check("امتیاز برابر است و شکست تساوی جنس برنده را مشخص کرد",
              top_key == keys[1], f"هر دو {res[0][1]:g}")

print("\n■ ۷) رگرسیون: گروه rubber در SYNONYM_GROUPS دست نخورده")

src = open("synonyms.py", encoding="utf-8").read()
check("SYNONYM_GROUPS هنوز گروه rubber دارد (detect_part_type تغییر نکرده)",
      '"rubber"' in src and "SYNONYM_GROUPS" in src)
check("detect_part_type برای اورینگ هنوز نوع قطعه برمیگرداند",
      E.detect_part_type("اورینگ سایز 12*2") is not None)

# ── جمع‌بندی ──
passed = sum(1 for _, ok in results if ok)
total = len(results)
print(f"\n{'='*40}\nنتیجه: {passed}/{total} تست موفق")
sys.exit(0 if passed == total else 1)
