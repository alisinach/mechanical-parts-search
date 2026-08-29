# -*- coding: utf-8 -*-
"""بنچمارک مجموعه طلایی (مورد ۹ ROADMAP).

متریک‌ها (مطابق معیارهای موفقیت ROADMAP):
  - recall@1   : نامزد اول، یکی از کدهای صحیح باشد
  - recall@5   : یکی از ۵ نامزد اول، یکی از کدهای صحیح باشد
  - دقتِ بالای آستانه : از مواردی که رتبه‌۱ امتیاز ≥ آستانه گرفت (در گزارش «بالای ۹۵٪»
                 می‌رفت)، چند درصد واقعاً صحیح‌اند — مثبت کاذبِ بالای آستانه = کاهش هدف
  - پوشش ابهام : موارد صحیح در رتبه ۱ که سیگنال ابهام دارند (باید علامت بخورند)

موارد بدون expected_code (TODO) از متریک‌ها کنار گذاشته می‌شوند ولی چاپ می‌شوند.
خط پایه در _benchmark_baseline.json ذخیره می‌شود؛ اجرای بعدی با آن مقایسه می‌کند.
"""
import sys, io, json, argparse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import product_search_engine as E

BASELINE_PATH = "_benchmark_baseline.json"


def load_golden(path="golden_set.json"):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return [c for c in data["cases"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", default="golden_set.json")
    ap.add_argument("--threshold", type=float, default=E.DEFAULT_THRESHOLD)
    ap.add_argument("--save-baseline", action="store_true",
                    help="نتیجه به‌عنوان خط پایه ذخیره شود")
    args = ap.parse_args()

    cases = load_golden(args.golden)
    active = [c for c in cases if c.get("expected_code")]
    todo = [c for c in cases if not c.get("expected_code")]

    print(f"مجموعه طلایی: {len(cases)} مورد ({len(active)} فعال، {len(todo)} TODO)")
    index = E.build_index()
    print(f"اندیس: {len(index.titles):,} عنوان\n")

    n = len(active)
    hit1 = hit5 = 0
    above_thr = correct_above_thr = 0
    amb_flagged = amb_total = 0
    rows = []

    for c in active:
        q = E.normalize(c["desc"])
        scored = index.search(q, E.extract_dimensions(q), E.detect_part_type(q))
        top = scored[:5]

        def codes_of(k):
            return set(index.codes_of(k)) if k else set()

        exp = set(c["expected_code"])
        r1_hit = bool(top) and bool(codes_of(top[0][0]) & exp)
        r5_hit = any(codes_of(k) & exp for k, _ in top)

        s1 = top[0][1] if top else 0.0
        over = s1 >= args.threshold
        ambiguous = E.is_ambiguous(scored)

        hit1 += r1_hit
        hit5 += r5_hit
        if over:
            above_thr += 1
            correct_above_thr += r1_hit
        if r1_hit:
            amb_total += 1
            amb_flagged += ambiguous

        mark = "✔" if r1_hit else ("△" if r5_hit else "✘")
        flag = " [ابهام]" if ambiguous else ""
        thr = f" ≥{args.threshold:g}" if over else ""
        rows.append((c["id"], c["desc"], mark, s1, thr, flag,
                     top[0] if top else None))

    # ---------- گزارش تفصیلی ----------
    print("─" * 100)
    for cid, desc, mark, s1, thr, flag, top1 in rows:
        t1 = ""
        if top1:
            code = index.codes_of(top1[0])
            t1 = f"{code[0] if code else '؟'} | {index.raw_map.get(top1[0], '')[:60]}"
        print(f"{mark} {cid} [{s1:6.2f}{thr}]{flag} {desc}")
        print(f"      ↳ {t1}")

    # ---------- خلاصه ----------
    print("\n" + "═" * 60)
    prec_above = (correct_above_thr / above_thr * 100) if above_thr else float("nan")
    summary = {
        "n_active": n,
        "recall_at_1_pct": round(hit1 / n * 100, 1),
        "recall_at_5_pct": round(hit5 / n * 100, 1),
        "above_threshold_count": above_thr,
        "precision_above_threshold_pct": (round(prec_above, 1)
                                          if above_thr else None),
        "false_positives_above_threshold": above_thr - correct_above_thr,
        "correct_with_ambiguity_flag": f"{amb_flagged}/{amb_total}",
    }
    print(f"recall@1          : {hit1}/{n} = {summary['recall_at_1_pct']}%")
    print(f"recall@5          : {hit5}/{n} = {summary['recall_at_5_pct']}%")
    print(f"بالای آستانه      : {above_thr}/{n} مورد")
    print(f"دقتِ بالای آستانه : {correct_above_thr}/{above_thr}"
          f" = {summary['precision_above_threshold_pct']}%"
          f" (مثبت کاذب: {above_thr - correct_above_thr})")
    print(f"پوشش ابهام (رتبه۱ صحیح): {amb_flagged}/{amb_total}")

    if todo:
        print(f"\nTODO ({len(todo)} مورد، خارج از متریک): "
              + ", ".join(c["id"] for c in todo))

    # ---------- مقایسه با خط پایه ----------
    import os
    if os.path.exists(BASELINE_PATH) and not args.save_baseline:
        with open(BASELINE_PATH, encoding="utf-8") as fh:
            base = json.load(fh)["metrics"]
        print(f"\n─ مقایسه با خط پایه ({base.get('date', '?')}) ─")
        for key, label in [("recall_at_1_pct", "recall@1"),
                           ("recall_at_5_pct", "recall@5"),
                           ("false_positives_above_threshold", "مثبت کاذب ≥آستانه"),
                           ("precision_above_threshold_pct", "دقت ≥آستانه")]:
            b, v = base.get(key), summary.get(key)
            if b is None or v is None:
                continue
            d = round(v - b, 1)
            arrow = "▲" if d > 0 else ("▼" if d < 0 else "=")
            print(f"  {label:<22}: {b} → {v}  ({arrow} {d:+})")
    elif args.save_baseline:
        from datetime import date
        payload = {"metrics": {**summary, "date": str(date.today())},
                   "per_case": [{"id": cid, "r1_hit": m == "✔", "r5_hit": m != "✘",
                                 "score1": round(s, 2)}
                                for cid, _, m, s, _, _, _ in rows]}
        with open(BASELINE_PATH, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
        print(f"\n✅ خط پایه ذخیره شد ← {BASELINE_PATH}")


if __name__ == "__main__":
    main()
