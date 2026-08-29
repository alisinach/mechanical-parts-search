#!/usr/bin/env python3
"""
موتور جستجوی قطعات مکانیکی - نسخه ساده
Simple Mechanical Parts Search Engine

استفاده:
python simple_search.py [فایل_فرم] [فایل_ادامه]

مثال:
python simple_search.py frm.xlsx ref.xlsx
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from product_search_engine import (
    build_index, normalize, extract_dimensions, detect_part_type,
    final_score, text_similarity
)


def main():
    """Running the search engine."""
    print("\n" + "="*50)
    print("       موتور جستجوی قطعات mecani")
    print("="*50 + "\n")

    # Get file names from arguments or use defaults
    form_file = sys.argv[1] if len(sys.argv) > 1 else 'completed_inventory_form_matched.xlsx'
    ref_file = sys.argv[2] if len(sys.argv) > 2 else 'tempTotalItem.xlsx'

    # Check if files exist
    if not os.path.exists(form_file):
        print(f"❌ فایل فرم پیدا نشد: {form_file}")
        print("Please place the file in the project folder or specify the full path.")
        return

    if not os.path.exists(ref_file):
        print(f"❌ فایل参照 پیدا نشد: {ref_file}")
        print("Please place the file in the project folder or specify the full path.")
        return

    print(f"\nبارگذاری ایندکس_reference: {ref_file}")
    index = build_index(total_file=ref_file)
    print("✓ ایندکس بارگذاری شد.\n")

    # Get search query
    query = input("نام یا توضیحات قطعه را وارد کنید: ").strip()
    if not query:
        print("❓ هیچ-inputی وارد نشده است.")
        return

    print(f"\nجستجو برای: {query}")
    print("در حال استخراج ابعاد و تشخیص نوع...")

    query_normalized = normalize(query)
    q_dims = extract_dimensions(query_normalized)
    q_type = detect_part_type(query_normalized)

    print(f"نوع قطعه: {q_type}")
    print(f"ابعاد استخراج‌شده: {q_dims.to_dict() if q_dims else 'ندارد'}")
    print()

    # Search
    print("در حال_rating...")
    results = index.search(query_normalized, q_dims, q_type, 'blend')

    print("\n" + "="*50)
    print("       🔍 نتایج جستجو")
    print("="*50 + "\n")

    if not results:
        print("❌ هیچ نتیجه-matchedی یافت نشد.")
        print("یک کلمه کلیدی یا دستور مختلف امتحان کنید.")
    else:
        print("شماره  |  قطعه |  امتیاز  |  کد")
        print("-"*50)
        for i, (title, score) in enumerate(results[:10], 1):
            print(f"  {i:2d}.  {title[:40]:40s}  {score:5.1f}%")
        print()

        # Show best match details
        best_title, best_score = results[0]
        print(f"🏆 بهترین_match: {best_title}")
        print(f"   امتیاز: {best_score:.1f}%")

    print("\n" + "="*50)
    print(" جستجو تکمیل شد. ")
    print("="*50 + "\n")


if __name__ == "__main__":
    main()