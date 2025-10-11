import os
from datetime import date
from weasyprint import HTML, CSS
from config import PATHS, UI_FONT_FAMILY, BODY_FONT_FAMILY

def create_employee_report_pdf(db_manager, reg_number, file_path):
    """
    Generates a PDF report for a single employee, including their full employment history.
    """
    # --- 1. Fetch Data ---
    employee_data_list = db_manager.get_all_employees(reg_number)
    if not employee_data_list:
        raise ValueError(f"No employee found with registration number: {reg_number}")
    employee_data = employee_data_list[0]

    leaves_data = db_manager.get_leaves_for_employee(reg_number)
    balance_data = db_manager.get_employee_leave_balance(reg_number)
    history_data = db_manager.get_employee_history(reg_number)

    def clean_text(text):
        if not text or str(text).strip() == "" or str(text) == "None":
            return ""
        return str(text).strip()

    # --- 2. Prepare Data ---
    employee_info = {
        "الاسم الكامل": clean_text(employee_data.get("full_name", "")),
        "الرقم الوظيفي": clean_text(employee_data.get("reg_number", "")),
        "القسم الحالي": clean_text(employee_data.get("department_name", "")),
        "المنصب الحالي": clean_text(employee_data.get("position_name", "")),
        "تاريخ التعيين": clean_text(employee_data.get("employment_date", "")),
        "تاريخ الميلاد": clean_text(employee_data.get("birth_date", "")),
    }

    balance_info = {
        "الرصيد الإجمالي المتبقي": f'{balance_data.get("total", 0)} يوم',
    }

    leaves_rows_html = ""
    if leaves_data:
        for leave in leaves_data:
            leaves_rows_html += f"""
                <tr>
                    <td>{clean_text(leave.get('leave_type', ''))}</td>
                    <td>{clean_text(leave.get('start_date', ''))}</td>
                    <td>{clean_text(leave.get('end_date', ''))}</td>
                    <td>{clean_text(str(leave.get('days_count', '')))}</td>
                </tr>"""
    else:
        leaves_rows_html = '<tr><td colspan="4">لا توجد سجلات عطل.</td></tr>'

    history_rows_html = ""
    if history_data:
        for entry in history_data:
            end_date = clean_text(entry.get('end_date')) if entry.get('end_date') else "حتى الآن"
            history_rows_html += f"""
                <tr>
                    <td>{clean_text(entry.get('department_name', ''))}</td>
                    <td>{clean_text(entry.get('position_name', ''))}</td>
                    <td>{clean_text(entry.get('start_date', ''))}</td>
                    <td>{end_date}</td>
                    <td>{clean_text(entry.get('notes', ''))}</td>
                </tr>"""
    else:
        history_rows_html = '<tr><td colspan="5">لا يوجد سجل وظيفي.</td></tr>'


    # --- 3. HTML Content ---
    logo_path = PATHS["images"]["logo"]
    logo_html = f'<img src="file:///{os.path.abspath(logo_path)}" alt="Logo" class="logo">' if os.path.exists(logo_path) else ''
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="ar">
    <head><meta charset="UTF-8"><title>تقرير الموظف</title></head>
    <body>
        <div class="page-wrapper">
            <header class="header">
                <div class="logo-container">{logo_html}</div>
                <div class="title-container">
                    <h1>تعاضدية العامة لأعوان الحماية المدنية</h1>
                    <h2>المركز الطبي الجهوي لولاية - غرداية -</h2>
                    <h3>تقرير فردي للموظف</h3>
                </div>
                <div class="logo-container">{logo_html}</div>
            </header>

            <main class="content">
                <section class="section">
                    <h4>معلومات الموظف</h4>
                    <table class="info-table">{''.join([f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in employee_info.items()])}</table>
                </section>

                <section class="section">
                    <section class="section">
                    <h4>رصيد العطل</h4>
                    <table class="info-table">{''.join([f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in balance_info.items()])}</table>
                </section>

                <section class="section">
                    <h4>السجل الوظيفي</h4>
                    <table class="data-table">
                        <thead><tr><th>القسم</th><th>المنصب</th><th>تاريخ البدء</th><th>تاريخ الانتهاء</th><th>ملاحظات</th></tr></thead>
                        <tbody>{history_rows_html}</tbody>
                    </table>
                </section>

                <section class="section">
                    <h4>سجل العطل</h4>
                    <table class="data-table">
                        <thead><tr><th>نوع العطلة</th><th>تاريخ البدء</th><th>تاريخ الانتهاء</th><th>عدد الأيام</th></tr></thead>
                        <tbody>{leaves_rows_html}</tbody>
                    </table>
                </section>
            </main>

            <footer class="footer">
                <div class="footer-item"><p>تاريخ التقرير: {date.today().isoformat()}</p></div>
                <div class="footer-item signature"><p>إمضاء المدير</p><div class="signature-line"></div></div>
            </footer>
        </div>
    </body>
    </html>
    """

    # --- 4. CSS Styling ---
    cairo_regular_path = os.path.abspath(PATHS["fonts"]["Cairo-Regular"]).replace(os.sep, '/')
    cairo_bold_path = os.path.abspath(PATHS["fonts"]["Cairo-Bold"]).replace(os.sep, '/')
    tajawal_regular_path = os.path.abspath(PATHS["fonts"]["Tajawal-Regular"]).replace(os.sep, '/')

    css_style = f"""
    @font-face {{ font-family: "Cairo"; src: url('file:///{cairo_regular_path}'); font-weight: normal; }}
    @font-face {{ font-family: "Cairo"; src: url('file:///{cairo_bold_path}'); font-weight: bold; }}
    @font-face {{ font-family: "Tajawal"; src: url('file:///{tajawal_regular_path}'); }}
    @page {{ size: A4; margin: 2cm; }}
    html {{ direction: rtl; text-align: right; }}
    body {{ font-family: "{BODY_FONT_FAMILY}", sans-serif; font-size: 12pt; color: #333; line-height: 1.6; }}
    .page-wrapper {{ display: flex; flex-direction: column; height: 100%; }}
    .header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #dc3545; padding-bottom: 20px; margin-bottom: 30px; }}
    .logo-container {{ flex: 0 0 120px; text-align: center; }}
    .logo {{ max-width: 100px; max-height: 100px; }}
    .title-container {{ text-align: center; color: #dc3545; }}
    h1, h2, h3, h4 {{ font-family: "{UI_FONT_FAMILY}", sans-serif; margin: 0; font-weight: bold; text-align: center; }}
    h1 {{ font-size: 18pt; margin-bottom: 5px; }}
    h2 {{ font-size: 16pt; color: #666; margin-bottom: 5px; }}
    h3 {{ font-size: 14pt; color: #333; }}
    h4 {{ text-align: right; font-size: 14pt; color: #dc3545; border-bottom: 2px solid #eee; padding-bottom: 8px; margin-bottom: 15px; }}
    .content {{ flex-grow: 1; }}
    .section {{ margin-bottom: 25px; }}
    table {{ width: 100%; border-collapse: collapse; }}
    .info-table th, .info-table td {{ border: 1px solid #ddd; padding: 10px; text-align: right; }}
    .info-table th {{ background-color: #f8f9fa; font-weight: bold; width: 30%; }}
    .data-table th, .data-table td {{ border: 1px solid #ddd; padding: 10px; text-align: center; }}
    .data-table thead th {{ background-color: #dc3545; color: white; font-weight: bold; }}
    .data-table tbody tr:nth-child(even) {{ background-color: #f9f9f9; }}
    .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #eee; display: flex; justify-content: space-between; align-items: flex-end; font-size: 11pt; color: #666; }}
    .signature {{ text-align: left; }}
    .signature-line {{ width: 150px; border-bottom: 1px solid #333; margin-top: 20px; }}
    """

    # --- 5. Generate PDF ---
    try:
        html = HTML(string=html_content)
        html.write_pdf(file_path, stylesheets=[CSS(string=css_style)])
        print(f"PDF report generated successfully at: {file_path}")
    except Exception as e:
        print(f"Error generating PDF: {e}")
        raise
