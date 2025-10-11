import os
import shutil
import pandas as pd
import sqlite3
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QFrame, QLineEdit, QComboBox, QTableView,
    QAbstractItemView, QHeaderView, QMessageBox, QFormLayout,
    QGroupBox, QFileDialog, QSpinBox, QDialog, QAbstractSpinBox
)
from PyQt6.QtGui import QPixmap, QIcon, QFont, QColor, QStandardItemModel, QStandardItem, QBrush
from PyQt6.QtCore import Qt, QSize, QDate, QPoint, QPropertyAnimation, QEasingCurve
from dialogs import AddLeaveDialog, AddEmployeeDialog, AdjustBalanceDialog, ChangePasswordDialog, ManageLeaveTypesDialog, TransferEmployeeDialog
import report_generator
import arabic_reshaper
from bidi.algorithm import get_display

# --- استيراد الإعدادات المركزية ---
from config import PATHS, UI_FONT_FAMILY

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class NotificationWidget(QWidget):
    def __init__(self, title, message, icon_path, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setup_ui(title, message, icon_path)
        self.animation = QPropertyAnimation(self, b"pos")

    def setup_ui(self, title, message, icon_path):
        self.main_frame = QFrame(self)
        self.main_frame.setObjectName("notificationFrame")
        layout = QHBoxLayout(self.main_frame)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(15)
        if os.path.exists(icon_path):
            icon_label = QLabel()
            icon_label.setPixmap(QPixmap(icon_path).scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            layout.addWidget(icon_label)
        text_layout = QVBoxLayout()
        title_label = QLabel(title)
        title_label.setObjectName("notificationTitle")
        message_label = QLabel(message)
        message_label.setObjectName("notificationMessage")
        message_label.setWordWrap(True)
        text_layout.addWidget(title_label)
        text_layout.addWidget(message_label)
        layout.addLayout(text_layout)
        close_button = QPushButton("×")
        close_button.setObjectName("notificationCloseButton")
        close_button.setFixedSize(24, 24)
        close_button.clicked.connect(self.close)
        layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignTop)
        self.setLayout(QVBoxLayout())
        self.layout().addWidget(self.main_frame)
        self.adjustSize()

    def show_notification(self):
        screen_geometry = self.screen().availableGeometry()
        start_pos = QPoint(screen_geometry.width(), screen_geometry.height() - self.height() - 20)
        end_pos = QPoint(screen_geometry.width() - self.width() - 20, screen_geometry.height() - self.height() - 20)
        self.move(start_pos)
        self.show()
        self.animation.setDuration(500)
        self.animation.setStartValue(start_pos)
        self.animation.setEndValue(end_pos)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.start()

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        fig = Figure(figsize=(width, height), dpi=dpi)
        fig.patch.set_alpha(0.0)
        self.axes = fig.add_subplot(111)
        self.axes.patch.set_alpha(0.0)
        super(MplCanvas, self).__init__(fig)
        self.setParent(parent)

class DashboardWidget(QWidget):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.setStyleSheet("background-color: transparent;")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        cards_layout = QHBoxLayout()
        self.total_employees_card = self.create_info_card("إجمالي عدد الموظفين", "0", PATHS["icons"]["employee_list"])
        self.employees_on_leave_card = self.create_info_card("موظفون في عطلة اليوم", "0", PATHS["icons"]["add_vacation"])
        self.leave_warnings_card = self.create_info_card("تنبيهات العطل", "", PATHS["icons"]["alarm"])
        cards_layout.addWidget(self.total_employees_card)
        cards_layout.addWidget(self.employees_on_leave_card)
        cards_layout.addWidget(self.leave_warnings_card)
        layout.addLayout(cards_layout)
        
        self.chart_canvas = MplCanvas(self, width=5, height=4, dpi=100)
        layout.addWidget(self.chart_canvas)

        refresh_button = QPushButton("تحديث")
        refresh_button.clicked.connect(self.refresh_dashboard)
        layout.addWidget(refresh_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.refresh_dashboard()

    def create_info_card(self, title, value, icon_path):
        card = QFrame()
        card.setObjectName("info_card")
        card_layout = QVBoxLayout(card)
        title_label = QLabel(title)
        title_label.setFont(QFont(UI_FONT_FAMILY, 12, QFont.Weight.Bold))
        value_label = QLabel(value)
        value_label.setObjectName("value_label")
        value_label.setFont(QFont(UI_FONT_FAMILY, 24, QFont.Weight.Bold))
        icon_label = QLabel()
        if os.path.exists(icon_path):
            icon_label.setPixmap(QPixmap(icon_path).scaled(QSize(48, 48), Qt.AspectRatioMode.KeepAspectRatio))
        card_layout.addWidget(icon_label)
        card_layout.addWidget(title_label)
        card_layout.addWidget(value_label)
        return card

    def refresh_dashboard(self):
        total_employees = len(self.db.get_all_employees())
        employees_on_leave = self.db.get_employees_on_leave_today()
        leave_end_warnings = self.db.get_employees_nearing_leave_end(days=3)
        warning_texts = [f"{w['full_name']} (تنتهي في {w['end_date']})" for w in leave_end_warnings] if leave_end_warnings else []
        
        self.total_employees_card.findChild(QLabel, "value_label").setText(str(total_employees))
        self.employees_on_leave_card.findChild(QLabel, "value_label").setText(str(employees_on_leave))
        self.leave_warnings_card.findChild(QLabel, "value_label").setText("\n".join(warning_texts) if warning_texts else "لا توجد تنبيهات")
        self.update_leave_summary_chart()

    def update_leave_summary_chart(self):
        # Now that get_all_leaves is implemented in DatabaseManager, this will work.
        leaves = self.db.get_all_leaves()
        self.chart_canvas.axes.clear()
        text_color = '#333'
        
        if not leaves:
            self.chart_canvas.axes.text(0.5, 0.5, get_display(arabic_reshaper.reshape("لا توجد بيانات لعرضها")), ha='center', va='center', fontsize=12, color=text_color)
        else:
            df = pd.DataFrame(leaves)
            leave_summary = df.groupby('leave_type')['days_count'].sum()
            reshaped_labels = [get_display(arabic_reshaper.reshape(label)) for label in leave_summary.index]
            self.chart_canvas.axes.bar(reshaped_labels, leave_summary.values, color='#dc3545')
            self.chart_canvas.axes.set_title(get_display(arabic_reshaper.reshape("ملخص العطل حسب النوع")), color=text_color)
            self.chart_canvas.axes.set_ylabel(get_display(arabic_reshaper.reshape("مجموع الأيام")), color=text_color)
            self.chart_canvas.axes.tick_params(axis='x', rotation=45, colors=text_color)
        
        self.chart_canvas.axes.tick_params(axis='y', colors=text_color)
        self.chart_canvas.axes.spines['top'].set_visible(False)
        self.chart_canvas.axes.spines['right'].set_visible(False)
        self.chart_canvas.axes.spines['bottom'].set_color(text_color)
        self.chart_canvas.axes.spines['left'].set_color(text_color)
        self.chart_canvas.figure.tight_layout()
        self.chart_canvas.draw()

class EmployeeManagementWidget(QWidget):
    def __init__(self, db_manager, refresh_callback, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.db = db_manager
        self.refresh_callback = refresh_callback
        self.all_employees_data = []
        self.init_ui()
        self.setup_model()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        top_bar = self.create_top_bar()
        self.employee_table = self.create_table_view()
        layout.addLayout(top_bar)
        layout.addWidget(self.employee_table)

    def create_top_bar(self):
        top_bar_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("البحث بالاسم أو الرقم الوظيفي...")
        self.search_input.textChanged.connect(self.search_employee)
        
        btn_add = QPushButton("إضافة موظف")
        btn_add.setIcon(QIcon(PATHS["icons"]["add_employee"]))
        btn_add.clicked.connect(self.add_employee)
        
        btn_edit = QPushButton("تعديل البيانات الشخصية")
        btn_edit.setIcon(QIcon(PATHS["icons"]["edit"]))
        btn_edit.clicked.connect(self.edit_employee)
        
        btn_transfer = QPushButton("نقل الموظف")
        btn_transfer.setIcon(QIcon(PATHS["icons"]["transfer_employee"]))
        btn_transfer.clicked.connect(self.transfer_employee)
        
        btn_delete = QPushButton("حذف الموظف")
        btn_delete.setIcon(QIcon(PATHS["icons"]["remove_employee"]))
        btn_delete.clicked.connect(self.delete_employee)
        
        btn_export = QPushButton("تصدير Excel")
        btn_export.setIcon(QIcon(PATHS["icons"]["print"]))
        btn_export.clicked.connect(self.export_to_excel)
        
        btn_print_report = QPushButton("طباعة تقرير PDF")
        btn_print_report.setIcon(QIcon(PATHS["icons"]["print"]))
        btn_print_report.clicked.connect(self.print_employee_report)

        top_bar_layout.addWidget(btn_add)
        top_bar_layout.addWidget(btn_edit)
        top_bar_layout.addWidget(btn_transfer)
        top_bar_layout.addWidget(btn_delete)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(self.search_input)
        top_bar_layout.addStretch()
        top_bar_layout.addWidget(btn_export)
        top_bar_layout.addWidget(btn_print_report)
        return top_bar_layout

    def create_table_view(self):
        table = QTableView()
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        return table

    def setup_model(self):
        self.model = QStandardItemModel(self)
        self.employee_table.setModel(self.model)
        self.refresh_data()

    def refresh_data(self):
        self.all_employees_data = self.db.get_all_employees()
        self.model.clear()
        headers = ["الرقم الوظيفي", "الاسم الكامل", "القسم", "المنصب", "تاريخ الميلاد", "رقم الهاتف", "تاريخ التعيين"]
        self.model.setHorizontalHeaderLabels(headers)

        for emp in self.all_employees_data:
            row_items = [
                QStandardItem(emp.get("reg_number")),
                QStandardItem(emp.get("full_name")),
                QStandardItem(emp.get("department_name")),
                QStandardItem(emp.get("position_name")),
                QStandardItem(emp.get("birth_date")),
                QStandardItem(emp.get("phone_number")),
                QStandardItem(emp.get("employment_date")),
            ]
            balance_data = self.db.get_employee_leave_balance(emp.get("reg_number"))
            if balance_data.get("total", 0) <= 5:
                for item in row_items:
                    item.setBackground(QBrush(QColor("#f8d7da")))
            self.model.appendRow(row_items)

    def add_employee(self):
        departments = self.db.get_departments()
        positions = self.db.get_positions()
        if not departments:
            QMessageBox.warning(self, "خطأ", "يجب إضافة قسم واحد على الأقل قبل إضافة موظف.")
            return
        dialog = AddEmployeeDialog(self.db, departments, positions, self)
        if dialog.exec():
            personal_data, position_data = dialog.get_data()
            success, message = self.db.add_employee(personal_data, position_data)
            if success:
                self.refresh_callback()
                QMessageBox.information(self, "نجاح", message)
            else:
                QMessageBox.warning(self, "خطأ", message)

    def edit_employee(self):
        selected_row = self.employee_table.currentIndex().row()
        if selected_row < 0:
            QMessageBox.warning(self, "خطأ", "الرجاء تحديد موظف لتعديله.")
            return
        
        reg_number = self.model.item(selected_row, 0).text()
        employee_data = next((item for item in self.all_employees_data if item["reg_number"] == reg_number), None)
        if not employee_data:
            return

        departments = self.db.get_departments()
        positions = self.db.get_positions()
        dialog = AddEmployeeDialog(self.db, departments, positions, self, original_reg_number=reg_number)
        dialog.setWindowTitle("تعديل بيانات الموظف")
        
        # Populate the dialog with existing data
        dialog.reg_number.setText(employee_data.get("reg_number", ""))
        dialog.full_name.setText(employee_data.get("full_name", ""))
        dialog.birth_date.setDate(QDate.fromString(employee_data.get("birth_date", ""), "yyyy-MM-dd"))
        dialog.phone_number.setText(employee_data.get("phone_number", ""))
        dialog.department_combo.setCurrentText(employee_data.get("department_name", ""))
        dialog.update_positions(employee_data.get("department_name", "")) # Ensure positions are loaded
        dialog.position_combo.setCurrentText(employee_data.get("position_name", ""))
        dialog.employment_date.setDate(QDate.fromString(employee_data.get("employment_date", ""), "yyyy-MM-dd"))
        
        if dialog.exec():
            personal_data, position_data = dialog.get_data()
            # Call the new full update method
            success, message = self.db.update_employee_full(reg_number, personal_data, position_data, employee_data)
            
            if success:
                self.refresh_callback()
                QMessageBox.information(self, "نجاح", message)
            else:
                QMessageBox.warning(self, "خطأ", message)

    def transfer_employee(self):
        selected_row = self.employee_table.currentIndex().row()
        if selected_row < 0:
            QMessageBox.warning(self, "خطأ", "الرجاء تحديد موظف لنقله.")
            return
        
        reg_number = self.model.item(selected_row, 0).text()
        employee_data = next((item for item in self.all_employees_data if item["reg_number"] == reg_number), None)
        if not employee_data:
            return

        dialog = TransferEmployeeDialog(self.db, employee_data, self)
        if dialog.exec():
            data = dialog.get_data()
            if self.db.transfer_employee(**data):
                self.refresh_data()
                QMessageBox.information(self, "نجاح", "تم نقل الموظف بنجاح.")
            else:
                QMessageBox.critical(self, "خطأ", "فشلت عملية نقل الموظف.")

    def delete_employee(self):
        selected_row = self.employee_table.currentIndex().row()
        if selected_row < 0:
            QMessageBox.warning(self, "خطأ", "الرجاء تحديد موظف لحذفه.")
            return
        reg_number = self.model.item(selected_row, 0).text()
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل أنت متأكد من حذف الموظف المحدد؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes: 
            self.db.delete_employee(reg_number)
            self.refresh_callback()
            QMessageBox.information(self, "نجاح", "تم حذف الموظف.")

    def search_employee(self, search_term):
        search_term = search_term.lower()
        for i in range(self.model.rowCount()):
            name = self.model.item(i, 1).text().lower()
            reg = self.model.item(i, 0).text()
            self.employee_table.setRowHidden(i, search_term not in name and search_term not in reg)

    def export_to_excel(self):
        if not self.all_employees_data:
            QMessageBox.information(self, "لا توجد بيانات", "جدول الموظفين فارغ.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ ملف Excel", "قائمة_الموظفين.xlsx", "Excel Files (*.xlsx)")
        if not file_path:
            return

        try:
            df = pd.DataFrame(self.all_employees_data)
            column_map = {
                "reg_number": "الرقم الوظيفي",
                "full_name": "الاسم الكامل",
                "department_name": "القسم الحالي",
                "position_name": "المنصب الحالي",
                "birth_date": "تاريخ الميلاد",
                "phone_number": "رقم الهاتف",
                "employment_date": "تاريخ التعيين"
            }
            df = df[list(column_map.keys())]
            df.rename(columns=column_map, inplace=True)

            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='الموظفين', startrow=3)

                workbook = writer.book
                worksheet = writer.sheets['الموظفين']
                worksheet.sheet_view.rightToLeft = True

                title_font = Font(name='Cairo', size=16, bold=True, color="FFFFFF")
                title_fill = PatternFill(start_color="c82333", end_color="c82333", fill_type="solid")
                title_alignment = Alignment(horizontal='center', vertical='center')

                header_font = Font(name='Cairo', size=12, bold=True, color="FFFFFF")
                header_fill = PatternFill(start_color="a21b29", end_color="a21b29", fill_type="solid")
                header_alignment = Alignment(horizontal='center', vertical='center')

                cell_font = Font(name='Tajawal', size=11)
                cell_alignment = Alignment(horizontal='right', vertical='center')

                worksheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(df.columns))
                title_cell = worksheet.cell(row=1, column=1)
                title_cell.value = "القائمة الإسمية للموظفين"
                title_cell.font = title_font
                title_cell.fill = title_fill
                title_cell.alignment = title_alignment

                worksheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(df.columns))
                date_cell = worksheet.cell(row=2, column=1)
                date_cell.value = f"تاريخ التصدير: {QDate.currentDate().toString('yyyy-MM-dd')}"
                date_cell.font = Font(name='Cairo', size=10)
                date_cell.alignment = Alignment(horizontal='left', vertical='center')

                for col_idx, column_title in enumerate(df.columns, 1):
                    cell = worksheet.cell(row=4, column=col_idx)
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_alignment

                for row in worksheet.iter_rows(min_row=5, max_row=worksheet.max_row, min_col=1, max_col=len(df.columns)):
                    for cell in row:
                        cell.font = cell_font
                        cell.alignment = cell_alignment

                for col_idx in range(1, len(df.columns) + 1):
                    column_letter = get_column_letter(col_idx)
                    max_length = 0
                    
                    header_cell = worksheet.cell(row=4, column=col_idx)
                    if header_cell.value:
                        max_length = len(str(header_cell.value))

                    for cell in worksheet[column_letter]:
                        if cell.row < 5:
                            continue
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    
                    adjusted_width = (max_length + 5)
                    worksheet.column_dimensions[column_letter].width = adjusted_width

            QMessageBox.information(self, "نجاح", f"تم تصدير القائمة بنجاح إلى:\n{os.path.abspath(file_path)}")
        except PermissionError:
            QMessageBox.critical(self, "خطأ في الأذونات", f"فشل تصدير الملف.\n\nلا يمكن الوصول إلى المسار: {file_path}\n\nالرجاء التأكد من:\n1. أن الملف غير مفتوح في برنامج آخر (مثل Excel).\n2. أن لديك صلاحية الكتابة في هذا المجلد.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل تصدير الملف: {e}")

    def print_employee_report(self):
        selected_row = self.employee_table.currentIndex().row()
        if selected_row < 0:
            QMessageBox.warning(self, "خطأ", "الرجاء تحديد موظف.")
            return
        reg_number = self.model.item(selected_row, 0).text()
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ تقرير PDF", f"تقرير_{reg_number}.pdf", "PDF Files (*.pdf)")
        if file_path:
            try:
                report_generator.create_employee_report_pdf(self.db, reg_number, file_path)
                QMessageBox.information(self, "نجاح", f"تم حفظ التقرير بنجاح في:\n{os.path.abspath(file_path)}")
            except Exception as e:
                QMessageBox.critical(self, "خطأ في التصدير", f"فشل إنشاء ملف PDF: {e}")

class BackupRestoreWidget(QWidget):
    def __init__(self, db_manager, main_window_instance, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.main_window = main_window_instance
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        backup_group = QGroupBox("النسخ الاحتياطي لقاعدة البيانات")
        backup_layout = QVBoxLayout(backup_group)
        backup_label = QLabel("انقر لإنشاء نسخة احتياطية من قاعدة البيانات الحالية في ملف آمن.")
        backup_label.setWordWrap(True)
        btn_backup = QPushButton("إنشاء نسخة احتياطية")
        btn_backup.setIcon(QIcon(PATHS["icons"].get("backup", "")))
        btn_backup.clicked.connect(self.backup_database)
        backup_layout.addWidget(backup_label)
        backup_layout.addWidget(btn_backup)
        
        restore_group = QGroupBox("استعادة قاعدة البيانات")
        restore_layout = QVBoxLayout(restore_group)
        restore_label = QLabel("تحذير: استعادة قاعدة البيانات ستحذف جميع البيانات الحالية بشكل دائم وتستبدلها ببيانات النسخة الاحتياطية. سيتم إغلاق البرنامج بعد الاستعادة ويجب إعادة تشغيله يدويًا.")
        restore_label.setWordWrap(True)
        restore_label.setStyleSheet("color: red;")
        btn_restore = QPushButton("استعادة من نسخة احتياطية")
        btn_restore.clicked.connect(self.restore_database)
        restore_layout.addWidget(restore_label)
        restore_layout.addWidget(btn_restore)

        layout.addWidget(backup_group)
        layout.addWidget(restore_group)

    def backup_database(self):
        default_filename = f"backup_{QDate.currentDate().toString('yyyy-MM-dd')}.db"
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ النسخة الاحتياطية", default_filename, "SQLite Database (*.db)")
        if file_path:
            try:
                self.db.conn.commit()
                shutil.copyfile(self.db.db_name, file_path)
                QMessageBox.information(self, "نجاح", f"تم حفظ النسخة الاحتياطية بنجاح في:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل إنشاء النسخة الاحتياطية: {e}")

    def restore_database(self):
        reply = QMessageBox.warning(self, "تأكيد الاستعادة", "هل أنت متأكد؟ سيتم استبدال جميع بياناتك الحالية.", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.No:
            return
        file_path, _ = QFileDialog.getOpenFileName(self, "اختر ملف النسخة الاحتياطية", "", "SQLite Database (*.db)")
        if file_path:
            try:
                self.db.close()
                shutil.copyfile(file_path, self.db.db_name)
                QMessageBox.information(self, "اكتملت الاستعادة", "تمت استعادة قاعدة البيانات بنجاح. سيتم الآن إغلاق البرنامج. يرجى إعادة تشغيله.")
                self.main_window.close()
            except Exception as e:
                QMessageBox.critical(self, "خطأ فادح", f"فشل استعادة قاعدة البيانات: {e}")
                self.db.reconnect()

class DeptPosManagementWidget(QWidget):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.db = db_manager
        self.init_ui()
        self.refresh_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        add_group = self.create_add_group()
        del_group = self.create_delete_group()
        main_layout.addWidget(add_group)
        main_layout.addWidget(del_group)
        main_layout.addStretch()
        btn_clear = QPushButton("مسح الحقول")
        btn_clear.clicked.connect(self.clear_fields)
        main_layout.addWidget(btn_clear, alignment=Qt.AlignmentFlag.AlignLeft)

    def create_add_group(self):
        group = QGroupBox("إضافة قسم أو منصب")
        layout = QVBoxLayout(group)
        layout.setSpacing(15)
        form = QFormLayout()
        form.setSpacing(10)
        self.dept_name_input = QLineEdit()
        self.dept_name_input.setMinimumHeight(35)
        form.addRow("اسم القسم الجديد:", self.dept_name_input)
        self.pos_name_input = QLineEdit()
        self.pos_name_input.setMinimumHeight(35)
        form.addRow("اسم المنصب الجديد:", self.pos_name_input)
        self.pos_dept_select = QComboBox()
        self.pos_dept_select.setMinimumHeight(35)
        form.addRow("اختر القسم:", self.pos_dept_select)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        btn_add_dept = QPushButton("إضافة قسم")
        btn_add_dept.clicked.connect(self.add_department)
        btn_add_pos = QPushButton("إضافة منصب")
        btn_add_pos.clicked.connect(self.add_position)
        for btn in [btn_add_dept, btn_add_pos]:
            btn.setObjectName("dept_pos_button")
            btn.setIcon(QIcon(PATHS["icons"].get("add_dept_pos", "")))
            buttons.addWidget(btn)
        layout.addLayout(buttons)
        return group

    def create_delete_group(self):
        group = QGroupBox("حذف قسم أو منصب")
        layout = QVBoxLayout(group)
        layout.setSpacing(15)
        form = QFormLayout()
        form.setSpacing(10)
        self.del_dept_select = QComboBox()
        self.del_dept_select.setMinimumHeight(35)
        form.addRow("اختر القسم للحذف:", self.del_dept_select)
        self.del_pos_dept_select = QComboBox()
        self.del_pos_dept_select.setMinimumHeight(35)
        self.del_pos_dept_select.currentTextChanged.connect(self.update_delete_position_dropdown)
        form.addRow("من قسم:", self.del_pos_dept_select)
        self.del_pos_select = QComboBox()
        self.del_pos_select.setMinimumHeight(35)
        form.addRow("اختر المنصب للحذف:", self.del_pos_select)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        btn_del_dept = QPushButton("حذف القسم المحدد")
        btn_del_dept.clicked.connect(self.delete_department)
        btn_del_pos = QPushButton("حذف المنصب المحدد")
        btn_del_pos.clicked.connect(self.delete_position)
        for btn in [btn_del_dept, btn_del_pos]:
            btn.setObjectName("dept_pos_button")
            btn.setIcon(QIcon(PATHS["icons"].get("remove_employee", "")))
            buttons.addWidget(btn)
        layout.addLayout(buttons)
        return group

    def refresh_data(self):
        self.departments = self.db.get_departments()
        self.positions = self.db.get_positions()
        self.update_department_dropdowns()

    def update_department_dropdowns(self):
        for dropdown in [self.pos_dept_select, self.del_dept_select, self.del_pos_dept_select]:
            current_text = dropdown.currentText()
            dropdown.clear()
            if self.departments:
                dropdown.addItems(sorted(list(self.departments.keys())))
                if current_text in self.departments:
                    dropdown.setCurrentText(current_text)
        self.update_delete_position_dropdown(self.del_pos_dept_select.currentText())

    def update_delete_position_dropdown(self, department):
        self.del_pos_select.clear()
        if department and department in self.positions:
            self.del_pos_select.addItems(sorted(self.positions[department]))

    def add_department(self):
        dept_name = self.dept_name_input.text().strip()
        if not dept_name:
            QMessageBox.warning(self, "خطأ", "اسم القسم لا يمكن أن يكون فارغاً.")
            return
        if self.db.add_department(dept_name):
            self.refresh_data()
            self.dept_name_input.clear()
            QMessageBox.information(self, "نجاح", f"تمت إضافة قسم '{dept_name}' بنجاح.")
        else:
            QMessageBox.warning(self, "خطأ", "هذا القسم موجود بالفعل.")

    def add_position(self):
        pos_name = self.pos_name_input.text().strip()
        dept_name = self.pos_dept_select.currentText()
        if not pos_name or not dept_name:
            QMessageBox.warning(self, "خطأ", "يجب إدخال اسم المنصب واختيار قسم.")
            return
        if self.db.add_position(pos_name, dept_name):
            self.refresh_data()
            self.pos_name_input.clear()
            QMessageBox.information(self, "نجاح", f"تمت إضافة منصب '{pos_name}' إلى قسم '{dept_name}'.")
        else:
            QMessageBox.warning(self, "خطأ", "هذا المنصب موجود بالفعل في هذا القسم.")

    def delete_department(self):
        dept_name = self.del_dept_select.currentText()
        if not dept_name:
            QMessageBox.warning(self, "خطأ", "الرجاء اختيار قسم لحذفه.")
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", f"هل أنت متأكد من حذف قسم '{dept_name}'؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            success, message = self.db.delete_department(dept_name)
            if success:
                self.refresh_data()
                QMessageBox.information(self, "نجاح", message)
            else:
                QMessageBox.warning(self, "خطأ", message)

    def delete_position(self):
        dept_name = self.del_pos_dept_select.currentText()
        pos_name = self.del_pos_select.currentText()
        if not dept_name or not pos_name:
            QMessageBox.warning(self, "خطأ", "الرجاء اختيار القسم والمنصب للحذف.")
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", f"هل أنت متأكد من حذف منصب '{pos_name}'?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_position(pos_name, dept_name)
            self.refresh_data()
            QMessageBox.information(self, "نجاح", "تم حذف المنصب بنجاح.")

    def clear_fields(self):
        self.dept_name_input.clear()
        self.pos_name_input.clear()

class LeaveManagementWidget(QWidget):
    def __init__(self, db_manager, user_role, refresh_callback, parent=None):
        super().__init__(parent)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.db = db_manager
        self.user_role = user_role
        self.refresh_callback = refresh_callback
        self.init_ui()
        self.setup_model()

    def init_ui(self):
        layout = QVBoxLayout(self)
        top_bar = self.create_top_bar()
        
        leaves_group = QGroupBox("سجلات العطل المعتمدة")
        leaves_layout = QVBoxLayout(leaves_group)
        self.leave_table = self.create_table_view("leaves_table")
        leaves_layout.addWidget(self.leave_table)

        balance_group = QGroupBox("أرصدة عطل الموظفين")
        balance_layout = QVBoxLayout(balance_group)
        self.balance_table = self.create_table_view("balance_table")
        balance_layout.addWidget(self.balance_table)

        layout.addLayout(top_bar)
        layout.addWidget(leaves_group, 1)
        layout.addWidget(balance_group, 1)

    def create_top_bar(self):
        top_bar_layout = QHBoxLayout()
        btn_add = QPushButton("إضافة عطلة")
        btn_add.setIcon(QIcon(PATHS["icons"]["add_vacation"]))
        btn_delete = QPushButton("حذف العطلة المحددة")
        btn_delete.setIcon(QIcon(PATHS["icons"]["remove_employee"]))
        btn_add.clicked.connect(self.add_leave)
        btn_delete.clicked.connect(self.delete_leave)
        top_bar_layout.addWidget(btn_add)
        top_bar_layout.addWidget(btn_delete)

        if self.user_role == 'admin':
            btn_adjust_balance = QPushButton("تعديل رصيد")
            btn_adjust_balance.setIcon(QIcon(PATHS["icons"]["edit"]))
            btn_adjust_balance.clicked.connect(self.adjust_balance)
            top_bar_layout.addWidget(btn_adjust_balance)

            btn_manage_leave_types = QPushButton("إدارة أنواع العطل")
            btn_manage_leave_types.clicked.connect(self.manage_leave_types)
            top_bar_layout.addWidget(btn_manage_leave_types)

        top_bar_layout.addStretch()
        return top_bar_layout

    def create_table_view(self, name):
        table = QTableView()
        table.setObjectName(name)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        return table

    def setup_model(self):
        self.model = QStandardItemModel()
        self.leave_table.setModel(self.model)
        self.balance_model = QStandardItemModel()
        self.balance_table.setModel(self.balance_model)
        self.refresh_data()

    def refresh_data(self):
        self.refresh_leave_data()
        self.refresh_balance_data()

    def refresh_leave_data(self):
        self.model.clear()
        headers = ["المعرف", "الرقم الوظيفي", "اسم الموظف", "نوع العطلة", "تاريخ البدء", "تاريخ الانتهاء", "عدد الأيام", "الحالة", "خصم من الرصيد؟"]
        self.model.setHorizontalHeaderLabels(headers)
        
        leaves = self.db.get_all_leaves()
        for leave in leaves:
            row = [
                QStandardItem(str(leave.get('id', ''))),
                QStandardItem(leave.get('employee_reg_number', '')),
                QStandardItem(leave.get('full_name', '')),
                QStandardItem(leave.get('leave_type', '')),
                QStandardItem(leave.get('start_date', '')),
                QStandardItem(leave.get('end_date', '')),
                QStandardItem(str(leave.get('days_count', ''))),
                QStandardItem(leave.get('status', '')),
                QStandardItem("نعم" if leave.get('was_deducted') == 1 else "لا")
            ]
            self.model.appendRow(row)
        self.leave_table.hideColumn(0) # Hide ID

    def refresh_balance_data(self):
        self.balance_model.removeRows(0, self.balance_model.rowCount())
        all_balances = self.db.get_all_employee_balances()
        if not all_balances:
            self.balance_model.clear()
            self.balance_model.setHorizontalHeaderLabels(["الاسم الكامل", "الرقم الوظيفي", "الرصيد الإجمالي"])
            return

        all_years = set().union(*(d.get("breakdown", {}).keys() for d in all_balances.values()))
        years_to_display = sorted([int(y) for y in all_years], reverse=True)
        headers = ["الاسم الكامل", "الرقم الوظيفي"] + [f"رصيد {y}" for y in years_to_display] + ["الرصيد الإجمالي"]
        self.balance_model.setHorizontalHeaderLabels(headers)

        for reg_number, balance_data in all_balances.items():
            row_items = [
                QStandardItem(balance_data.get('full_name', 'N/A')),
                QStandardItem(reg_number)
            ]
            yearly_breakdown = balance_data.get("breakdown", {})
            for year in years_to_display:
                row_items.append(QStandardItem(str(yearly_breakdown.get(str(year), 0))))
            row_items.append(QStandardItem(str(balance_data.get("total", 0))))
            for item in row_items:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.balance_model.appendRow(row_items)

    def add_leave(self):
        dialog = AddLeaveDialog(self.db, self)
        if dialog.exec():
            leave_data = dialog.get_data()
            if not leave_data:
                return
            if self.db.add_leave(leave_data):
                self.refresh_callback()
                QMessageBox.information(self, "نجاح", "تمت إضافة العطلة بنجاح.")
            else:
                QMessageBox.critical(self, "فشل", "فشلت عملية إضافة العطلة.")

    def delete_leave(self):
        selected_row = self.leave_table.currentIndex().row()
        if selected_row < 0:
            QMessageBox.warning(self, "خطأ", "الرجاء تحديد عطلة لحذفها.")
            return
        leave_id = self.model.item(selected_row, 0).text()
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل أنت متأكد؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes: 
            self.db.delete_leave(leave_id)
            self.refresh_callback()
            QMessageBox.information(self, "نجاح", "تم حذف العطلة بنجاح.")

    def adjust_balance(self):
        dialog = AdjustBalanceDialog(self.db, self)
        if dialog.exec():
            data = dialog.get_data()
            self.db.set_balance_adjustment(data["reg_number"], data["year"], data["adjustment_days"])
            self.refresh_callback()
            QMessageBox.information(self, "نجاح", "تم تعديل الرصيد بنجاح.")

    def manage_leave_types(self):
        dialog = ManageLeaveTypesDialog(self.db, self)
        dialog.exec()
        self.refresh_callback()

class UserManagementWidget(QWidget):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.init_ui()

    def init_ui(self):
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout = QVBoxLayout(self)
        
        self.user_table = QTableView()
        self.user_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.user_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.user_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.user_table.clicked.connect(self.user_selected)
        layout.addWidget(self.user_table)

        form_group = QGroupBox("إدارة المستخدم")
        form_layout = QFormLayout(form_group)
        self.username_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("اتركه فارغاً لعدم التغيير")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.role_combo = QComboBox()
        self.role_combo.addItems(['admin', 'user'])
        form_layout.addRow("اسم المستخدم:", self.username_input)
        form_layout.addRow("كلمة المرور:", self.password_input)
        form_layout.addRow("الدور:", self.role_combo)
        layout.addWidget(form_group)

        button_layout = QHBoxLayout()
        btn_new = QPushButton("جديد")
        btn_new.clicked.connect(self.clear_form)
        btn_save = QPushButton("حفظ")
        btn_save.clicked.connect(self.save_user)
        btn_delete = QPushButton("حذف")
        btn_delete.clicked.connect(self.delete_user)
        btn_change_password = QPushButton("تغيير كلمة المرور")
        btn_change_password.clicked.connect(self.change_password)
        button_layout.addWidget(btn_new)
        button_layout.addWidget(btn_save)
        button_layout.addWidget(btn_delete)
        button_layout.addWidget(btn_change_password)
        layout.addLayout(button_layout)
        
        self.load_users()

    def load_users(self):
        users = self.db.get_all_users()
        model = QStandardItemModel(len(users), 2)
        model.setHorizontalHeaderLabels(["اسم المستخدم", "الدور"])
        for row, user in enumerate(users):
            username_item = QStandardItem(user['username'])
            role_item = QStandardItem(user['role'])
            username_item.setFlags(username_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            role_item.setFlags(role_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            model.setItem(row, 0, username_item)
            model.setItem(row, 1, role_item)
        self.user_table.setModel(model)
        self.clear_form()

    def user_selected(self, index):
        row = index.row()
        username = self.user_table.model().index(row, 0).data()
        role = self.user_table.model().index(row, 1).data()
        self.username_input.setText(username)
        self.username_input.setReadOnly(True)
        self.role_combo.setCurrentText(role)
        self.password_input.clear()

    def clear_form(self):
        self.username_input.clear()
        self.username_input.setReadOnly(False)
        self.password_input.clear()
        self.role_combo.setCurrentIndex(1)
        self.user_table.clearSelection()

    def save_user(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        role = self.role_combo.currentText()
        if not username:
            QMessageBox.warning(self, "خطأ", "اسم المستخدم لا يمكن أن يكون فارغاً.")
            return
        if self.username_input.isReadOnly(): # Existing user
            # Update role if it changed
            current_user_data = next((u for u in self.db.get_all_users() if u['username'] == username), None)
            if current_user_data and current_user_data['role'] != role:
                self.db.update_user_role(username, role)
            
            # Update password if provided
            if password:
                self.db.update_user_password(username, password)
            QMessageBox.information(self, "نجاح", "تم تعديل بيانات المستخدم بنجاح.")
        else: # New user
            if not password:
                QMessageBox.warning(self, "خطأ", "كلمة المرور مطلوبة.")
                return
            if self.db.add_user(username, password, role):
                QMessageBox.information(self, "نجاح", "تمت إضافة المستخدم بنجاح.")
            else:
                QMessageBox.warning(self, "خطأ", "اسم المستخدم موجود بالفعل.")
        self.load_users()

    def delete_user(self):
        selected_rows = self.user_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "خطأ", "الرجاء تحديد مستخدم لحذفه.")
            return
        username = self.user_table.model().index(selected_rows[0].row(), 0).data()
        if username == 'admin':
            QMessageBox.warning(self, "خطأ", "لا يمكن حذف المستخدم المسؤول.")
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", f"هل أنت متأكد من حذف المستخدم {username}?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_user(username)
            self.load_users()
            QMessageBox.information(self, "نجاح", "تم حذف المستخدم بنجاح.")

    def change_password(self):
        selected_rows = self.user_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "خطأ", "الرجاء تحديد مستخدم.")
            return
        username = self.user_table.model().index(selected_rows[0].row(), 0).data()
        dialog = ChangePasswordDialog(self)
        if dialog.exec():
            new_password = dialog.get_passwords()
            if new_password:
                self.db.update_user_password(username, new_password)
                QMessageBox.information(self, "نجاح", f"تم تغيير كلمة مرور المستخدم {username} بنجاح.")
            else:
                QMessageBox.warning(self, "خطأ", "كلمتا المرور غير متطابقتين.")