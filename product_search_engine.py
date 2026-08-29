# -*- coding: utf-8 -*-
"""
موتور جستجوی جامع محصولات مکانیکی
====================================
تبدیل اسکریپت تطبیق پیشین به یک موتور ماژولار و قابل گسترش که با هر فایل
Excel حاوی شرح قطعات مکانیکی کار می‌کند.

استفاده:
    python product_search_engine.py فرم.xlsx
    python product_search_engine.py فرم.xlsx --ref مرجع.xlsx --threshold 90
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import pickle
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import openpyxl
from openpyxl.styles import Alignment, PatternFill
from openpyxl.utils import get_column_letter

# ماژول مترادف‌ها
from synonyms import (
    SYNONYM_INDEX,
    DIMENSION_INDEX,
    TYPE_FORMS,
    UNIT_KEYS,
    UNIT_TO_MM,
    MATERIAL_INDEX,
    build_synonym_index,
    build_dimension_index,
)

# ────────────────────────────── تنظیمات پیش‌فرض ──────────────────────────────

DEFAULT_TOTAL_FILE = "tempTotalItem.xlsx"
DEFAULT_TOTAL_SHEET = "TotalItem"
DEFAULT_THRESHOLD = 95.0
DEFAULT_TOP_N = 5
DEFAULT_SCORER = "blend"          # blend | token_set | token_sort | wratio | ratio
DEFAULT_FORM_FILE = "completed_inventory_form.xlsx"
CACHE_FILE = "_totalitem_cache.pkl"
CACHE_VERSION = 7                 # نسخه کش (تغییر با تغییر نرمالسازی/الگوریتم)
OUT_SUFFIX = "_matched"
CSV_REPORT = "similarity_report.csv"

# ستون‌های فایل مرجع (شماره از ۱)
COL_STRUCTURE = 3    # ساختار (قلم / طبقه / کلاس)
COL_ITEM_CODE = 4    # کد شناسایی
COL_TECH_CODE = 5    # کد فنی
COL_TITLE = 6        # عنوان

# ردیف/ستون پیش‌فرض در فرم (بعداً خودکار تشخیص داده می‌شود)
DEFAULT_HEADER_ROW = 6
DEFAULT_DESC_COL = 5

ONLY_ITEM_ROWS = True           # فقط ردیف‌های «قلم» فایل مرجع
CANDIDATE_LIMIT = 4000          # حداکثر نامزد برای امتیازدهی دقیق
HIGHLIGHT = True

FILL_GOOD = PatternFill("solid", fgColor="C6EFCE")   # سبز: بالای آستانه
FILL_HEAD = PatternFill("solid", fgColor="D9E1F2")   # آبی کمرنگ: سرستون
FILL_WARN = PatternFill("solid", fgColor="FFEB9C")   # زرد کمرنگ: مبهم — نیاز به بررسی

# ─────────────────────────── بررسی وابستگی‌ها ───────────────────────────

try:
    from rapidfuzz import fuzz, process as rf_process
    HAVE_RAPIDFUZZ = True
except ImportError:
    HAVE_RAPIDFUZZ = False
    import difflib

# ─────────────────────────── نرمال‌سازی متن ───────────────────────────

# نگاشت حروف فارسی/عربی
_AR_FA_MAP = {
    "ي": "ی", "ك": "ک", "ﮎ": "ک", "ﮏ": "ک", "ﮐ": "ک", "ﮑ": "ک",
    "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ؤ": "و", "ئ": "ی", "ى": "ی", "ﻻ": "لا",
    "٫": ".", "،": " ", "؛": " ", "٬": " ",
}

# ارقام فارسی/عربی → لاتین
_DIGIT_MAP = {ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
_DIGIT_MAP.update({ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")})

# الگوهای regex
# اعراب عربی (U+064B-065F)، الف فوقانی (U+0670)، کشیده، ZWJ و کاراکترهای جهتی/BOM.
# مهم: ارقام عربی ٠-٩ و ممیز ٫ عمداً حذف نمی‌شوند — باید توسط _DIGIT_MAP تبدیل شوند.
_STRIP_CHARS = re.compile("[ً-ٰٟـ‍‎‏﻿]")
_ZWNJ = re.compile("‌+")            # نیم‌فاصله → فاصله (کاسه‌نمد → کاسه نمد)
_DECIMAL_SEP = re.compile(r"(?<=\d)[.,٫،](?=\d)")   # ممیز بین دو رقم (بدون «/» — کسرها را _FRACTION بررسی می‌کند)
_FRACTION = re.compile(r"(?<![A-Za-z0-9])(\d+)\s*/\s*(\d+)")  # کسر اینچی (1/2) یا ممیز فارسی (9/5)
_DASH = re.compile(r"[–—−-]+")                             # خط تیره‌ها
_PUNCT = re.compile(r"[\"'`^~!@#$%&*()\[\]{}<>?\\|:;,،؛+=_]+")
_SPACES = re.compile(r"\s+")

# استخراج اعداد (شامل اعشار با ممیز)
_NUM_RE = re.compile(r"\d+(?:[.]\d+)?")


def _frac_to_num(m: "re.Match") -> str:
    """تبدیل کسر/ممیز فارسی به عدد.

    مخرج بزرگ‌تر از صورت → کسر اینچی (1/2 → 0.5)
    غیر این صورت → ممیز فارسی (9/5 → 9.5)
    """
    num, den = m.group(1), m.group(2)
    try:
        n, d = int(num), int(den)
    except ValueError:
        return m.group(0)
    if d == 0:
        return m.group(0)
    if d > n:
        return f"{n / d:g}"
    return f"{num}.{den}"


# کلیدواژه‌های رزوه که کسر بعد از آن‌ها نباید به اعشار تبدیل شود (G 1/2 → g1/2)
_THREAD_KW_PREFIX = re.compile(r"(?:m|g|npt|bsp[pt]?|unc|unf|pg)\s*$", re.IGNORECASE)


def _convert_fractions(s: str) -> str:
    """تبدیل کسرها به اعشار، به‌جز کسرهای اندازه رزوه (G 1/2، NPT 3/4)."""
    def repl(m: "re.Match") -> str:
        prefix = s[max(0, m.start() - 6):m.start()]
        if _THREAD_KW_PREFIX.search(prefix):
            return m.group(0)      # اندازه رزوه — دست نخورد
        return _frac_to_num(m)
    return _FRACTION.sub(repl, s)


def normalize(text: Optional[str]) -> str:
    """یکسان‌سازی متن فارسی/لاتین برای مقایسه.

    نکته مهم: اعداد اعشاری حفظ می‌شوند (10.5، 9/5، 10،5 → 10.5)
    تا تطبیق ابعاد/ضخامت دقیق باشد.
    """
    if text is None:
        return ""
    s = unicodedata.normalize("NFKC", str(text))
    s = _STRIP_CHARS.sub("", s)
    s = s.translate(_DIGIT_MAP)
    s = _ZWNJ.sub(" ", s)           # نیم‌فاصله → فاصله
    s = _convert_fractions(s)  # کسرها → اعشار (1/2 → 0.5، 9/5 → 9.5)
    s = _DECIMAL_SEP.sub(".", s)    # ممیزها → نقطه (قبل از تبدیل «،» به فاصله)
    for a, b in _AR_FA_MAP.items():
        if a in s:
            s = s.replace(a, b)
    s = _PUNCT.sub(" ", s)
    s = _DASH.sub(" ", s)           # «SPC4500-04022019» → دو عدد مجزا
    return _SPACES.sub(" ", s).strip().lower()


def extract_numbers(text: str) -> set[str]:
    """مجموعه اعداد یک متن نرمال‌شده؛ 10.5 و 10 و 10.0 یکی محسوب می‌شوند."""
    out = set()
    for m in _NUM_RE.finditer(text):
        v = m.group(0)
        if "." in v:
            v = v.rstrip("0").rstrip(".")
        if v:
            out.add(v)
    return out


# ─────────────────────────── استخراج ابعاد ساختاریافته ───────────────────────────

# ── باگ کشف‌شده حین مورد ۶: normalize علامت‌های = و : را به فاصله تبدیل می‌کند،
# پس جداکننده «فقط [=:]]» هرگز در متنِ نرمال‌شده نمی‌گیرد و استخراج ساختاریافته
# ابعاد عملاً کد مرده بود — همه امتیازها فقط از مسیر اعداد خام می‌آمدند.
# راه‌حل: همه کلیدها فاصله را هم جداکننده بپذیرند؛ برای مخفف‌های پرابهام
# (t، l، w، h، c ...) شرط محافظتی «کلیدِ کاملِ مستقل» با (?<!\w) کافی است.
# الگوهای چندبعدی L×W×H هم پوشش داده می‌شوند (_MULTI_DIM_RE).
_DIM_KEYS_LOOSE = (
    r"od|id|قطر\s*(?:خارجی|بیرونی|داخلی|درونی|خارج|داخل)?|diameter|dia|size|سایز|dn|اندازه"
    r"|ضخامت|thickness|طول|length|عرض|width|ارتفاع|height|قد"
    r"|فشار\s*کاری|فشار|pressure|دما|temperature|temp"
    r"|وزن|weight|جرم|mass|ظرفیت"
)
_DIM_KEYS_ABBREV = (
    r"t|thk|l|len|w|wid|h|ht|d|c|سانتیگراد|درجه|wt|wll|pn|wp|bar|psi"
    r"|گام\s*رزوه"
)
# نکته: npt/bsp عمداً در الگوی کلید:مقدار نیستند — اندازه رزوه (npt 3/4) توسط
# _THREAD_RE استخراج و در thread به‌صورت رشته («npt3/4») ذخیره می‌شود؛ اگر اینجا
# بگیریم، مقدار عددی ۳٫۴ روی آن بازنویسی می‌شد. (رگرسیون تست 2c/2d مورد ۲)
_DIM_VAL = r"(?P<val>\d+(?:[.,/]\d+)?)"

# الگوهای ابعاد چندگانه: 190×150×25، 7*60*45، 100x50x5
_MULTI_DIM_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*[×x*]\s*\d+(?:[.,]\d+)?(?:\s*[×x*]\s*\d+(?:[.,]\d+)?)*(?!\d)"
)

# اندازه رزوه: M16، G1/2، NPT 1/2، BSP، UNC ...
_THREAD_RE = re.compile(
    r"\b(?P<kind>m|g|npt|bsp[pt]?|unc|unf|pg)\s*"
    r"(?P<size>\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?)(?!\d)",
    re.IGNORECASE,
)


# ── مورد ۱۰ ROADMAP — تبدیل واحد به mm ──
# UNIT_KEYS تعریف شده بود ولی هرگز استفاده نمی‌شد؛ نرمال‌سازی واحد
# (اینچ↔میلیمتر) که در PLAN.md هم وعده داده شده بود پیاده نشده بود.
# شکل‌های نوشتاری هر واحد (مرتب‌شده بر اساس طول نزولی تا «میلیمتر» قبل از «میل»
# گرفته شود) → الگوی توکنِ مستقل بعد از مقدار.
def _unit_pattern(forms: list[str]) -> str:
    return "|".join(
        re.escape(f.strip().lower()) for f in sorted(forms, key=len, reverse=True)
        if f.strip()
    )


_UNIT_MM = _unit_pattern(UNIT_KEYS["mm"])
_UNIT_CM = _unit_pattern(UNIT_KEYS["cm"])
_UNIT_IN = _unit_pattern(UNIT_KEYS["inch"])
_UNIT_M = _unit_pattern(UNIT_KEYS["m"])
# ترتیب گروه‌ها مهم است: بلندترها اول («سانتی متر» قبل از «سانت»، «اینچی» قبل از «in»)
_UNIT_GROUP = rf"(?P<unit>(?:{_UNIT_MM}|{_UNIT_CM}|{_UNIT_IN}|{_UNIT_M})(?!\w))?"

# فاکتور هر شکل واحد ← mm؛ ساخته یک بار از روی UNIT_KEYS + UNIT_TO_MM
_UNIT_FACTOR: dict[str, float] = {}
for _u, _f in UNIT_TO_MM.items():
    for _form in UNIT_KEYS[_u]:
        _key = _form.strip().lower()
        if _key:
            _UNIT_FACTOR[_key] = _f

# واحدهای وزنی هم در الگوی مجازند ولی فاکتورشان ۱ است (kg/kg یکی است) —
# یعنی «وزن 2 کیلوگرم» و «وزن 2 کیلوگرم» تطبیق می‌کنند؛ تبدیل بین کمّیت‌ها انجام نمی‌شود.
for _form in UNIT_KEYS["kg"]:
    _key = _form.strip().lower()
    if _key and _key not in _UNIT_FACTOR:
        _UNIT_FACTOR[_key] = 1.0

# تبدیل واحد فقط برای فیلدهای خانوادهٔ طول معنا دارد؛ روی وزن/فشار/دما
# اعمال نمیشود («وزن 5 m» نباید ۵۰۰۰ شود — واحد آن کمّیتها kg/bar/°C است).
_LENGTH_FIELDS = frozenset(
    {"od", "id", "thickness", "length", "width", "height", "diameter"}
)


def _unit_factor(unit: Optional[str]) -> float:
    """فاکتور تبدیل شکل واحد به mm؛ None/ناشناخته ← ۱.۰."""
    if not unit:
        return 1.0
    return _UNIT_FACTOR.get(unit.strip().lower(), 1.0)


def _apply_unit(val: float, unit: Optional[str]) -> float:
    """تبدیل مقدار ساختاریافته به mm و گرد کردن تمیز (25.4×0.5=12.7 سالم بماند)."""
    out = val * _unit_factor(unit)
    return round(out, 6)


# الگوی کلید:مقدار حالا یک گروه واحدِ طولیِ اختیاری بعد از مقدار می‌پذیرد:
#   «طول 6 اینچ» / «length=150mm» / «قطر خارجی 12.7 میلی متر»
# kg/bar عمداً در گروه نیستند: وزن/فشار مقایسه واحد-ناباور می‌مانند (kg با kg).
# (?!\w) بعد از مقدار جلوی چسبیدن واحد به ادامهٔ توکن را می‌گیرد («315x75mm»
# هنوز مسیر الگوی چندبعدی است و اینجا گرفته نمی‌شود).
_DIM_VAL_UNIT = rf"{_DIM_VAL}\s*{_UNIT_GROUP}"

# ترتیب مهم است: عبارت بلندتر قبل از کوتاه‌تر (قطر خارجی قبل از قطر، فشار کاری قبل از فشار)
# هر دو الگو مقدار را با گروه واحدِ اختیاری می‌گیرند («ضخامت 10mm» چسبیده هم پوشش دارد).
# مخفف‌ها فقط وقتی که خودشان توکن کاملی هستند (نه داخل یک کلمه بلندتر مثل «steel»)؛
# شرط پایان (?!\w) بعد از واحد اختیاری می‌ماند تا «t 10mmx...» ادامهٔ توکن را نبلعد.
_DIM_PATTERN_LOOSE = re.compile(
    rf"(?<![\w])(?P<key>{_DIM_KEYS_LOOSE})(?:\s*[=:]\s*|\s+){_DIM_VAL_UNIT}",
    re.IGNORECASE,
)
_DIM_PATTERN_ABBREV = re.compile(
    rf"(?<![\w])(?P<key>{_DIM_KEYS_ABBREV})(?:\s*[=:]\s*|\s+){_DIM_VAL_UNIT}(?!\w)",
    re.IGNORECASE,
)


@dataclass
class Dimensions:
    """ابعاد استخراج‌شده از یک شرح."""
    od: Optional[float] = None
    id: Optional[float] = None
    thickness: Optional[float] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    diameter: Optional[float] = None
    thread: Optional[str] = None
    pressure: Optional[float] = None
    temperature: Optional[float] = None
    weight: Optional[float] = None
    raw_numbers: Optional[set[str]] = None  # همه اعداد برای مقایسه ساده

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v is not None}


def extract_dimensions(text: str) -> Dimensions:
    """استخراج ساختاریافته ابعاد از متن نرمال‌شده."""
    dims = Dimensions()
    norm = normalize(text)

    # ۱) اعداد خام برای مقایسه ساده
    dims.raw_numbers = extract_numbers(norm)

    # ۲) اندازه رزوه: M16، G1/2، NPT ...
    for m in _THREAD_RE.finditer(norm):
        if dims.thread is None:
            size = re.sub(r"\s+", "", m.group("size")).replace(",", ".")
            dims.thread = m.group("kind").lower() + size

    # ۳) جستجوی کلید: مقدار [واحد] — دو سطح (بخش الگوهای ابعاد، باگ جداکننده را ببینید).
    #    مورد ۱۰: اگر واحد طولی بعد از مقدار آمده باشد (اینچ/سانتی‌متر/متر)،
    #    مقدار به mm تبدیل می‌شود تا «طول 6 اینچ» با «طول 152.4» تطبیق کند.
    #    اعداد خام (raw_numbers) عمداً تبدیل نمی‌شوند — آن مسیر مقایسه متنی است.
    for pat in (_DIM_PATTERN_LOOSE, _DIM_PATTERN_ABBREV):
        for m in pat.finditer(norm):
            key_raw = re.sub(r"\s+", " ", m.group("key").lower())
            val_raw = m.group("val").replace(",", ".").replace("/", ".")
            try:
                val = float(val_raw)
            except ValueError:
                continue

            # نگاشت کلید به فیلد — thread فیلد رشته‌ایِ رزوه است و فقط توسط
            # _THREAD_RE پر می‌شود؛ مقدار عددی اینجا نباید آن را خراب کند.
            canonical = DIMENSION_INDEX.get(key_raw)
            if canonical and canonical != "thread":
                unit = m.group("unit") if canonical in _LENGTH_FIELDS else None
                setattr(dims, canonical, _apply_unit(val, unit))

    # ۴) الگوهای چندبعدی (L×W×H) — تلاش برای استخراج.
    #    مورد ۱۰: پسوند واحد بلافاصله بعد از آخرین جزء («7*60*45 میلی متر»،
    #    «2x0.5 اینچ»، «190x150x25mm») روی همهٔ اجزای همان عبارت اعمال می‌شود؛
    #    بدون پسوند ← فاکتور ۱.۰ (mm).
    for m in _MULTI_DIM_RE.finditer(norm):
        tail = norm[m.end():]
        um = re.match(r"\s*" + _UNIT_GROUP + r"(?!\w)", tail, re.IGNORECASE)
        factor = _unit_factor(um.group("unit")) if um else 1.0
        parts = re.split(r"\s*[×x*]\s*", m.group(0))
        vals = []
        for p in parts:
            try:
                vals.append(round(float(p.replace(",", ".")) * factor, 6))
            except ValueError:
                pass
        if len(vals) >= 3 and dims.length is None and dims.width is None and dims.height is None:
            dims.length, dims.width, dims.height = vals[0], vals[1], vals[2]
        elif len(vals) == 2 and dims.od is None and dims.id is None:
            dims.od, dims.id = max(vals), min(vals)

    return dims


# ─────────────────────────── تشخیص نوع قطعه ───────────────────────────

def detect_part_type(text: str) -> Optional[str]:
    """تشخیص نوع قطعه از روی متن (بر اساس SYNONYM_INDEX).

    ترتیب بررسی قطعی است تا نتیجه بین اجراها ثابت بماند:
    ۱) بی‌گرام‌ها به ترتیب موقعیت (عبارت دقیق‌تر مقدم است — «کاسه نمد» قبل از «شفت»)
    ۲) توکن‌های تکی به ترتیب موقعیت در متن
    """
    norm = normalize(text)
    words = norm.split()
    # ۱) بی‌گرام برای عبارت‌های دو کلمه‌ای (مقدم بر توکن تکی)
    for i in range(len(words) - 1):
        bigram = words[i] + " " + words[i + 1]
        if bigram in SYNONYM_INDEX:
            return SYNONYM_INDEX[bigram]
    # ۲) توکن‌های تکی به ترتیب ظاهر در متن
    for tok in words:
        if tok in SYNONYM_INDEX:
            return SYNONYM_INDEX[tok]
    return None


def detect_material(text: str) -> Optional[tuple]:
    """تشخیص جنس/متریال از روی متن (بر اساس MATERIAL_INDEX) — مورد ۱۳ ROADMAP.

    خروجی: (canonical, family, is_generic) یا None.
    ترتیب بررسی قطعی است (مثل detect_part_type): بیگرامها اول، بعد توکنهای تکی.
    """
    norm = normalize(text)
    words = norm.split()
    # ۱) بیگرام برای عبارتهای دو کلمهای («کربن استیل»، «cast iron»)
    for i in range(len(words) - 1):
        bigram = words[i] + " " + words[i + 1]
        if bigram in MATERIAL_INDEX:
            return MATERIAL_INDEX[bigram]
    # ۲) توکنهای تکی به ترتیب ظاهر در متن
    for tok in words:
        if tok in MATERIAL_INDEX:
            return MATERIAL_INDEX[tok]
    return None


# ─────────────────────────── موتور امتیازدهی ───────────────────────────

def _py_ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio() * 100.0


def _py_token_sort(a: str, b: str) -> float:
    return _py_ratio(" ".join(sorted(a.split())), " ".join(sorted(b.split())))


def _py_token_set(a: str, b: str) -> float:
    t1, t2 = set(a.split()), set(b.split())
    inter = " ".join(sorted(t1 & t2))
    s1 = (inter + " " + " ".join(sorted(t1 - t2))).strip()
    s2 = (inter + " " + " ".join(sorted(t2 - t1))).strip()
    return max(_py_ratio(inter, s1), _py_ratio(inter, s2), _py_ratio(s1, s2))


def text_similarity(query: str, choice: str, scorer: str) -> float:
    """امتیاز تشابه متنی خالص (۰-۱۰۰)."""
    if HAVE_RAPIDFUZZ:
        if scorer == "token_set":
            return fuzz.token_set_ratio(query, choice)
        if scorer == "wratio":
            return fuzz.WRatio(query, choice)
        if scorer == "token_sort":
            return fuzz.token_sort_ratio(query, choice)
        if scorer == "ratio":
            return fuzz.ratio(query, choice)
        # blend پیش‌فرض
        return 0.5 * fuzz.token_sort_ratio(query, choice) + 0.5 * fuzz.token_set_ratio(query, choice)
    else:
        if scorer == "ratio":
            return _py_ratio(query, choice)
        return 0.5 * _py_token_sort(query, choice) + 0.5 * _py_token_set(query, choice)


# ── ثابت‌های امتیازدهی ابعاد (مورد ۶) — تنظیم روی بنچمارک (موارد ۹)، نه حدس ──
DIM_MAX = 1.25             # حداکثر تقویت: همه ابعاد منطبق
DIM_FLOOR = 0.35           # حداقل ضریب: هیچ بُعدی منطبق نیست
DIM_NO_NUM_CHOICE = 0.55   # کوئری عدد دارد، کاندید ندارد
DIM_AGREE_SATURATION = 0.9  # نسبت توافق ≥ این مقدار → حداکثر تقویت
DIM_CROSS_MULT = 0.85      # هر دو فیلد ساختاریافته دارند ولی هیچ فیلد مشترکی نه

# فیلدهای ساختاریافته که تطبیقشان معنادار است (به‌جز thread که جداگانه سنجیده می‌شود)
_STRUCT_FIELDS = (
    "od", "id", "thickness", "length", "width", "height",
    "diameter", "pressure", "temperature", "weight",
)


def _split_code_numbers(nums: set[str]) -> tuple[set[str], set[str]]:
    """تفکیک اعداد به «ابعادی» و «کد/سریال/تاریخ» (مورد ۶ ROADMAP).

    عدد با بخش صحیح ≥۵ رقم (مثل 04022019 در «SPC4500-04022019») به احتمال زیاد
    کد/سریال/تاریخ است، نه بُعد فیزیکی — از مقایسه ابعاد حذف می‌شود تا امتیاز
    را منحرف نکند. مدل‌های ۴ رقمی مثل بلبرینگ 6205 عمداً ابعادی می‌مانند.
    """
    dims, codes = set(), set()
    for v in nums:
        if len(v.split(".", 1)[0]) >= 5:
            codes.add(v)
        else:
            dims.add(v)
    return dims, codes


def dimension_bonus(query_dims: Dimensions, choice_dims: Dimensions) -> float:
    """ضریب تقویت/کاهش بر اساس تطبیق ابعاد (نسخه مورد ۶ — پیوسته و ساختاریافته).

    اولویت سیگنال‌ها:
    ۱) فیلدهای ساختاریافته مشترک (od/id/thickness/...) — دقیق‌ترین شواهد
    ۲) اعداد خامِ ابعادی (بدون کد/سریال) — نگاشت پیوسته توافق ← [۰.۳۵، ۱.۲۵]
    ۳) رزوه — دو رزوه متفاوت یعنی دو کالای متفاوت (ضریب ۰.۵)

    خروجی: ضریب ضربی (۱.۰ = بی‌تأثیر، >۱ تقویت، <۱ جریمه).
    """
    if query_dims.raw_numbers is None or choice_dims.raw_numbers is None:
        return 1.0

    qd, _qc = _split_code_numbers(query_dims.raw_numbers)
    cd, _cc = _split_code_numbers(choice_dims.raw_numbers)

    # ۱) فیلدهای ساختاریافته: تعداد منطبق و متفاوت روی فیلدهایی که هر دو دارند
    m = x = 0
    for f in _STRUCT_FIELDS:
        qv = getattr(query_dims, f, None)
        cv = getattr(choice_dims, f, None)
        if qv is not None and cv is not None:
            if abs(qv - cv) <= 1e-9 * (1.0 + abs(qv)):
                m += 1
            else:
                x += 1

    if m + x > 0:
        # توافق ساختاریافته ← نگاشت پیوسته روی [FLOOR، MAX]
        agree = m / (m + x)
        base = DIM_FLOOR + (DIM_MAX - DIM_FLOOR) * min(
            agree / DIM_AGREE_SATURATION, 1.0)
    elif not qd:
        base = 1.0                        # کوئری عدد ابعادی ندارد → بی‌تأثیر
    elif not cd:
        base = DIM_NO_NUM_CHOICE          # کاندید عددی ندارد → جریمه
    else:
        # ۲) اعداد خام ابعادی — همان نگاشت پیوسته (دیگر پله‌ای نیست)
        overlap = len(qd & cd) / max(len(qd), 1)
        base = DIM_FLOOR + (DIM_MAX - DIM_FLOOR) * min(
            overlap / DIM_AGREE_SATURATION, 1.0)

    # ابعاد ناهم‌جنس: هر دو فیلد ساختاریافته دارند ولی هیچ فیلد مشترکی ندارند
    # (مثلاً کوئری «فشار 10 بار» در برابر کاندید «طول 10 متر» — عدد یکی است!)
    if m + x == 0 and qd and cd:
        qf = {f for f in _STRUCT_FIELDS if getattr(query_dims, f, None) is not None}
        cf = {f for f in _STRUCT_FIELDS if getattr(choice_dims, f, None) is not None}
        if qf and cf:
            base *= DIM_CROSS_MULT

    # ۳) مقایسه رزوه (M16، G1/2 ...) — دو رزوه متفاوت یعنی دو کالای متفاوت
    qt, ct = query_dims.thread, choice_dims.thread
    if qt and ct:
        base *= 1.1 if qt == ct else 0.5
    return base


# ── ثابت‌های بونوس/جریمه نوع قطعه (مورد ۷ ROADMAP) ──
TYPE_MATCH_MULT = 1.1     # نوع یکسان → تقویت ملایم
TYPE_MISMATCH_MULT = 0.8  # نوع متفاوت → جریمه ملایم (کاهش مثبت کاذب)


def part_type_bonus(query_type: Optional[str], choice_type: Optional[str]) -> float:
    """ضریب تقویت/جریمه بر اساس تطبیق نوع قطعه (مورد ۷ ROADMAP).

    فقط «تطبیق نوع» ۱.۱ می‌گرفت و عدم تطبیق بی‌جریمه بود — کوئری «اورینگ» که
    بهترین تطبیق متنی‌اش «گسکت» می‌شد هیچ هزینه‌ای نمی‌پرداخت.
    حالا: نوع یکسان ← ۱.۱، هر دو نوع شناسایی‌شده ولی متفاوت ← ۰.۸،
    اگر یکی از طرفین نوع نداشت ← خنثی ۱.۰ (جریمه فقط با شواهد است، نه با نبود شواهد).
    """
    if query_type and choice_type:
        return TYPE_MATCH_MULT if query_type == choice_type else TYPE_MISMATCH_MULT
    return 1.0


# ── ثابتهای بونوس/جریمه جنس/متریال (مورد ۱۳ ROADMAP) ──
MAT_MATCH_MULT = 1.1        # جنس یکسان → تقویت ملایم
MAT_MISMATCH_MULT = 0.75    # دو جنس خاص متفاوت → جریمه (کاهش مثبت کاذب)


def material_bonus(query_material: Optional[tuple], choice_material: Optional[tuple]) -> float:
    """ضریب تقویت/جریمه بر اساس تطبیق جنس/متریال (مورد ۱۳ ROADMAP).

    هر ورودی (canonical, family, is_generic) است (خروجی detect_material).
    قواعد (هم‌فلسفه part_type_bonus — جریمه فقط با شواهد):
      - هر دو None یا یکی None ← خنثی ۱.۰
      - جنس یکسان (canonical برابر) ← ۱.۱
      - یکی «عام» است و هم‌خانواده (لاستیک ↔ NBR) ← خنثی ۱.۰ (عام با خاصِ
        خانواده‌اش در تضاد نیست؛ رگرسیون G13: کوئری «لاستیک» و جواب «NBR»)
      - دو جنس خاص متفاوت ← ۰.۷۵ (وایتون ↔ NBR یعنی دو کالای متفاوت)
    """
    if query_material is None or choice_material is None:
        return 1.0
    q_canon, q_family, q_generic = query_material
    c_canon, c_family, c_generic = choice_material
    if q_canon == c_canon:
        return MAT_MATCH_MULT
    if q_generic or c_generic:
        # عام در برابر خاصِ هم‌خانواده → سازگار؛ عام در برابر خانواده دیگر → خنثی
        return 1.0
    return MAT_MISMATCH_MULT


def length_balance_penalty(query: str, choice: str) -> float:
    """جریمه ملایم عدم تعادل طول کوئری و عنوان (مورد ۸ ROADMAP).

    token_set_ratio به کوئری کوتاهی که زیرمجموعه یک عنوان بلند است راحت ~۱۰۰
    می‌دهد («اورینگ» در برابر عنوان ۴۰ کاراکتری). این جریمه پیوسته، آن امتیاز
    را پایین می‌آورد تا بی‌دلیل از آستانه ۹۵ عبور نکند:
        نسبت طول ≥ ۰٫۵  → بدون جریمه (۱.۰)
        نسبت طول → ۰     → حداکثر جریمه (۰.۷)
    """
    lq, lc = len(query), len(choice)
    if not lq or not lc:
        return 1.0
    lr = min(lq, lc) / max(lq, lc)
    if lr >= 0.5:
        return 1.0
    return min(1.0, 0.7 + 0.6 * lr)


# ── سیگنال ابهام (مورد ۸ ROADMAP): فاصله رتبه ۱ و ۲ ──
AMBIGUITY_GAP = 2.0   # اگر امتیاز رتبه ۲ کمتر از این فاصله با رتبه ۱ باشد → مبهم


def is_ambiguous(scored: list[tuple[str, float]], gap: float = AMBIGUITY_GAP) -> bool:
    """True یعنی تطبیق رتبه ۱ «مبهم / نیاز به بررسی» است، نه «قطعی».

    معیار ارزان و مؤثر اعتمادسنجی: وقتی رتبه ۲ عملاً هم‌امتیاز رتبه ۱ است،
    انتخاب بین آن‌ها قابل اعتماد نیست و باید علامت بخورد.
    """
    if len(scored) < 2:
        return False
    return (scored[0][1] - scored[1][1]) < gap


def final_score(
    query: str,
    choice: str,
    base_score: Optional[float] = None,
    scorer: str = DEFAULT_SCORER,
    query_dims: Optional[Dimensions] = None,
    choice_dims: Optional[Dimensions] = None,
    query_type: Optional[str] = None,
    choice_type: Optional[str] = None,
    query_material: Optional[tuple] = None,
    choice_material: Optional[tuple] = None,
) -> float:
    """امتیاز نهایی ترکیبی برای رتبه‌بندی."""
    if not query:
        return 0.0

    if base_score is None:
        base_score = text_similarity(query, choice, scorer)

    # جریمه عدم تعادل طول (کوئری کوتاه زیرمجموعه عنوان بلند)
    bal_mult = length_balance_penalty(query, choice)

    # ضریب‌های ابعاد و نوع قطعه
    dim_mult = 1.0
    if query_dims is not None and choice_dims is not None:
        dim_mult = dimension_bonus(query_dims, choice_dims)

    type_mult = 1.0
    if query_type is not None and choice_type is not None:
        type_mult = part_type_bonus(query_type, choice_type)

    # ضریب جنس/متریال (مورد ۱۳ ROADMAP)
    mat_mult = material_bonus(query_material, choice_material)

    return round(min(100.0, base_score * bal_mult * dim_mult * type_mult * mat_mult), 2)


# ─────────────────────────── ایندکس جستجو ───────────────────────────

class SearchIndex:
    """ایندکس عنوان‌های فایل مرجع + جستجوی سریع."""

    def __init__(
        self,
        titles: list[str],
        code_map: dict[str, list[tuple[str, str]]],
        raw_map: dict[str, str],
        dims_map: dict[str, Dimensions],
        types_map: dict[str, str],
        materials_map: Optional[dict] = None,
    ):
        self.titles = titles
        self.code_map = code_map
        self.raw_map = raw_map
        self.dims_map = dims_map
        self.types_map = types_map
        self.materials_map = materials_map or {}
        self._inv = None  # ایندکس معکوس توکن‌ها

    def _build_inverted_index(self):
        """ایندکس معکوس توکن‌ها + وزن IDF نرم هر توکن."""
        inv = {}
        df = {}
        n_titles = max(len(self.titles), 1)
        for i, t in enumerate(self.titles):
            for tok in {tok for tok in t.split() if len(tok) >= 2}:
                inv.setdefault(tok, []).append(i)
                df[tok] = df.get(tok, 0) + 1
        self._inv = inv
        # IDF نرم: توکن خیلی رایج → وزن کوچک (نه صفر)، توکن کمیاب → وزن بزرگ
        self._idf = {tok: 1.0 / (1.0 + 9.0 * c / n_titles) for tok, c in df.items()}
        self._tri = None   # ایندکس trigram فقط در صورت نیاز ساخته می‌شود

    def _ensure_trigram_index(self):
        """ساخت تنبل ایندکس trigram (تحمل غلط املایی) — فقط بار اول."""
        if self._tri is not None:
            return
        tri = {}
        for i, t in enumerate(self.titles):
            for tok in {tok for tok in t.split() if len(tok) >= 2}:
                padded = f"$${tok}$"
                for j in range(len(padded) - 2):
                    tri.setdefault(padded[j:j + 3], []).append(i)
        self._tri = tri

    def _expand_synonyms(self, query: str) -> set[str]:
        """بسط توکن‌های کوئری با مترادف‌ها.

        اگر یک توکن/بی‌گرامِ کوئری متعلق به گروهی باشد، همه شکل‌های نوشتاری
        آن گروه به مجموعه توکن‌های جستجو اضافه می‌شود.
        («اورینگ» ← o-ring، orings، ...؛ «گسکت» ← واشر آب‌بند ...)
        """
        words = query.split()
        toks = set()
        # بی‌گرام‌ها اول (عبارت‌های دو کلمه‌ای مثل «کاسه نمد»)
        for i in range(len(words) - 1):
            bigram = words[i] + " " + words[i + 1]
            canon = SYNONYM_INDEX.get(bigram)
            if canon:
                toks.update(f for f in TYPE_FORMS[canon])
        # توکن‌های تکی
        for w in words:
            if len(w) < 2:
                continue
            canon = SYNONYM_INDEX.get(w)
            if canon:
                toks.update(f for f in TYPE_FORMS[canon])
            else:
                toks.add(w)
        return toks

    def _trigram_candidates(self, tok: str, limit_per_tok: int) -> list[int]:
        """عناوین دارای توکن‌های شبیه به `tok` از طریق اشتراک trigram (تحمل غلط املایی).

        خروجی: شناسه عناوین مرتب شده بر اساس نسبت اشتراک trigram (شبیه Jaccard تقریبی).
        """
        padded = f"$${tok}$"
        grams = {padded[j:j + 3] for j in range(len(padded) - 2)}
        hits: dict[int, int] = {}
        for g in grams:
            for i in self._tri.get(g, ()):
                hits[i] = hits.get(i, 0) + 1
        if not hits:
            return []
        need = max(len(grams) // 2, 1)   # حداقل نصف trigram ها مشترک
        scored = [(i, c / len(grams)) for i, c in hits.items() if c >= need]
        scored.sort(key=lambda x: -x[1])
        return [i for i, _ in scored[:limit_per_tok]]

    def _fallback_candidates(self, query: str, limit: int = CANDIDATE_LIMIT) -> list[str]:
        """نامزدها با سه سیگنال بازیابی: توکن دقیق (وزن IDF)، مترادف‌ها و trigram.

        - توکن دقیق هم‌مقدار: وزن = IDF توکن (توکن پرتکرار حذف نمی‌شود، کم‌وزن می‌شود)
        - توکن مترادف: وزن = ۰.۶ × IDF (کمی ضعیف‌تر از تطبیق دقیق)
        - تطبیق فازی trigram (غلط املایی): وزن = ۰.۴ × نسبت اشتراک × IDF
        """
        if getattr(self, "_inv", None) is None:
            self._build_inverted_index()
        n = max(len(self.titles), 1)

        expanded = self._expand_synonyms(query)
        exact_toks = {t for t in query.split() if len(t) >= 2}

        scores: dict[int, float] = {}

        def add(idx: int, w: float):
            scores[idx] = scores.get(idx, 0.0) + w

        # ۱) توکن‌های دقیق — وزن IDF (به‌جای حذف کامل پرتکرارها)
        for tok in exact_toks:
            idf = self._idf.get(tok, 1.0)
            posting = self._inv.get(tok, ())
            for i in posting:
                add(i, idf)

        # ۲) توکن‌های مترادف — وزن کمتر از دقیق
        syn_toks = expanded - exact_toks
        for tok in syn_toks:
            if " " in tok or len(tok) < 2:
                continue
            idf = self._idf.get(tok, 1.0)
            posting = self._inv.get(tok, ())
            for i in posting:
                add(i, 0.6 * idf)

        # ۳) تحمل غلط املایی — trigram فقط وقتی هیچ توکنی مستقیماً یافت نشد
        if not scores:
            self._ensure_trigram_index()
            for tok in sorted(expanded)[:8]:
                idf = self._idf.get(tok, 1.0)
                for i in self._trigram_candidates(tok, 200):
                    add(i, 0.4 * idf)

        if not scores:
            return []
        best = sorted(scores.items(), key=lambda kv: -kv[1])[:limit]
        return [self.titles[i] for i, _ in best]

    def search(
        self,
        query: str,
        query_dims: Optional[Dimensions] = None,
        query_type: Optional[str] = None,
        scorer: str = DEFAULT_SCORER,
        query_material: Optional[tuple] = None,
    ) -> list[tuple[str, float]]:
        """جستجو و امتیازدهی نهایی — خروجی مرتب نزولی (عنوان، امتیاز)."""
        if not query:
            return []

        candidates = self._fallback_candidates(query)
        if not candidates:
            return []

        # جنس کوئری یک بار تشخیص داده میشود (normalize توان‌تکرار دارد)
        if query_material is None:
            query_material = detect_material(query)

        if HAVE_RAPIDFUZZ:
            if scorer == "token_set":
                base_scores = rf_process.cdist([query], candidates,
                                                scorer=fuzz.token_set_ratio)[0]
            elif scorer == "wratio":
                base_scores = rf_process.cdist([query], candidates,
                                                scorer=fuzz.WRatio)[0]
            elif scorer == "token_sort":
                base_scores = rf_process.cdist([query], candidates,
                                                scorer=fuzz.token_sort_ratio)[0]
            elif scorer == "ratio":
                base_scores = rf_process.cdist([query], candidates,
                                                scorer=fuzz.ratio)[0]
            else:  # blend
                ts = rf_process.cdist([query], candidates,
                                      scorer=fuzz.token_sort_ratio)[0]
                tset = rf_process.cdist([query], candidates,
                                        scorer=fuzz.token_set_ratio)[0]
                base_scores = 0.5 * ts + 0.5 * tset

            scored = []
            for cand, base in zip(candidates, base_scores):
                c_dims = self.dims_map.get(cand)
                c_type = self.types_map.get(cand)
                c_mat = self.materials_map.get(cand)
                score = final_score(
                    query, cand, float(base), scorer,
                    query_dims, c_dims, query_type, c_type,
                    query_material=query_material, choice_material=c_mat,
                )
                scored.append((cand, score))
        else:
            scored = []
            for cand in candidates:
                c_dims = self.dims_map.get(cand)
                c_type = self.types_map.get(cand)
                c_mat = self.materials_map.get(cand)
                score = final_score(
                    query, cand, None, scorer,
                    query_dims, c_dims, query_type, c_type,
                    query_material=query_material, choice_material=c_mat,
                )
                scored.append((cand, score))

        # شکست تساوی: در امتیاز برابر (مثلاً هر دو سقف ۱۰۰)، نامزدی که جنسش
        # با جنس کوئری موافق است مقدم است؛ بعد عنوان کوتاهتر.
        def _mat_rank(item):
            cand, score = item
            c_mat = self.materials_map.get(cand)
            bonus = material_bonus(query_material, c_mat)
            if bonus > 1.0:
                return 0   # تطبیق کامل جنس
            if bonus == 1.0 and query_material is not None and c_mat is not None:
                return 1   # سازگاری عام/خاص همخانواده
            return 2       # بدون توافق یا بدون اطلاعات جنس

        scored.sort(key=lambda x: (-x[1], _mat_rank(x), len(x[0])))
        return scored

    def codes_of(self, title_key: str) -> list[str]:
        out = []
        for code, tech in self.code_map.get(title_key, []):
            label = code or tech
            if label and label not in out:
                out.append(label)
        return out


# ─────────────────────────── ساخت ایندکس از فایل مرجع ───────────────────────────

def build_index(
    total_file: str = DEFAULT_TOTAL_FILE,
    total_sheet: str = DEFAULT_TOTAL_SHEET,
    only_items: bool = ONLY_ITEM_ROWS,
) -> SearchIndex:
    base_dir = Path(__file__).parent
    total_path = base_dir / total_file
    cache_path = base_dir / CACHE_FILE

    # امضای فایل برای اعتبارسنجی کش
    signature = None
    if total_path.exists():
        st = total_path.stat()
        signature = (st.st_size, int(st.st_mtime), only_items, CACHE_VERSION)

    # تلاش برای خواندن از کش
    if cache_path.exists():
        try:
            with open(cache_path, "rb") as fh:
                cached = pickle.load(fh)
            if cached.get("signature") == signature:
                print(f"  کش خوانده شد ({len(cached['titles']):,} عنوان یکتا)")
                return SearchIndex(
                    cached["titles"],
                    cached["code_map"],
                    cached["raw_map"],
                    cached["dims_map"],
                    cached["types_map"],
                    cached.get("materials_map", {}),
                )
        except Exception:
            pass

    if not total_path.exists():
        sys.exit(f"[خطا] فایل مرجع پیدا نشد: {total_path}")

    print(f"  در حال خواندن {total_file} ... (بار بعد از کش می‌خواند)")
    t0 = time.time()
    wb = openpyxl.load_workbook(total_path, read_only=True, data_only=True)
    ws = wb[total_sheet] if total_sheet in wb.sheetnames else wb.worksheets[0]

    code_map, raw_map = {}, {}
    dims_map, types_map = {}, {}
    materials_map = {}
    seen_pairs = set()
    scanned = kept = 0

    for row in ws.iter_rows(min_row=2, values_only=True):
        scanned += 1
        if scanned % 100000 == 0:
            print(f"    {scanned:,} ردیف ...")
        if only_items:
            structure = row[COL_STRUCTURE - 1]
            if structure is None or str(structure).strip() != "قلم":
                continue
        title = row[COL_TITLE - 1]
        if title is None or not str(title).strip():
            continue
        key = normalize(title)
        if not key:
            continue
        code = row[COL_ITEM_CODE - 1]
        code = "" if code is None else str(code).strip()
        tech = row[COL_TECH_CODE - 1]
        tech = "" if tech is None else str(tech).strip()

        pair = (key, code)
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)

        code_map.setdefault(key, []).append((code, tech))
        raw_map.setdefault(key, str(title).strip())
        dims_map[key] = extract_dimensions(key)
        types_map[key] = detect_part_type(key)
        mat = detect_material(key)
        if mat is not None:
            materials_map[key] = mat
        kept += 1

    wb.close()
    titles = list(code_map.keys())
    print(
        f"  {scanned:,} ردیف بررسی شد | {kept:,} قلم معتبر | "
        f"{len(titles):,} عنوان یکتا | {time.time() - t0:.0f} ثانیه"
    )

    # ذخیره کش
    try:
        with open(cache_path, "wb") as fh:
            pickle.dump(
                {
                    "signature": signature,
                    "titles": titles,
                    "code_map": code_map,
                    "raw_map": raw_map,
                    "dims_map": dims_map,
                    "types_map": types_map,
                    "materials_map": materials_map,
                },
                fh, protocol=pickle.HIGHEST_PROTOCOL,
            )
        print(f"  کش ذخیره شد: {CACHE_FILE}")
    except Exception as exc:
        print(f"  [هشدار] ذخیره کش انجام نشد: {exc}")

    return SearchIndex(titles, code_map, raw_map, dims_map, types_map, materials_map)


# ─────────────────────────── پردازش فرم ───────────────────────────

def auto_detect_form_structure(ws) -> tuple[int, int]:
    """تشخیص خودکار ردیف هدر و ستون شرح قلم."""
    for r in range(1, min(ws.max_row, 15) + 1):
        for c in range(1, min(ws.max_column, 40) + 1):
            val = ws.cell(row=r, column=c).value
            if val and "شرح" in normalize(str(val)):
                return r, c
    return DEFAULT_HEADER_ROW, DEFAULT_DESC_COL


def process_form(
    form_path: str,
    index: SearchIndex,
    threshold: float = DEFAULT_THRESHOLD,
    top_n: int = DEFAULT_TOP_N,
    scorer: str = DEFAULT_SCORER,
) -> list[list]:
    if not os.path.exists(form_path):
        print(f"[خطا] فایل فرم پیدا نشد: {form_path}")
        return []

    print(f"\n► فایل فرم: {os.path.basename(form_path)}")
    wb = openpyxl.load_workbook(form_path)
    ws = wb.worksheets[0]

    header_row, desc_col = auto_detect_form_structure(ws)
    print(f"  شیت: {ws.title} | ردیف هدر: {header_row} | ستون شرح: {desc_col}")

    # ستون‌های خروجی
    col_count = 15          # O
    col_best = 16           # P
    col_conf = 17           # Q — سیگنال ابهام (مورد ۸): قطعی / مبهم / —
    col_rank0 = 18          # R

    headers = {
        col_count: "تعداد مشابه بالای آستانه",
        col_best:  "بهترین تطبیق (کد + درصد)",
        col_conf:  "اعتماد",
        18: "رتبه 1",
        19: "رتبه 2",
        20: "رتبه 3",
        21: "رتبه 4",
        22: "رتبه 5",
    }
    for c, name in headers.items():
        hc = ws.cell(row=header_row, column=c, value=name)
        hc.font = hc.font.copy(bold=True)
        hc.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        hc.fill = FILL_HEAD
    for c, w in [(15, 16), (16, 42), (17, 10), (18, 24), (19, 24), (20, 24), (21, 24), (22, 24)]:
        ws.column_dimensions[get_column_letter(c)].width = w

    total = matched = 0
    t0 = time.time()
    report_rows = []

    for r in range(header_row + 1, ws.max_row + 1):
        desc = ws.cell(row=r, column=desc_col).value
        if desc is None or not str(desc).strip():
            continue
        total += 1
        query = normalize(desc)
        q_dims = extract_dimensions(query)
        q_type = detect_part_type(query)

        scored = index.search(query, q_dims, q_type, scorer)

        # سیگنال ابهام (مورد ۸): فاصله رتبه ۱ و ۲ کم → «مبهم»
        ambiguous = is_ambiguous(scored)

        # تعداد بالای آستانه در ستون O
        above = []
        for key, score in scored:
            if score < threshold:
                break
            for label in index.codes_of(key):
                if not any(l == label for l, _ in above):
                    above.append((label, score))
        ws.cell(row=r, column=col_count, value=len(above))
        ws.cell(row=r, column=col_count).alignment = Alignment(vertical="center")

        # رتبه‌ها در R..V و بهترین در P
        best_cell = None
        for i in range(top_n):
            col = col_rank0 + i
            if i < len(scored):
                key, score = scored[i]
                codes = index.codes_of(key)
                label = codes[0] if codes else "(بدون کد)"
                if len(codes) > 1:
                    label += f" (+{len(codes) - 1})"
                title = index.raw_map.get(key, "")
                text = f"{label} ({score:g}٪)\n{title}" if title else f"{label} ({score:g}٪)"
                cell = ws.cell(row=r, column=col)
                cell.value = text
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                if i == 0:
                    best_cell = cell
                if HIGHLIGHT and score >= threshold:
                    cell.fill = FILL_GOOD
            else:
                ws.cell(row=r, column=col, value=None)

        # جزئیات محصولات مشابه (کد + شرح + درصد) برای گزارش اکسل/CSV
        similar_codes_lines = []
        similar_titles_lines = []
        similar_details = []
        for key, score in scored[:top_n]:
            codes = index.codes_of(key)
            label = codes[0] if codes else "(بدون کد)"
            if len(codes) > 1:
                label += f" (+{len(codes) - 1})"
            title = index.raw_map.get(key, "")
            similar_codes_lines.append(f"{label} ({score:g}٪)")
            similar_titles_lines.append(title)
            similar_details.append(
                f"{label} | {title} ({score:g}٪)" if title else f"{label} ({score:g}٪)"
            )
        similar_codes_text = "\n".join(similar_codes_lines)
        similar_titles_text = "\n".join(similar_titles_lines)
        similar_text = "\n".join(similar_details)

        # بهترین در P
        if best_cell is not None and scored:
            key, score = scored[0]
            codes = index.codes_of(key)
            label = codes[0] if codes else "(بدون کد)"
            if len(codes) > 1:
                label += f" (+{len(codes) - 1})"
            raw_title = index.raw_map.get(key, "")
            cell = ws.cell(row=r, column=col_best,
                           value=f"{label} ({score:g}٪)\n{raw_title}"
                                 if raw_title else f"{label} ({score:g}٪)")
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if HIGHLIGHT and score >= threshold:
                cell.fill = FILL_GOOD
            hit = score >= threshold

            # ستون اعتماد (Q): بالای آستانه و غیرمبهم → قطعی؛
            # بالای آستانه ولی مبهم → نیاز به بررسی؛ پایین آستانه → —
            if hit and not ambiguous:
                conf_text = "قطعی"
            elif hit and ambiguous:
                conf_text = "مبهم — نیاز به بررسی"
            else:
                conf_text = "—"
            conf_cell = ws.cell(row=r, column=col_conf, value=conf_text)
            conf_cell.alignment = Alignment(horizontal="center", vertical="center")
            if hit and ambiguous:
                conf_cell.fill = FILL_WARN

            if hit:
                matched += 1
            report_rows.append(
                [r, str(desc).strip(), score,
                 "بله" if hit else "خیر",
                 index.raw_map.get(key, ""), " | ".join(codes), conf_text,
                 similar_codes_text, similar_titles_text, similar_text]
            )
        else:
            ws.cell(row=r, column=col_best, value="یافت نشد")
            ws.cell(row=r, column=col_best).alignment = Alignment(vertical="center")
            ws.cell(row=r, column=col_conf, value="—")
            report_rows.append([r, str(desc).strip(), 0.0, "خیر", "", "", "—",
                                "", "", ""])

        if total % 10 == 0:
            print(f"    {total} محصول پردازش شد ...", flush=True)

    # ذخیره خروجی
    root, ext = os.path.splitext(os.path.basename(form_path))
    out_path = os.path.join(Path(__file__).parent, f"{root}{OUT_SUFFIX}{ext}")
    try:
        wb.save(out_path)
    except PermissionError:
        sys.exit(f"[خطا] نمی‌توان {out_path} را ذخیره کرد (فایل باز است؟).")

    print(
        f"  {total} محصول | {matched} مورد تطبیق بالای {threshold:g}٪ "
        f"| {time.time() - t0:.0f} ثانیه"
    )
    print(f"  ذخیره شد: {out_path}")

    # Save separate similar-products report
    write_similar_products_report(form_path, report_rows, threshold)

    return report_rows


def write_csv(report_rows: list[list], threshold: float):
    if not report_rows:
        return
    path = os.path.join(Path(__file__).parent, CSV_REPORT)
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(
                ["ردیف فرم", "شرح قلم", "درصد تشابه",
                 f"بالای {threshold:g}٪", "عنوان کالای مشابه", "کد(های) شناسایی",
                 "اعتماد", "کد محصولات مشابه", "شرح محصولات مشابه",
                 "جزئیات محصولات مشابه"]
            )
            writer.writerows(report_rows)
        print(f"گزارش کامل ({len(report_rows)} ردیف): {CSV_REPORT}")
    except PermissionError:
        print(f"[هشدار] {CSV_REPORT} باز است؛ گزارش ذخیره نشد.")


def write_similar_products_report(form_path: str, report_rows: list[list], threshold: float):
    """Create a separate Excel report file with similar products.

    File name: "<FORM FILE name> report.xlsx"
    Columns: Our Product Name | Our Description | Similar Product Codes
             | Similar Product Descriptions | Confidence
    """
    if not report_rows:
        return

    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill

    root, ext = os.path.splitext(os.path.basename(form_path))
    out_path = os.path.join(Path(__file__).parent, f"{root} report{ext}")

    wb = Workbook()
    ws = wb.active
    ws.title = "Similar Products Report"

    # Headers
    headers = ["Our Product Name", "Our Description", "Similar Product Codes",
               "Similar Product Descriptions", "Confidence"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.font = Font(bold=True, color="FFFFFF")

    # Column widths
    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 60
    ws.column_dimensions["C"].width = 30
    ws.column_dimensions["D"].width = 80
    ws.column_dimensions["E"].width = 20

    # Data rows
    for i, row in enumerate(report_rows, 2):
        # row = [r, desc, score, hit, raw_title, codes, confidence,
        #        similar_codes, similar_titles, similar_details]
        form_row = row[0]
        our_desc = row[1]
        our_name = row[4] if row[4] else f"Row {form_row}"
        similar_codes = row[7] if len(row) > 7 else row[5]
        similar_titles = row[8] if len(row) > 8 else ""
        confidence = row[6] if len(row) > 6 else ""

        ws.cell(row=i, column=1, value=our_name).alignment = Alignment(vertical="center", wrap_text=True)
        ws.cell(row=i, column=2, value=our_desc).alignment = Alignment(vertical="center", wrap_text=True)
        ws.cell(row=i, column=3, value=similar_codes).alignment = Alignment(vertical="center", wrap_text=True)
        ws.cell(row=i, column=4, value=similar_titles).alignment = Alignment(vertical="center", wrap_text=True)
        ws.cell(row=i, column=5, value=confidence).alignment = Alignment(vertical="center", wrap_text=True)

    try:
        wb.save(out_path)
        print(f"گزارش محصولات مشابه ذخیره شد: {out_path}")
    except PermissionError:
        print(f"[هشدار] نمی‌توان گزارش را ذخیره کرد (فایل باز است؟): {out_path}")


# ────────────────────────────────── main ──────────────────────────────────

def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if sys.stdout.encoding and sys.stdout.encoding.lower() == "cp1252":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="موتور جستجوی محصولات مکانیکی — تطبیق فرم با فایل مرجع"
    )
    parser.add_argument("forms", nargs="+", help="فایل(های) فرم Excel")
    parser.add_argument("--ref", default=DEFAULT_TOTAL_FILE, help="فایل مرجع (پیش‌فرض: tempTotalItem.xlsx)")
    parser.add_argument("--sheet", default=DEFAULT_TOTAL_SHEET, help="شیت فایل مرجع")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD, help="آستانه تشابه (پیش‌فرض: 95)")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP_N, help="تعداد نتایج برتر (پیش‌فرض: 5)")
    parser.add_argument("--scorer", default=DEFAULT_SCORER,
                        choices=["blend", "token_set", "token_sort", "wratio", "ratio"],
                        help="روش امتیازدهی متنی")
    parser.add_argument("--all-rows", action="store_true", help="همه ردیف‌های مرجع (نه فقط قلم)")
    args = parser.parse_args()

    print("=" * 68)
    print("موتور جستجوی محصولات مکانیکی")
    print("=" * 68)
    if not HAVE_RAPIDFUZZ:
        print("[هشدار] rapidfuzz نصب نیست → حالت کند (difflib).")
        print("        نصب:  pip install rapidfuzz")
    print(f"فایل مرجع: {args.ref} (شیت: {args.sheet})")
    print(f"آستانه: {args.threshold:g}٪ | روش: {args.scorer} | TOP-N: {args.top}\n")

    index = build_index(args.ref, args.sheet, only_items=not args.all_rows)

    for form_path in args.forms:
        report = process_form(form_path, index, args.threshold, args.top, args.scorer)
        write_csv(report, args.threshold)

    print("\nپایان.")


if __name__ == "__main__":
    main()