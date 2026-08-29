# -*- coding: utf-8 -*-
"""
تطبیق محصولات «فرم درخواست تعریف قلم» با فایل کلی tempTotalItem
----------------------------------------------------------------
⚠️ این فایل دیگر موتور مستقل نیست (مورد ۱۱ ROADMAP — ۲۰۲۶/۰۸/۲۵).

قبلاً اینجا یک کپی منشعب‌شده از منطق جستجو بود (نرمالسازی قدیمی، امتیازدهی
پلهای، بدون ابعاد ساختاریافته/نوع قطعه/سیگنال ابهام) و هر اجرایش کش مشترک
`_totalitem_cache.pkl` را با CACHE_VERSION قدیمی بازنویسی میکرد. حالا فقط
یک **پوسته نازک** روی موتور واحد است:

    product_search_engine.py

همه منطق (نرمالسازی، ایندکس، امتیازدهی، خروجی) در موتور واحد زندگی میکند؛
این اسکریپت صرفاً همان رفتار پیشفرض قدیمی را با آرگومانهای CLI موتور بازتولید
میکند تا دستورهای قبلی همچنان کار کنند:

اجرا:
    python match_form_to_total.py
معادل است با:
    python product_search_engine.py completed_inventory_form.xlsx
"""
from __future__ import annotations

import sys

from product_search_engine import (
    DEFAULT_FORM_FILE,
    DEFAULT_SCORER,
    DEFAULT_THRESHOLD,
    DEFAULT_TOP_N,
    SearchIndex,
    build_index,
    extract_dimensions,
    final_score,
    normalize,
    process_form,
    write_csv,
    main as _engine_main,
)

__all__ = [
    "DEFAULT_FORM_FILE", "DEFAULT_SCORER", "DEFAULT_THRESHOLD", "DEFAULT_TOP_N",
    "SearchIndex", "build_index", "extract_dimensions", "final_score",
    "normalize", "process_form", "write_csv", "main",
    "THRESHOLD", "TOP_N", "SCORER", "FORM_FILE",
]

# سازگاری با اسکریپتهای قدیمی که این ثابتها را میخواندند:
THRESHOLD = DEFAULT_THRESHOLD
TOP_N = DEFAULT_TOP_N
SCORER = DEFAULT_SCORER
FORM_FILE = DEFAULT_FORM_FILE


def main() -> None:
    """اجرای بدون آرگومان = رفتار پیشفرض قدیمی؛ با آرگومان = عبور به CLI موتور."""
    if len(sys.argv) > 1:
        _engine_main()
        return

    # بازتولید main() موتور با مقادیر پیشفرض (فرم استاندارد + مرجع پیشفرض)
    sys.argv = [sys.argv[0], DEFAULT_FORM_FILE]
    _engine_main()


if __name__ == "__main__":
    main()
