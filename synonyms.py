# -*- coding: utf-8 -*-
"""
فرهنگ مترادف‌ها و دسته‌بندی قطعات مکانیکی
==========================================
این ماژول دو ساختار اصلی فراهم می‌کند:

1. SYNONYM_GROUPS : گروه‌های مترادف — هر گروه یک «مفهوم قطعه» است و همهٔ
   شکل‌های نوشتاری آن (فارسی، انگلیسی، مخفف) را در بر می‌گیرد. برای تشخیص
   «نوع قطعه» استفاده می‌شود.

2. DIMENSION_KEYS : کلیدواژه‌های ابعادی — نگاشت نام‌های فارسی/انگلیسی/مخففِ
   هر بُعد به یک کلید یکتا (od, id, thickness, length, ...). برای استخراج
   ساختاریافتهٔ ابعاد از متن استفاده می‌شود.

این فایل به‌صورت مستقل قابل گسترش است؛ کافی است گروه یا کلید جدید اضافه شود.
"""
from __future__ import annotations

# ─────────────────────────── گروه‌های مترادف قطعات ───────────────────────────
# هر گروه: (نام_کانonical, [شکل‌های نوشتاری])
# همهٔ شکل‌ها با حروف کوچک و بدون نشانه‌گذاری مقایسه می‌شود.

SYNONYM_GROUPS = [
    # ── آب‌بندی و اورینگ ──
    ("oring", [
        "اورینگ", "اورینگی", "o-ring", "oring", "o ring", "orings",
        "ORING", "O-Ring", "Oring",
    ]),
    ("gasket", [
        "گسکت", "گاسکت", "gasket", "واشر", "washer", "gaskets",
        "آب بند", "آببند", "آب‌بند", "گاکت", "gaket",
        "Spiral Wound Gasket", "SWG", "Composite Gasket",
    ]),
    ("seal", [
        "کاسه نمد", "کاسنمد", "کاسه‌نمد", "کاسهنمد", "oil seal", "seal", "مکانیکال سیل",
        "mechanical seal", "سیل", "آب بند مکانیکی", "نمد", "lip seal",
        "face seal", "hydraulic seal", "pneumatic seal",
    ]),
    ("packing", [
        "پکینگ", "packing", "پک", "گرافیت پکینگ", "پکینگ گرافیتی",
        "ramie packing", "asbestos packing", "graphite packing",
    ]),

    # ── اتصالات و پیچ و مهره ──
    ("bolt", [
        "پیچ", "bolt", "screw", "پیچ و مهره", "bolt and nut", "اسکرو",
        "پیچ سر شش گوش", "پیچ آلن", "پیچ قلابی", "پیچ چشمی", "پیچ تمام رزوه",
        "hex bolt", "carriage bolt", "eye bolt", "u-bolt", "shoulder bolt",
    ]),
    ("nut", [
        "مهره", "nut", "مهره شش گوش", "مهره آلن", "مهره قفلی", "hexagon nut",
        "wing nut", "lock nut", "cap nut", "toggle nut", "knob nut",
    ]),
    ("washer_flat", [
        "واشر تخت", "واشر", "flat washer", "washer", "رنج واشر",
        "flat washer SAE", "flat washer USS", "washers",
    ]),
    ("lock_washer", [
        "واشر فنری", "spring washer", "tooth washer", "helical washer",
        "split washer", "lock washer SAE", "internal tooth washer",
    ]),
    ("stud", [
        "stud", "stud bolt", "پیچ دو سر رزوه", "پیچ استادی", "گژن پین",
        "double-end stud", "screw stud", "welding stud",
    ]),
    ("anchor", [
        "انکر", "anchor", "رول پلاک", "بولت انکر", "anchor bolt",
        "expansion anchor", "screw anchor", "plastic anchor",
    ]),
    ("rivet", [
        "پرچ", "rivet", "میخ پرچ", "پرچی",
        "pop rivet", "solid rivet", "blind rivet",
    ]),

    # ── بلبرینگ و یاتاقان ──
    ("bearing", [
        "بلبرینگ", "bearing", "یاتاقان", "بیرینگ", "ball bearing",
        "roller bearing", "بلبرینگ شیار عمیق", "بلبرینگ مخروطی",
        "tapered roller bearing", "deep groove ball bearing",
        "angular contact bearing", "thrust bearing",
    ]),
    ("bushing", [
        "بوش", "bushing", "بوش گرافیتی", "بوش برنجی", "بوش فلزی",
        "bushing sleeve", "bearing bush", "bushing insert",
    ]),

    # ── تسمه و زنجیر ──
    ("belt", [
        "تسمه", "belt", "v-belt", "v belt", "تسمه پروانه", "تسمه تایم",
        "تسمه نقاله", "تسمه شیاری", "spc", "spa", "spb",
        "cog belt", "timing belt", "V-ribbed belt",
    ]),
    ("chain", [
        "زنجیر", "chain", "زنجیر صنعتی", "زنجیر تایم", "chain link",
        "roller chain", "bush chain", "leaf chain",
    ]),
    ("pulley", [
        "پولی", "pulley", "فلایویل", "چرخ تسمه", "پولی تسمه",
        "sheave", "grooved pulley", "flat pulley",
    ]),

    # ── لوله و اتصالات لوله ──
    ("pipe", [
        "لوله", "pipe", "tube", "لوله فولادی", "لوله استیل", "لوله pvc",
        "لوله upvc", "لوله polyethylene", "لوله abs",
        "steel pipe", "stainless pipe", "carbon pipe",
    ]),
    ("elbow", [
        "زانویی", "زانوی", "زانو", "elbow", "زانو 90", "زانو 45", "زانویی pvc",
        "zanvi", "zanvi pvc", " elbow 90°", "elbow 45°",
        "long radius elbow", "short radius elbow",
    ]),
    ("tee", [
        "سه راهی", "سه راه", "tee", "tee fitting", "سه راهی تبدیل",
        "equal tee", "reducing tee", "branch tee",
    ]),
    ("flange", [
        "فلنج", "flange", "فلنج دار", "فلنجی", "flanged",
        "weld neck flange", "slip on flange", "blind flange",
        "socket weld flange", "threaded flange",
    ]),
    ("coupling", [
        "کوپلینگ", "coupling", "کوپله", "اتصال کوپلینگ", "مفصل",
        "flexible coupling", "rigid coupling", "fluid coupling",
        "magnetic coupling", "gear coupling",
    ]),
    ("hose", [
        "شیلنگ", "hose", "شیلنگ هیدرولیک", "شیلنگ فشار قوی", "hose assembly",
        "hydraulic hose", "rubber hose", "reinforced hose",
        "braided hose", "spiral hose",
    ]),
    ("fitting", [
        "اتصال", "fitting", "اتصالات", "مغزی", "بوشن", "مغزی رزوه",
        "مغزی تبدیل", "reducing", "تبدیل", "connector", "coupling nut",
        "bulkhead fitting", "union",
    ]),
    ("valve", [
        "شیر", "valve", "شیر صنعتی", "شیر توپی", "شیر کشویی", "شیر پروانه ای",
        "ball valve", "gate valve", "check valve", "butterfly valve",
        "plug valve", "safety valve", "relief valve",
        "solenoid valve", "control valve", "pressure reducing valve",
    ]),

    # ── فنر و قلاب ──
    ("spring", [
        "فنر", "spring", "فنر مارپیچ", "فنر کششی", "فنر فشاری", "فنر پیچشی",
        "compression spring", "tension spring", "torsion spring",
        "leaf spring", "volute spring", "constant force spring",
    ]),
    ("hook", [
        "قلاب", "hook", "قلاب چدنی", "قلاب فولادی", "hook bolt", "پیچ قلاب",
        "S-hook", "J-hook", "open hook", "closed hook",
    ]),
    ("pin", [
        "پین", "pin", "locking pin", "پین قفلی", "خار", "خار شفت", "circlip",
        "snap ring", "esnap ring", "external circlip", "internal circlip",
        "cotter pin", "split pin", "linch pin",
    ]),

    # ── فیلتر ──
    ("filter", [
        "فیلتر", "filter", "فیلتر روغن", "فیلتر هوا", "فیلتر هیدرولیک",
        "فیلتر گازوئیل", "oil filter", "air filter", "element",
        "fuel filter", "hydraulic filter", "spin-on filter",
        "cartridge filter", "bag filter",
    ]),

    # ── بلوک و قطعات ساختاری ──
    ("block", [
        "بلوک", "block", "بلوک آلومینیومی", "بلوک فولادی", "بلوک چدنی",
    ]),
    ("plate", [
        "ورق", "plate", "ورق فولادی", "ورق استیل", "صفحه", "sheet",
        "ورق ضد سایش", "anti-seepage sheet", "steel plate",
        "aluminum plate", "stainless plate",
    ]),
    ("shaft", [
        "شفت", "shaft", "محور", "شفت انتقال", "shaft sleeve", "اسلیو",
        "journal shaft", "rotating shaft", "transmission shaft",
    ]),
    ("gear", [
        "چرخ دنده", "چرخدنده", "gear", "دنده", "چرخ دنده مارپیچ",
        "spur gear", "helical gear", "bevel gear", "worm gear",
        "worm wheel", "gear set", "gearbox",
    ]),

    # ── سنسور و ابزار دقیق ──
    ("sensor", [
        "سنسور", "sensor", "حسگر", "سنسور دما", "سنسور فشار", "pt100",
        "temperature sensor", "pressure sensor", "flow sensor",
        "proximity sensor", "limit switch", "encoder",
    ]),
    ("gauge", [
        "گیج", "gauge", "مانومتر", "گیج فشار", "گیج روغنی", "pressure gauge",
        "manometer", "vacuum gauge", "differential pressure gauge",
        "depth gauge", "level gauge",
    ]),

    # ── الک و سرند ──
    ("screen", [
        "الک", "سرند", "screen", "sieve", "توری", "توری سرند", "mesh",
        "wire mesh", "stainless mesh", "perforated sheet",
    ]),

    # ── لنت و ترمز ──
    ("brake", [
        "لنت", "brake", "لنت ترمز", "لنت سینی", "ترمز", "brake pad",
        "disc brake", "drum brake", "brake lining",
        "brake shoe", "master cylinder", "wheel cylinder",
    ]),

    # ── Lester و Rubber ──
    ("rubber", [
        "لاستیک", "rubber", "رابر", "لاستیک آب بندی", "رابط لاستیکی",
        "rubber sheet", "rubber seal", "gasket rubber",
        "NBR", "Nitrile", "EPDM", "Neoprene", "Viton",
        "silicone", "latex", "Buna-N", "Buna-S",
    ]),
]

# ─────────────────────────── کلیدواژه‌های ابعادی ───────────────────────────
# نگاشت هر شکل نوشتاری به کلید canonical. ترتیب مهم است: الگوهای بلندتر
# (مثل "قطر خارجی") باید پیش از کوتاه‌ترها ("قطر") بررسی شوند.

DIMENSION_KEYS = {
    # قطر خارجی
    "od": [
        "قطر خارجی", "قطر بیرونی", "قطر خارج", "od", "outer diameter",
        "outside diameter", "outer dia", "قطر خارجی",
    ],
    # قطر داخلی
    "id": [
        "قطر داخلی", "قطر درونی", "قطر داخل", "id", "inner diameter",
        "inside diameter", "inner dia", "di", "قطر داخلی",
    ],
    # ضخامت
    "thickness": [
        "ضخامت", "thickness", "t", "thk", "ضخیم", "گیج ضخامت",
    ],
    # طول
    "length": [
        "طول", "length", "l", "len", "طول کل", "طول آزاد",
    ],
    # عرض
    "width": [
        "عرض", "width", "w", "wid", "پهنا",
    ],
    # ارتفاع
    "height": [
        "ارتفاع", "height", "h", "ht", "قد",
    ],
    # قطر عمومی (وقتی od/id مشخص نیست)
    "diameter": [
        "قطر", "diameter", "dia", "d", "سایز", "size", "dn", "اندازه",
    ],
    # اندازه رزوه
    "thread": [
        "رزوه", "thread", "pitch", "گام رزوه", "m", "g", "npt", "bsp",
    ],
    # وزن / جرم
    "weight": [
        "وزن", "weight", "wt", "جرم", "mass", "wll", "ظرفیت",
    ],
    # فشار کاری
    "pressure": [
        "فشار", "pressure", "pn", "wp", "bar", "psi", "فشار کاری",
    ],
    # دما
    "temperature": [
        "دما", "temperature", "temp", "درجه", "c", "سانتیگراد",
    ],
}

# ─────────────────────────── واحدهای اندازه‌گیری ───────────────────────────
# برای نرمالização واحد ابعاد (اختیاری؛ فعلا فقط برای شناسایی)

# ─────────────────────────── گروههای جنس/متریال (مورد ۱۳ ROADMAP) ───────────────────────────
# هر ورودی: (نام_canonical, خانواده, آیا_عام_است, [شکلهای نوشتاری])
#
# «خانواده» مواد هم‌خانواده را گروه میکند تا «لاستیک» (عام) با «NBR» (خاصِ همان
# خانواده) سازگار باشد ولی «NBR» با «وایتون» (دو خاص متفاوت) ناسازگار.
# «عام» (is_generic) یعنی چتر خانواده (مثل rubber/لاستیک) نه یک ماده مشخص.
#
# نکته: این ساختار مستقل از SYNONYM_GROUPS است و به آن دست نمیزند تا تشخیص
# «نوع قطعه» (detect_part_type) هیچ تغییری نکند و رگرسیونی پیش نیاید.

MATERIAL_GROUPS = [
    # ── الاستومرها / لاستیک‌ها ──
    ("rubber", "elastomer", True, [
        "rubber", "لاستیک", "لاستیکی", "رابر", "کائوچو", "لاتکس", "latex",
    ]),
    ("nbr", "elastomer", False, [
        "nbr", "nitrile", "نیتریل", "نبری", "buna n",
    ]),
    ("viton", "elastomer", False, [
        "viton", "وایتون", "ویتون", "fpm", "fkm", "فلوروکربن",
    ]),
    ("epdm", "elastomer", False, [
        "epdm", "تری مونومر",
    ]),
    ("silicone", "elastomer", False, [
        "silicone", "سیلیکون", "سیلیکونی", "vmq",
    ]),
    ("neoprene", "elastomer", False, [
        "neoprene", "نئوپرن", "کلروپرن",
    ]),
    ("ptfe", "elastomer", False, [
        "ptfe", "تفلون", "teflon",
    ]),

    # ── فلزات ──
    ("steel", "metal", False, [
        "steel", "فولادی", "فولاد", "کربن استیل", "carbon steel",
    ]),
    ("stainless", "metal", False, [
        "stainless", "استیل", "استنلس", "استیل ضد زنگ", "inox", "304", "316",
    ]),
    ("iron", "metal", False, [
        "iron", "آهنی", "آهن", "چدنی", "چدن", "cast iron",
    ]),
    ("brass", "metal", False, [
        "brass", "برنجی", "برنج",
    ]),
    ("aluminum", "metal", False, [
        "aluminum", "aluminium", "آلومینیوم", "آلومینیومی",
    ]),
    ("copper", "metal", False, [
        "copper", "مسی", "مس", "برنزی", "برنز",
    ]),

    # ── پلاستیک / پلیمر ──
    ("pvc", "plastic", False, [
        "pvc", "upvc", "پی وی سی",
    ]),
    ("plastic", "plastic", True, [
        "plastic", "پلاستیک", "پلاستیکی", "پلی اتیلن", "polyethylene",
        "abs", "نایلون", "nylon",
    ]),

    # ── مواد آببندی ──
    ("graphite", "seal_mat", False, [
        "graphite", "گرافیت", "گرافیتی",
    ]),
    ("asbestos", "seal_mat", False, [
        "asbestos", "آزبست", "آزبستی", "آسبست",
    ]),
]


def build_material_index() -> dict:
    """نگاشت معکوس: هر شکل نوشتاری جنس → (canonical, family, is_generic).

    خروجی: {"وایتون": ("viton", "elastomer", False), "لاستیک": ("rubber", "elastomer", True), ...}
    """
    index = {}
    for canonical, family, is_generic, forms in MATERIAL_GROUPS:
        for form in forms:
            key = form.strip().lower()
            if key and key not in index:
                index[key] = (canonical, family, is_generic)
    return index

UNIT_KEYS = {
    "mm": ["میلیمتر", "میلی متر", "میلی‌متر", "mm", "میل", "میلیمتری"],
    "cm": ["سانتیمتر", "سانتی متر", "سانتی‌متر", "cm", "سانت"],
    "inch": ["اینچ", "inch", "in", "اینچی", "\""],
    "m": ["متر", "meter", "m"],
    "kg": ["کیلوگرم", "کیلو", "kg", "کیلوگرمی"],
    "bar": ["بار", "bar"],
}

# مورد ۱۰ ROADMAP — فاکتور تبدیل خانوادهٔ طول به واحد پایه (mm).
# kg/bar عمداً غایب‌اند: کمّیت متفاوت‌اند (وزن/فشار) و اینجا فقط طول نرمال می‌شود؛
# تبدیل بین کمّیت‌های ناهم‌جنس خطا تولید می‌کند نه تطبیق.
UNIT_TO_MM = {
    "mm": 1.0,
    "cm": 10.0,
    "inch": 25.4,
    "m": 1000.0,
}


def build_synonym_index() -> dict:
    """ساخت نگاشت معکوس: هر شکل نوشتاری → نام canonical گروه.

    خروجی: {"اورینگ": "oring", "o-ring": "oring", "گسکت": "gasket", ...}
    """
    index = {}
    for canonical, forms in SYNONYM_GROUPS:
        for form in forms:
            key = form.strip().lower()
            if key and key not in index:
                index[key] = canonical
    return index


def build_dimension_index() -> dict:
    """ساخت نگاشت معکوس: هر کلیدواژهٔ ابعادی → کلید canonical بُعد."""
    index = {}
    for canonical, forms in DIMENSION_KEYS.items():
        for form in forms:
            key = form.strip().lower()
            if key and key not in index:
                index[key] = canonical
    return index


def build_type_forms() -> dict:
    """نگاشت نام کانونی گروه → همه شکل‌های نوشتاری آن.

    خروجی: {"oring": ["اورینگ", "o-ring", ...], "gasket": [...], ...}
    برای بسط توکن‌های کوئری با مترادف‌ها در مرحله بازیابی استفاده می‌شود.
    """
    out = {}
    for canonical, forms in SYNONYM_GROUPS:
        cleaned = []
        seen = set()
        for f in forms:
            k = f.strip().lower()
            if k and k not in seen:
                seen.add(k)
                cleaned.append(k)
        out[canonical] = cleaned
    return out


# ایندکس‌های سراسری (یکبار ساخته می‌شوند)
SYNONYM_INDEX = build_synonym_index()
DIMENSION_INDEX = build_dimension_index()
TYPE_FORMS = build_type_forms()
MATERIAL_INDEX = build_material_index()
