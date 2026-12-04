from datetime import date, datetime
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from auth import require_login
from database.reports import get_violation_report

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
    dependencies=[Depends(require_login)],
)


@router.get("/violations.xlsx")
def export_violations(
    start_date: date | None = None,
    end_date: date | None = None,
    level: int | None = None,
    class_id: int | None = None,
    student_id: int | None = None,
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=400, detail="Start date must not be after end date")
    if level is not None and level not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail="Violation level must be between 1 and 4")
    if class_id is not None and class_id < 1:
        raise HTTPException(status_code=400, detail="Class ID must be positive")
    if student_id is not None and student_id < 1:
        raise HTTPException(status_code=400, detail="Student ID must be positive")

    records = get_violation_report(start_date, end_date, level, class_id, student_id)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "مخالفات الطالب" if student_id is not None else "سجل المخالفات"
    sheet.sheet_view.rightToLeft = True
    sheet.sheet_properties.tabColor = "AD1930"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.print_title_rows = "5:5"
    sheet.merge_cells("A1:J1")
    sheet["A1"] = (
        f"سجل مخالفات الطالب رقم {student_id}"
        if student_id is not None
        else "تقرير مخالفات الطلاب"
    )
    sheet["A1"].font = Font(name="Arial", size=18, bold=True, color="FFFFFF")
    sheet["A1"].fill = PatternFill("solid", fgColor="252432")
    sheet["A1"].alignment = Alignment(horizontal="right", vertical="center")
    sheet.row_dimensions[1].height = 36

    period = "كل الفترات"
    if start_date and end_date:
        period = f"من {start_date:%Y-%m-%d} إلى {end_date:%Y-%m-%d}"
    elif start_date:
        period = f"من {start_date:%Y-%m-%d}"
    elif end_date:
        period = f"حتى {end_date:%Y-%m-%d}"
    sheet.merge_cells("A2:J2")
    sheet["A2"] = f"الفترة: {period}  |  تاريخ التصدير: {datetime.now():%Y-%m-%d %H:%M}"
    sheet["A2"].font = Font(name="Arial", size=10, color="626978")
    sheet["A2"].alignment = Alignment(horizontal="right")

    metadata = [
        ("الفصل", class_id or "كل الفصول"),
        ("درجة المخالفة", level or "كل الدرجات"),
        ("رمز الطالب", student_id or "كل الطلاب"),
        ("عدد السجلات", len(records)),
    ]
    for index, (label, value) in enumerate(metadata):
        label_cell = sheet.cell(row=3, column=index * 2 + 1, value=label)
        value_cell = sheet.cell(row=3, column=index * 2 + 2, value=value)
        label_cell.font = Font(name="Arial", size=9, bold=True, color="626978")
        value_cell.font = Font(name="Arial", size=9, bold=True, color="252432")
        label_cell.alignment = Alignment(horizontal="right")
        value_cell.alignment = Alignment(horizontal="right")

    headers = [
        "رقم المخالفة",
        "رقم الطالب",
        "اسم الطالب",
        "الفصل",
        "الدرجة",
        "نوع المخالفة",
        "التفاصيل",
        "الإجراء",
        "المختص",
        "التاريخ",
    ]
    for column, header in enumerate(headers, start=1):
        cell = sheet.cell(row=5, column=column, value=header)
        cell.font = Font(name="Arial", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="AD1930")
        cell.alignment = Alignment(horizontal="right", vertical="center")
    sheet.row_dimensions[5].height = 26

    for row in records:
        violation_date = row["violation_date"]
        if isinstance(violation_date, datetime) and violation_date.tzinfo:
            violation_date = violation_date.replace(tzinfo=None)
        values = [
            row["violation_id"],
            str(row["student_id"]),
            row["student_name"],
            row["class_name"],
            row["violation_level"],
            row["violation_name"],
            row["violation_description"],
            row["penalty"],
            row["teacher_name"],
            violation_date,
        ]
        data_row = sheet.max_row + 1
        for column, value in enumerate(values, start=1):
            if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
                value = "'" + value
            cell = sheet.cell(row=data_row, column=column, value=value)
            cell.font = Font(name="Arial", size=10, color="252432")
            cell.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
            cell.border = Border(bottom=Side(style="hair", color="E6E8ED"))
            if data_row % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="F7F7F9")
        sheet.cell(row=data_row, column=2).number_format = "@"
        sheet.cell(row=data_row, column=10).number_format = "yyyy-mm-dd hh:mm"
        sheet.row_dimensions[data_row].height = 30

    sheet.freeze_panes = "C6"
    sheet.auto_filter.ref = f"A5:J{max(5, sheet.max_row)}"
    widths = (16, 16, 27, 16, 12, 45, 44, 28, 24, 21)
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.sheet_view.showGridLines = False

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    filename = (
        f"student-{student_id}-violations.xlsx"
        if student_id is not None
        else "violations-report.xlsx"
    )
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
