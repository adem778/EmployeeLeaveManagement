import sys
import os
import pandas as pd
import ctypes
from database import DatabaseManager
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QLineEdit, QComboBox, QTableView,
    QAbstractItemView, QHeaderView, QMessageBox, QDialog, QFormLayout,
    QStackedWidget, QDialogButtonBox, QDateEdit, QGroupBox, QFileDialog, QSpinBox,
    QButtonGroup
)
from PyQt6.QtGui import QPixmap, QIcon, QFontDatabase, QFont, QPainter, QColor, QStandardItemModel, QStandardItem, QBrush
from PyQt6.QtCore import Qt, QSize, QDate, QTimer

# --- Import Project Files ---
from report_generator import create_employee_report_pdf
from dialogs import LoginWindow, AddLeaveDialog, AddEmployeeDialog, AdjustBalanceDialog, AboutDialog, ChangePasswordDialog
from widgets import (
    DashboardWidget, DeptPosManagementWidget, LeaveManagementWidget, 
    EmployeeManagementWidget, UserManagementWidget, BackupRestoreWidget, NotificationWidget
)
from leave_summary import LeaveSummaryWidget
from config import PATHS, UI_FONT_FAMILY, resource_path

class WatermarkedStackedWidget(QStackedWidget):
    """A QStackedWidget that displays a watermark image in the background."""
    def __init__(self, watermark_path, parent=None):
        super().__init__(parent)
        self.watermark = QPixmap(watermark_path)

    def paintEvent(self, event):
        """Overrides the paint event to draw the watermark."""
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setOpacity(0.1)
        scaled_watermark = self.watermark.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        x = (self.width() - scaled_watermark.width()) // 2
        y = (self.height() - scaled_watermark.height()) // 2
        painter.drawPixmap(x, y, scaled_watermark)
        painter.end()

def load_fonts():
    """Loads all fonts from the assets/fonts directory."""
    for font_name, font_file in PATHS["fonts"].items():
        if os.path.exists(font_file):
            QFontDatabase.addApplicationFont(font_file)

def load_stylesheet():
    """Loads the stylesheet from the style.qss file."""
    if os.path.exists(PATHS["style"]):
        with open(PATHS["style"], "r", encoding="utf-8") as f:
            return f.read()
    return ""

class MainWindow(QMainWindow):
    """The main window of the application."""
    def __init__(self, db_manager, user_role, username):
        super().__init__()
        self.db_manager = db_manager
        self.user_role = user_role
        self.username = username
        self.setWindowTitle("نظام إدارة العطل (M.G.A.P.)")
        
        # Set the application icon
        app_icon_path = PATHS["icons"]["app"]
        if os.path.exists(app_icon_path):
            self.setWindowIcon(QIcon(app_icon_path))
            
        self.setGeometry(100, 100, 1366, 768)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.init_ui()
        
        # Set up the notification timer
        self.notification_timer = QTimer(self)
        self.notification_timer.timeout.connect(self.check_leave_notifications)
        self.shown_notifications = set()
        self.last_check_date = QDate.currentDate()
        self.check_leave_notifications()
        self.notification_timer.start(1000 * 60 * 60) # Check every hour

    def check_leave_notifications(self):
        """Checks for employees whose leave is ending soon and displays a notification."""
        today = QDate.currentDate().toPyDate()
        
        # Get all employees whose leave ends within the next 3 days (inclusive of today)
        employees_nearing_end = self.db_manager.get_employees_nearing_leave_end(days=3)
        
        for emp in employees_nearing_end:
            # Check if we've already shown a notification for this person today
            if emp['full_name'] in self.shown_notifications:
                continue

            end_date = QDate.fromString(emp['end_date'], "yyyy-MM-dd").toPyDate()
            days_left = (end_date - today).days

            # We only want to show notifications for leaves ending in 0, 1, 2, or 3 days.
            if 0 <= days_left <= 3:
                if days_left == 0:
                    message = f"تنتهي عطلة الموظف \"{emp['full_name']}\" اليوم."
                elif days_left == 1:
                    message = f"تنتهي عطلة الموظف \"{emp['full_name']}\" غدًا."
                else:
                    message = f"تنتهي عطلة الموظف \"{emp['full_name']}\" بعد {days_left} أيام."
                
                title = "تذكير بانتهاء العطلة"
                icon_path = PATHS["icons"].get("alarm")
                notification = NotificationWidget(title, message, icon_path, self)
                notification.show_notification()
                
                # Add to the set so we don't notify again today
                self.shown_notifications.add(emp['full_name'])

        # Reset the 'shown' list if it's a new day
        if QDate.currentDate().day() != self.last_check_date.day():
            self.shown_notifications.clear()
            self.last_check_date = QDate.currentDate()

    def init_ui(self):
        """Initializes the main UI of the application."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        sidebar = self.create_sidebar()
        main_layout.addWidget(sidebar)
        
        content_area = self.create_content_area()
        main_layout.addWidget(content_area, stretch=1)

    def create_sidebar(self):
        """Creates the sidebar with navigation buttons."""
        sidebar_widget = QWidget()
        sidebar_widget.setObjectName("sidebar")
        sidebar_widget.setFixedWidth(250)
        sidebar_layout = QVBoxLayout(sidebar_widget)
        sidebar_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        sidebar_layout.setContentsMargins(10, 20, 10, 10)
        sidebar_layout.setSpacing(15)
        
        self.nav_button_group = QButtonGroup(self)
        self.nav_button_group.setExclusive(True)

        # Create navigation buttons
        btn_dashboard = self._create_nav_button("لوحة التحكم", PATHS["icons"]["statistics"], 0)
        btn_dept_pos = self._create_nav_button("إدارة الأقسام والمناصب", PATHS["icons"]["add_dept_pos"], 1)
        btn_employees = self._create_nav_button("إدارة الموظفين", PATHS["icons"]["employee_list"], 2)
        btn_leaves = self._create_nav_button("إدارة العطل", PATHS["icons"]["add_vacation"], 3)
        btn_leave_summary = self._create_nav_button("ملخص العطل", PATHS["icons"]["reports"], 4)
        
        sidebar_layout.addWidget(btn_dashboard)
        sidebar_layout.addWidget(btn_dept_pos)
        sidebar_layout.addWidget(btn_employees)
        sidebar_layout.addWidget(btn_leaves)
        sidebar_layout.addWidget(btn_leave_summary)

        # Add admin-specific buttons
        if self.user_role == 'admin':
            btn_user_management = self._create_nav_button("إدارة المستخدمين", PATHS["icons"]["user_login"], 5)
            sidebar_layout.addWidget(btn_user_management)
            
            btn_backup = self._create_nav_button("النسخ الاحتياطي", PATHS["icons"]["backup"], 6)
            sidebar_layout.addWidget(btn_backup)
        
        sidebar_layout.addStretch()
        
        # Add support and about buttons
        btn_support = QPushButton("الدعم الفني")
        btn_about = QPushButton("عن البرنامج")
        for btn, icon_path_key in [(btn_support, "support"), (btn_about, "about")]:
            icon_path = PATHS["icons"][icon_path_key]
            if os.path.exists(icon_path):
                btn.setIcon(QIcon(icon_path))
            btn.setIconSize(QSize(32, 32))
            btn.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            btn.setStyleSheet("text-align: left; padding-left: 15px;")
            btn.setMinimumHeight(50)
            sidebar_layout.addWidget(btn)
            
        btn_about.clicked.connect(self.show_about_dialog)
        btn_support.clicked.connect(self.show_support_dialog)
        
        btn_dashboard.setChecked(True)
        return sidebar_widget

    def _create_nav_button(self, text, icon_path, index):
        """Creates a navigation button with the given text, icon, and index."""
        button = QPushButton(text)
        if os.path.exists(icon_path):
            button.setIcon(QIcon(icon_path))
            button.setIconSize(QSize(32, 32))
        
        button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        button.setStyleSheet("text-align: left; padding-left: 15px;")
        
        button.setCheckable(True)
        button.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(index))
        self.nav_button_group.addButton(button, index)
        
        button.setMinimumHeight(50)
        return button

    def on_tab_changed(self, index):
        """Handles the tab changed event and refreshes the data in the current tab."""
        button = self.nav_button_group.button(index)
        if button:
            button.setChecked(True)
        
        # Refresh data on tab change
        self.refresh_all_data()


    def refresh_all_data(self):
        """Iterates through all widgets in the stack and calls their refresh methods."""
        for i in range(self.stacked_widget.count()):
            widget = self.stacked_widget.widget(i)
            if hasattr(widget, 'refresh_data'):
                widget.refresh_data()
            if hasattr(widget, 'refresh_dashboard'):
                widget.refresh_dashboard()

    def create_content_area(self):
        """Creates the content area with the header and stacked widget."""
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(70)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(15, 0, 15, 0)
        
        logo_path = PATHS["images"]["logo"]
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path).scaled(QSize(120, 50), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            left_logo = QLabel()
            left_logo.setPixmap(pixmap)
            right_logo = QLabel()
            right_logo.setPixmap(pixmap)
        else:
            left_logo = QLabel("CMS Logo")
            right_logo = QLabel("CMS Logo")
            
        title_label = QLabel("تعاضدية العامة لأعوان الحماية المدنية ")
        title_label.setFont(QFont(UI_FONT_FAMILY, 32, QFont.Weight.Bold))
        title_label.setStyleSheet("color: white; font-weight: bold;")

        subtitle_label = QLabel("المركز الطبي الجهوي لولاية - غرداية -")
        subtitle_label.setFont(QFont(UI_FONT_FAMILY, 28, QFont.Weight.Bold))
        subtitle_label.setStyleSheet("color: white;")

        title_layout = QVBoxLayout()
        title_layout.setSpacing(0)
        title_layout.addWidget(title_label, alignment=Qt.AlignmentFlag.AlignCenter)
        title_layout.addWidget(subtitle_label, alignment=Qt.AlignmentFlag.AlignCenter)

        header_layout.addWidget(left_logo)
        header_layout.addStretch()
        header_layout.addLayout(title_layout)
        header_layout.addStretch()
        header_layout.addWidget(right_logo)
        content_layout.addWidget(header)
        
        self.stacked_widget = WatermarkedStackedWidget(PATHS["images"]["watermark"])
        self.stacked_widget.setObjectName("content_stack")
        self.stacked_widget.currentChanged.connect(self.on_tab_changed)
        
        # Create and add pages
        dashboard_page = DashboardWidget(self.db_manager)
        dept_pos_page = DeptPosManagementWidget(self.db_manager)
        employee_page = EmployeeManagementWidget(self.db_manager, self.refresh_all_data)
        leave_page = LeaveManagementWidget(self.db_manager, self.user_role, self.refresh_all_data)
        leave_summary_page = LeaveSummaryWidget(self.db_manager)
        
        self.stacked_widget.addWidget(dashboard_page)
        self.stacked_widget.addWidget(dept_pos_page)
        self.stacked_widget.addWidget(employee_page)
        self.stacked_widget.addWidget(leave_page)
        self.stacked_widget.addWidget(leave_summary_page)

        # Add admin-specific pages
        if self.user_role == 'admin':
            user_management_page = UserManagementWidget(self.db_manager)
            self.stacked_widget.addWidget(user_management_page)
            
            backup_restore_page = BackupRestoreWidget(self.db_manager, self)
            self.stacked_widget.addWidget(backup_restore_page)
            
        content_layout.addWidget(self.stacked_widget)
        return content_widget

    def show_about_dialog(self):
        """Shows the about dialog."""
        dialog = AboutDialog(self)
        dialog.exec()

    def show_support_dialog(self): 
        """Shows the support dialog."""
        QMessageBox.information(self, "الدعم الفني", "للحصول على الدعم، يرجى التواصل عبر البريد الإلكتروني:\n\nfakloumohammed@gmail.com")

    def closeEvent(self, event):
        """Handles the close event of the application."""
        self.db_manager.close()
        event.accept()

def get_app_data_path():
    """Returns the appropriate path for application data based on the OS."""
    APP_NAME = "EmployeeLeaveManagement"
    if sys.platform == 'win32':
        # APPDATA is the correct variable for Roaming Application Data
        path = os.path.join(os.getenv('APPDATA'), APP_NAME)
    elif sys.platform == 'darwin': # macOS
        path = os.path.join(os.path.expanduser('~/Library/Application Support'), APP_NAME)
    else: # Linux and other Unix-like OS
        path = os.path.join(os.path.expanduser('~/.config'), APP_NAME)
    
    if not os.path.exists(path):
        os.makedirs(path)
        
    return os.path.join(path, "cms_database.db")


def main():
    """The main function of the application."""
    # --- Setup Logging ---
    log_path = os.path.join(os.getenv('APPDATA'), 'EmployeeLeaveManagement', 'app.log')
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    sys.stdout = open(log_path, 'w', encoding='utf-8')
    sys.stderr = open(log_path, 'w', encoding='utf-8')

    # --- Suppress GLib-GIO warnings ---
    if sys.platform == 'win32':
        # This is a more forceful method to redirect stderr to suppress warnings
        # from underlying libraries like GLib.
        stderr_fileno = sys.stderr.fileno()
        devnull_fileno = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull_fileno, stderr_fileno)
        os.close(devnull_fileno)

    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    # --- Set AppUserModelID for Windows Taskbar Icon ---
    if sys.platform == 'win32':
        myappid = 'mycompany.myproduct.subproduct.version' # Arbitrary string
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        
    # Check for required folders
    required_folders = [
        resource_path(os.path.join("assets", "icons")),
        resource_path(os.path.join("assets", "fonts")),
        resource_path(os.path.join("assets", "images"))
    ]
    missing_folders = [folder for folder in required_folders if not os.path.isdir(folder)]
    if missing_folders:
        # The user-facing error message should still show the relative path
        relative_missing = [os.path.relpath(f, resource_path(".")) for f in missing_folders]
        QMessageBox.critical(None, "خطأ في الملفات", f"المجلدات التالية مفقودة: {', '.join(relative_missing)}.\nيرجى التأكد من وجودها بجانب الملف التنفيذي.")
        return
        
    load_fonts()
    app.setStyleSheet(load_stylesheet())
    
    try:
        db_path = get_app_data_path()
        db_manager = DatabaseManager(db_path)
    except Exception as e:
        QMessageBox.critical(None, "خطأ في قاعدة البيانات", f"لا يمكن الاتصال بقاعدة البيانات: {e}")
        return

    new_password = db_manager.create_default_user()
    if new_password:
        QMessageBox.information(None, "كلمة مرور المسؤول الجديدة", f"كلمة مرور المسؤول الجديدة هي: {new_password}")
        
    
    
    login_dialog = LoginWindow(db_manager)
    if login_dialog.exec():
        user_role = login_dialog.user_role
        username = login_dialog.username
        password = login_dialog.password

        # Force admin to change default password
        if user_role == 'admin' and password == 'admin':
            change_password_dialog = ChangePasswordDialog()
            QMessageBox.information(None, "تغيير كلمة المرور", "يجب تغيير كلمة المرور الافتراضية للمسؤول.")
            if change_password_dialog.exec():
                new_password = change_password_dialog.get_passwords()
                if new_password:
                    db_manager.update_user_password(username, new_password)
                    QMessageBox.information(None, "نجاح", "تم تغيير كلمة المرور بنجاح.")
                else:
                    QMessageBox.warning(None, "خطأ", "كلمتا المرور غير متطابقتين. سيتم إغلاق البرنامج.")
                    db_manager.close()
                    return
            else: # User cancelled password change
                db_manager.close()
                return

        main_win = MainWindow(db_manager, user_role, username)
        main_win.show()
        sys.exit(app.exec())
    else:
        QMessageBox.information(None, "تسجيل الخروج", "تم تسجيل الخروج من البرنامج.")
        db_manager.close()
        sys.exit(0)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        QMessageBox.critical(None, "خطأ فادح", f"حدث خطأ غير متوقع: {e}")
        sys.exit(1)
