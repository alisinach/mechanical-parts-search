# -*- coding: utf-8 -*-
"""ساخت نمونه‌های اکسل قابل اجرا (sample_reference.xlsx + sample_form.xlsx).

دستور ساخت sample_data: شیت TotalItem با ستونهای ۸گانهٔ فایل مرجع واقعی
(ساختار/کد/کد فنی/عنوان/...)؛ ردیفهایی که ساختارشان «قلم» است ایندکس می‌شوند
و ردیفهای «طبقه/کلاس» نادیده گرفته می‌شوند. فرم هم با ستون «شرح» و «کد»
ساخته می‌شود تا auto_detect_form_structure آن را پیدا کند.
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

out = Path("sample_data")
out.mkdir(exist_ok=True)

# ── فایل مرجع ──────────────────────────────────────────────
ref_rows = [
    # (نوع, نوع, ساختار, کد, کد فنی, عنوان, عنوان لاتین, واحد)
    ("کالا", "IMS_COMMODITY", "طبقه", "000000", "", "کالاها", "Goods", "عدد"),
    ("کالا", "IMS_COMMODITY", "طبقه", "000001", "", "تجهیزات مکانیکی", "Mechanical Equipment", "عدد"),
    ("کالا", "IMS_COMMODITY", "طبقه", "000002", "", "اتصالات و مهره‌پیچ", "Fittings & Fasteners", "عدد"),
    ("کالا", "IMS_COMMODITY", "طبقه", "000003", "", "اورینگ و واشر", "O-rings & Gaskets", "عدد"),
    # ── قلم‌ها (ایندکس می‌شوند) ──
    ("قلم", "IMS_ITEM", "قلم", "372397", "", "اورینگ وایتون سایز 12*2*8", "O-ring Viton 12*2*8", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "184556", "", "O-RING 12*2", "O-RING 12*2", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "539173", "", "اورینگ NBR 70*56*7", "O-ring NBR 70*56*7", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "420506", "", "اورینگ لاستیکی قطر داخلی 141mm و ضخامت 4mm", "Rubber O-ring ID141 t4", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "511954", "", "اورینگ لاستیکی قطر داخلی 5 سانتیمتر ضخامت 3", "Rubber O-ring ID50 t3", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "510695", "", "اورینگ نیتریل قطر داخلی 30mm و ضخامت 2mm", "Nitrile O-ring ID30 t2", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "158140", "", "اورینگ 3.1*125", "O-ring 3.1*125", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "029840", "", "اورینگ 3/1*30", "O-ring 3.1*30", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "013013", "", "مهره فولادی سایز M16", "Steel Nut M16", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "250634", "", "پیچ سر شش گوش تمام رزوه M27*150, 8:8", "Hex bolt full thread M27x150", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "253916", "", "پیچ آلن 30*12 فولادی 8.8", "Allen bolt 30*12 steel 8.8", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "369169", "", "زانویی PVC سایز Dx25", "PVC elbow 25", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "070233", "", "زانوی برنجی 1/2 اینچ", "Brass elbow 1/2 inch", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "044120", "", "گسکت گرافیت سایز 50", "Graphite gasket 50", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "112492", "", "لاینر چدنی", "Cast iron liner", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "061102", "", "گسکت روغنی X0E94 سایز OD170 ID100", "Oil gasket X0E94 OD170 ID100", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "255351", "", "ASME بلوک تست (ضخامت 19 میلیمتر)", "ASME test block t19", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "517094", "", "تسمه SPC4500", "Belt SPC4500", "عدد"),
    ("قلم", "IMS_ITEM", "قلم", "016732", "", "کاسه نمد 7*42*30", "Oil seal 7*42*30", "عدد"),
]

wb = Workbook()
ws = wb.active
ws.title = "TotalItem"
header = ["نوع", "نوع", "ساختار", "کد شناسایی", "کد فنی", "عنوان", "عنوان لاتین", "واحد اصلی"]
head_fill = PatternFill("solid", fgColor="D9E1F2")
for c, h in enumerate(header, 1):
    cell = ws.cell(row=1, column=c, value=h)
    cell.font = Font(bold=True)
    cell.fill = head_fill
    cell.alignment = Alignment(horizontal="center")
for r, row in enumerate(ref_rows, 2):
    for c, val in enumerate(row, 1):
        ws.cell(row=r, column=c, value=val)
widths = [10, 18, 10, 14, 14, 46, 30, 12]
for c, w in enumerate(widths, 1):
    from openpyxl.utils import get_column_letter
    ws.column_dimensions[get_column_letter(c)].width = w
wb.save(out / "sample_reference.xlsx")
print("ساخت sample_reference.xlsx:", len(ref_rows), "ردیف")

# ── فایل فرم ──────────────────────────────────────────────
form_descs = [
    "گسکت روغنی X0E94؛ OD=170، ID=100",
    "اورینگ لاستیکی؛ OD=70، ضخامت 7",          # → 539173 (NBR 70*56*7)
    "o-ring وایتون سایز 12*2",                 # → 372397 (وایتون) نه 184556 — تست سیگنال جنس
    "مهره فولادی M16؛ طول 16.3",              # → 013013
    "پیچ آلیاژی سر شش گوش M27؛ تمام رزوه",   # → 250634
    "زانویی PVC سایز 25",                      # → 369169
    "گسکت گرافیت سایز 50",                     # → 044120
    "زانوی برنجی 1/2 اینچ",                     # → 070233
    "کاسه نمد سایز 30",                        # → 016732
    "بلبرینگ 6205",                            # (حاجت بدون تطبیق قوی — نمایش عدم‌اعتماد)
]

wbf = Workbook()
wsf = wbf.active
wsf.title = "فرم نمونه"
wsf.cell(row=1, column=1, value="فرم درخواست تعریف قلم جدید (نمونه)").font = Font(bold=True, size=13)
fheaders = ["ردیف", "کد***", "شرح قلم", "واحد اندازه گیری"]
for c, h in enumerate(fheaders, 1):
    cell = wsf.cell(row=3, column=c, value=h)
    cell.font = Font(bold=True)
    cell.fill = head_fill
    cell.alignment = Alignment(horizontal="center", wrap_text=True)
for i, d in enumerate(form_descs, 1):
    wsf.cell(row=3 + i, column=1, value=i)
    wsf.cell(row=3 + i, column=3, value=d)
    wsf.cell(row=3 + i, column=4, value="عدد")
for c, w in enumerate([8, 14, 52, 18], 1):
    from openpyxl.utils import get_column_letter
    wsf.column_dimensions[get_column_letter(c)].width = w
wbf.save(out / "sample_form.xlsx")
print("ساخت sample_form.xlsx:", len(form_descs), "ردیف")
