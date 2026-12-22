import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
import openpyxl
from openpyxl.styles import Font, PatternFill

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPORTS_DIR = os.path.join(BASE_DIR, "static", "reports")
PAYSLIPS_DIR = os.path.join(BASE_DIR, "static", "payslips")
os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(PAYSLIPS_DIR, exist_ok=True)


def generate_payslip_pdf(user, staff, salary) -> str:
    filename = f"payslip_{user.username}_{salary.month.strftime('%Y%m')}.pdf"
    filepath = os.path.join(PAYSLIPS_DIR, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], alignment=1, fontSize=16)
    section_style = ParagraphStyle("SectionStyle", parent=styles["Heading3"], fontSize=12, spaceBefore=14, spaceAfter=6)

    elements = [
        Paragraph(f"MONTHLY PAYSLIP - {salary.month.strftime('%B %Y').upper()}", title_style),
        Spacer(1, 12),
        Paragraph("EMPLOYEE INFORMATION", section_style),
        Paragraph(f"Name: {user.username} &nbsp;&nbsp; Employee ID: STAFF-{str(staff.staff_id)[:8].upper()} &nbsp;&nbsp; Department: {staff.department.value}", styles["Normal"]),
        Paragraph(f"Designation: {staff.designation.value} &nbsp;&nbsp; Email: {user.email}", styles["Normal"]),
        Spacer(1, 10),
        Paragraph("SALARY CALCULATION", section_style),
    ]

    table_data = [
        ["Base Salary", f"Rs. {salary.base_salary}"],
        ["Working Days", str(salary.working_days)],
        ["Days Present", str(salary.days_present)],
        ["Days Absent", str(salary.days_absent)],
        ["Attendance Ratio", f"{salary.attendance_percentage}%"],
        ["Calculated Salary", f"Rs. {salary.calculated_salary}"],
        ["NET SALARY", f"Rs. {salary.total_salary}"],
    ]
    table = Table(table_data, colWidths=[200, 200])
    table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#FFB100")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))
    elements.append(Paragraph(f"Status: {'Finalized' if salary.is_finalized else 'Provisional'}", styles["Normal"]))
    elements.append(Paragraph("This payslip is auto-generated based on face recognition attendance system.", styles["Normal"]))

    doc.build(elements)
    return filepath


def generate_attendance_excel(username: str, records: list) -> str:
    filename = f"attendance_{username}_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    filepath = os.path.join(REPORTS_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance"
    headers = ["Date", "Check-in Time", "Status"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    for r in records:
        ws.append([r["attendance_date"], r["check_in_time"] or "-", r["status"]])

    wb.save(filepath)
    return filepath


def generate_salary_excel(username: str, records: list) -> str:
    filename = f"salary_{username}_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    filepath = os.path.join(REPORTS_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Salary"
    headers = ["Month", "Base Salary", "Days Present", "Attendance %", "Calculated Salary"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    for r in records:
        ws.append([r["month"], float(r["base_salary"]), r["days_present"], float(r["attendance_percentage"]), float(r["calculated_salary"])])

    wb.save(filepath)
    return filepath


def generate_department_salary_excel(department: str, staff_data: list) -> str:
    filename = f"department_salary_{department}_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    filepath = os.path.join(REPORTS_DIR, filename)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Department Salary"
    headers = ["Username", "Base Salary", "Days Present", "Attendance %", "Calculated Salary"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    for s in staff_data:
        ws.append([s["username"], float(s["base_salary"]), s["days_present"], float(s["attendance_percentage"]), float(s["calculated_salary"])])

    wb.save(filepath)
    return filepath


def generate_student_attendance_pdf(student_info: dict, records: list) -> str:
    filename = f"attendance_{student_info['username']}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], alignment=1, fontSize=16)
    subtitle_style = ParagraphStyle("SubtitleStyle", parent=styles["Normal"], alignment=1, fontSize=10, textColor=colors.grey)
    section_style = ParagraphStyle("SectionStyle", parent=styles["Heading3"], fontSize=12, spaceBefore=14, spaceAfter=6)

    elements = [
        Paragraph("ATTENDANCE REPORT", title_style),
        Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}", subtitle_style),
        Spacer(1, 12),
        Paragraph(f"<b>Name:</b> {student_info['username']} &nbsp;&nbsp; <b>Email:</b> {student_info['email']} &nbsp;&nbsp; <b>Department:</b> {student_info['department']}", styles["Normal"]),
        Spacer(1, 10),
    ]

    present_count = sum(1 for r in records if r["status"] == "present")
    elements.append(Paragraph(f"<b>Total Records:</b> {len(records)} &nbsp;&nbsp; <b>Present:</b> {present_count}", styles["Normal"]))
    elements.append(Paragraph("Attendance History", section_style))

    if records:
        table_data = [["Date", "Check-in Time", "Status"]] + [[r["attendance_date"], r["check_in_time"] or "-", r["status"].capitalize()] for r in records]
        table = Table(table_data, colWidths=[150, 150, 150])
        table.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ]))
        elements.append(table)
    else:
        elements.append(Paragraph("No attendance records yet.", styles["Normal"]))

    doc.build(elements)
    return filepath


def generate_org_overview_pdf(staff_data: list, student_data: list, hod_data: list) -> str:
    filename = f"organization_overview_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Heading1"], alignment=1, fontSize=16)
    subtitle_style = ParagraphStyle("SubtitleStyle", parent=styles["Normal"], alignment=1, fontSize=10, textColor=colors.grey)
    section_style = ParagraphStyle("SectionStyle", parent=styles["Heading3"], fontSize=12, spaceBefore=14, spaceAfter=6)

    elements = [
        Paragraph("ORGANIZATION OVERVIEW REPORT", title_style),
        Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}", subtitle_style),
        Spacer(1, 10),
    ]

    def make_table(headers, rows, col_widths):
        table_data = [headers] + rows
        table = Table(table_data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ]))
        return table

    elements.append(Paragraph(f"HODs ({len(hod_data)})", section_style))
    if hod_data:
        rows = [[h["username"], h["department"], f"Rs. {h['base_salary']}", str(h["days_present"]), f"{h['attendance_percentage']}%", f"Rs. {h['calculated_salary']}"] for h in hod_data]
        elements.append(make_table(["Username", "Department", "Base Salary", "Days Present", "Attendance %", "Calculated Salary"], rows, [80, 70, 80, 70, 75, 90]))
    else:
        elements.append(Paragraph("No HODs found.", styles["Normal"]))

    elements.append(Paragraph(f"Staff ({len(staff_data)})", section_style))
    if staff_data:
        rows = [[s["username"], s["department"], f"Rs. {s['base_salary']}", str(s["days_present"]), f"{s['attendance_percentage']}%", f"Rs. {s['calculated_salary']}"] for s in staff_data]
        elements.append(make_table(["Username", "Department", "Base Salary", "Days Present", "Attendance %", "Calculated Salary"], rows, [80, 70, 80, 70, 75, 90]))
    else:
        elements.append(Paragraph("No staff found.", styles["Normal"]))

    elements.append(Paragraph(f"Students ({len(student_data)})", section_style))
    if student_data:
        rows = [[s["username"], s["department"], f"{s['attendance_percentage']}%"] for s in student_data]
        elements.append(make_table(["Username", "Department", "Attendance %"], rows, [180, 120, 165]))
    else:
        elements.append(Paragraph("No students found.", styles["Normal"]))

    doc.build(elements)
    return filepath