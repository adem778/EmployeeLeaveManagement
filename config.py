import os
import sys

# --- Function to get the correct path for bundled assets ---
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# --- ثابتات الواجهة الرسومية ---
UI_FONT_FAMILY = "Cairo"
BODY_FONT_FAMILY = "Tajawal"

# --- مسارات الملفات والإعدادات العامة ---
PATHS = {
    "style": resource_path("style.qss"),
    "fonts": {
        "Cairo-Regular": resource_path("assets/fonts/Cairo-Regular.ttf"),
        "Cairo-Bold": resource_path("assets/fonts/Cairo-Bold.ttf"),
        "Tajawal-Regular": resource_path("assets/fonts/Tajawal-Regular.ttf"),
        "Amiri-Regular": resource_path("assets/fonts/Amiri-Regular.ttf"),
    },
    "icons": {
        "app": resource_path("assets/Icons/app_icon.ico"),
        "login": resource_path("assets/Icons/login.ico"),
        "user_login": resource_path("assets/Icons/UserLogin.ico"),
        "add_employee": resource_path("assets/Icons/AddEmployee.ico"),
        "remove_employee": resource_path("assets/Icons/employeRemove.ico"),
        "search_employee": resource_path("assets/Icons/searchemployees.ico"),
        "print": resource_path("assets/Icons/Print.ico"),
        "statistics": resource_path("assets/Icons/statistics.ico"),
        "add_dept_pos": resource_path("assets/Icons/AddDepartmentPosition.ico"),
        "employee_list": resource_path("assets/Icons/employeelist.ico"),
        "support": resource_path("assets/Icons/support.ico"),
        "alarm": resource_path("assets/Icons/alarm.ico"),
        "about": resource_path("assets/Icons/about.ico"),
        "edit": resource_path("assets/Icons/Modification.ico"),
        "add_vacation": resource_path("assets/Icons/AddVacation.ico"),
        "settings": resource_path("assets/Icons/settings.ico"),
        "backup": resource_path("assets/Icons/backup.ico"),
        "reports": resource_path("assets/Icons/reports.ico"),
        "transfer_employee": resource_path("assets/Icons/Modification.ico"), # أيقونة جديدة لنقل الموظف (تستخدم أيقونة التعديل)
    },
    "images": {
        "logo": resource_path("assets/images/CMS.png"),
        "watermark": resource_path("assets/images/watermark.png"),
        "my_logo": resource_path("assets/images/Logo FM.png")
    }
}
