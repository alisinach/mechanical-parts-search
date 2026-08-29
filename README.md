# موتور جستجوی قطعات مکانیکی — Mechanical Parts Search Engine

موتور جستجویی برای یافتن قطعات مکانیکی **مشابه** در یک فایل مرجع بزرگ، بر اساس
شرح، ابعاد، نوع قطعه و جنس. ورودی یک فایل Excel است (ستون «شرح») و خروجی
گزارشی اکسل از ۵ محصول هم‌تاز هر شرح است — مرتب به‌همان ترتیب فایل ورودی.

An engine for finding the **closest mechanical parts** in a large reference
database from free-text descriptions. It matches on text similarity, extracted
dimensions, part type, and material, and reports the top-5 most-similar product
for every description row — in the same order as the input form.

- دو زبانه / Bilingual data: Persian + English descriptions and codes
- نرمالسازی کامل فارسی/عربی (حروف، ارقام، نیمفاصله، اعشار، کسر)
- Weighted ranking: text (rapidfuzz) × dimensions × part type × material
- Ambiguity signal so near-ties aren't silently auto-approved
- Golden-set benchmark for regression control

---

## Requirements

| Component   | Version | Notes |
| ----------- | ------- | ----- |
| Python      | 3.8+    | type hints, dataclasses |
| openpyxl    | ≥ 3.0   | Excel I/O (auto-installed if missing) |
| rapidfuzz   | ≥ 3.0   | fast fuzzy matching — **recommended**; the engine falls back to stdlib `difflib` (slower) if absent |

```bash
pip install -r requirements.txt
```

> The two Excel data files (your form + the reference index) are **not** part of
> the repo. Put them in the project directory before running.

---

## Quick start (Windows)

```bat
run_engine.bat
```

| Option | Action |
| ------ | ------ |
| ۱ | Match a form to the reference and write the matched Excel output |
| ۲ | Run a quick sample search in the console |
| ۳ | Launch the interactive CLI / console UI |

### CLI / console UI

```bash
python search_cli.py
```

Pick the form Excel, pick the reference Excel, start the search. The report is
saved as `<form name>+ report.xlsx`.

Direct mode (no UI):

```bash
python search_cli.py your_form.xlsx your_ref.xlsx --threshold 95 --top-n 5
```

### Command-line engine (batch, writes matched file + CSV)

```bash
python product_search_engine.py your_form.xlsx --ref tempTotalItem.xlsx --threshold 95 --top 5
```

See `python product_search_engine.py --help` for all flags
(`--sheet`, `--scorer`, `--all-rows`).

---

## Project layout

```
product_search_engine.py   # هسته: نرمالسازی، ابعاد، بازیابی، امتیازدهی، خروجی
synonyms.py                # فرهنگ مترادفها، کلید ابعاد، گروههای جنس/متریال
search_cli.py              # رابط کاربری کنسول + حالت CLI مستقیم
match_form_to_total.py     # پوستهٔ نازک روی موتور واحد (مصرف‌کنندهٔ قدیمی)
sample_search.py           # جستجوی نمونه سریع (گزینهٔ ۲ run_engine.bat)
benchmark.py               # بنچمارک روی مجموعهٔ طلایی + مقایسه با خط پایه
golden_set.json            # موارد تست با جواب درست (ground truth)
run_engine.bat             | لانسر ویندوزی
ROADMAP.md                 | نقشه راه بهبود (موارد اجراشده + پیشنهادی)
PLAN.md                    | طرح اولیهٔ ساخت
```

### Scoring pipeline

| Stage | What it does |
| ----- | ------------ |
| ۱. Normalize | Unify Persian/Arabic letters, digits, decimals, fractions, ZWNJ |
| ۲. Extract dimensions | OD, ID, thickness, length, thread (M/G/NPT), multi-part `190×150×25`, unit → mm |
| ۳. Part type | Classify via the synonym dictionary |
| ۴. Material | Detect material/family (rubber, NBR, viton, steel, …) |
| ۵. Retrieve | Inverted token index + synonym expansion + trigram fallback + soft IDF |
| ۶. Score | `text × balance × dimensions × part type × material`, capped at 100 |
| ۷. Output | Top-N per row (input order) → Excel report + CSV, ambiguity flag |

### Python API

```python
from product_search_engine import (
    build_index, normalize, extract_dimensions, detect_part_type,
)

index = build_index(total_file="tempTotalItem.xlsx")

query  = normalize("گسکت روغنی OD=170 ID=100")
q_dims = extract_dimensions(query)
q_type = detect_part_type(query)

results = index.search(query, q_dims, q_type, scorer="blend")
for title, score in results[:5]:
    print(f"{title}: {score:.1f}%")
```

---

## Tests & benchmark

Each improvement is covered by a regression suite; the whole engine is gated by
a golden-set benchmark.

```bash
# Regression suites (run all; each exits 0 on success)
python _test_roadmap_1_4.py
python _test_roadmap_5.py
python _test_roadmap_6.py
python _test_roadmap_7.py
python _test_roadmap_8.py
python _test_roadmap_10.py
python _test_roadmap_11.py
python _test_roadmap_13.py

# Benchmark vs the saved baseline
python benchmark.py
```

Current baseline (see `_benchmark_baseline.json`): recall@1 93.8%,
recall@5 100%, 100% precision above threshold, 0 false positives.

---

## Roadmap

See [ROADMAP.md](ROADMAP.md) for the full improvement backlog — what's done,
what's pending, and the success criteria.

---

## Notes

- Reference files can be large (tens of MB / hundreds of thousands of rows).
  The engine caches the built index in `_totalitem_cache.pkl` and rebuilds only
  when the reference file or the algorithm version changes.
- If `rapidfuzz` is missing the engine still works via `difflib`, just slower.
- Output report columns are: `Form Product Code | Product Label | Description |
  Top 1 … Top N`, where each Top column holds `code (score%)` + the reference
  title. Rows keep the **input form order**.
