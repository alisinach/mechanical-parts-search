# -*- coding: utf-8 -*-
"""جستجوی نمونه سریع با موتور جستجو (برای run_engine.bat)."""
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, ".")
from product_search_engine import build_index, normalize, extract_dimensions, detect_part_type

print("بارگذاری ایندکس مرجع...")
index = build_index(total_file="tempTotalItem.xlsx")
print("ایندکس بارگذاری شد.")

query = normalize("گسکت روغنی")
q_dims = extract_dimensions(query)
q_type = detect_part_type(query)
results = index.search(query, q_dims, q_type, "blend")

print(f"\nنتایج برای: {query}")
print("=" * 40)
for i, (title, score) in enumerate(results[:5], 1):
    print(f"{i}. {title}: {score:.1f}%")
print("=" * 40)
print("جستجو تکمیل شد.")
