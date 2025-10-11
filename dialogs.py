import os
import re
import json
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QMessageBox,
    QComboBox, QDateEdit, QDialogButtonBox, QLabel, QSpinBox, QGroupBox,
    QTableView, QHeaderView, QAbstractItemView, QCheckBox, QAbstractSpinBox,
    QWidget, QHBoxLayout, QTextEdit
)
from PyQt6.QtGui import QIcon, QPixmap, QFont, QStandardItemModel, QStandardItem, QColor
from PyQt6.QtCore import Qt, QSize, QDate

# --- استيراد الإعدادات المركزية ---
from config import PATHS, UI_FONT_FAMILY

# --- دالة مساعدة للتعامل مع صيغ الجمع والمفرد لكلمة "يوم" ---
def get_arabic_day_term(count):
    if count == 1: return "يوم"
    if count == 2: return "يومان"
    if 3 <= count <= 10: return "أيام"
    return "يوم"

class LoginWindow(QDialog):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("تسجيل الدخول")
        if os.path.exists(PATHS["icons"]["login"]): self.setWindowIcon(QIcon(PATHS["icons"]["login"]))
        self.setModal(True)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setFixedSize(400, 250)
        self.user_role = None
        self.username = None
        self.password = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        form_layout = QFormLayout()
        self.username_input = QLineEdit(); self.username_input.setPlaceholderText("اسم المستخدم")
        form_layout.addRow(self.create_icon_label(PATHS["icons"]["user_login"]), self.username_input)
        self.password_input = QLineEdit(); self.password_input.setPlaceholderText("كلمة المرور")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addRow(self.create_icon_label(PATHS["icons"]["login"]), self.password_input)
        layout.addLayout(form_layout)
        layout.addStretch()
        login_button = QPushButton("دخول"); login_button.clicked.connect(self.handle_login)
        layout.addWidget(login_button)

    def create_icon_label(self, icon_path):
        label = QLabel()
        if os.path.exists(icon_path): label.setPixmap(QPixmap(icon_path).scaled(QSize(24, 24), Qt.AspectRatioMode.KeepAspectRatio))
        return label

    def handle_login(self, checked=False):
        self.username = self.username_input.text()
        self.password = self.password_input.text()
        role = self.db_manager.verify_user(self.username, self.password)
        if role:
            self.user_role = role
            self.accept()
        else:
            QMessageBox.warning(self, "خطأ في الدخول", "اسم المستخدم أو كلمة المرور غير صحيحة.")

class AddLeaveDialog(QDialog):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("إضافة عطلة جديدة")
        self.setMinimumWidth(500)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        self.custom_deduction_breakdown = None

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        self.employee_combo = QComboBox()
        self.leave_type_combo = QComboBox()
        self.start_date_edit = QDateEdit(QDate.currentDate())
        self.start_date_edit.setCalendarPopup(True)
        self.end_date_edit = QDateEdit(QDate.currentDate())
        self.end_date_edit.setCalendarPopup(True)
        self.deduct_from_balance_checkbox = QCheckBox("خصم من الرصيد السنوي")
        self.deduct_from_balance_checkbox.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.populate_employees()
        self.populate_leave_types()

        form_layout.addRow("الموظف:", self.employee_combo)
        form_layout.addRow("نوع العطلة:", self.leave_type_combo)
        form_layout.addRow("تاريخ البدء:", self.start_date_edit)
        form_layout.addRow("تاريخ الانتهاء:", self.end_date_edit)
        form_layout.addRow(self.deduct_from_balance_checkbox)
        layout.addLayout(form_layout)

        self.deduction_group = QGroupBox("خطة الخصم")
        deduction_layout = QVBoxLayout()
        self.balance_label = QLabel("رصيد الموظف: N/A")
        self.deduction_plan_label = QLabel("الخطة التلقائية (FIFO): سيتم تحديثها.")
        self.customize_button = QPushButton("تخصيص الخصم")
        self.customize_button.clicked.connect(self.open_custom_deduction_dialog)
        
        deduction_layout.addWidget(self.balance_label)
        deduction_layout.addWidget(self.deduction_plan_label)
        deduction_layout.addWidget(self.customize_button)
        self.deduction_group.setLayout(deduction_layout)
        layout.addWidget(self.deduction_group)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        self.leave_type_combo.currentTextChanged.connect(self.update_ui_state)
        self.employee_combo.currentIndexChanged.connect(self.update_ui_state)
        self.start_date_edit.dateChanged.connect(self.update_ui_state)
        self.end_date_edit.dateChanged.connect(self.update_ui_state)

        self.update_ui_state()

    def update_ui_state(self):
        self.update_deduction_checkbox()
        self.update_deduction_plan()

    def populate_employees(self):
        employees = self.db_manager.get_all_employees()
        for emp in employees:
            self.employee_combo.addItem(f"{emp['full_name']} ({emp['reg_number']})", emp['reg_number'])

    def populate_leave_types(self):
        self.leave_type_combo.clear()
        leave_types_data = self.db_manager.get_leave_types()
        for item in leave_types_data:
            self.leave_type_combo.addItem(item['name'], item)

    def update_deduction_checkbox(self):
        leave_type_data = self.leave_type_combo.currentData()
        if not leave_type_data:
            self.deduct_from_balance_checkbox.setChecked(False)
            self.deduct_from_balance_checkbox.setEnabled(False)
            return

        should_deduct = bool(leave_type_data.get('deduct_from_annual', 0))
        self.deduct_from_balance_checkbox.setChecked(should_deduct)
        self.deduct_from_balance_checkbox.setEnabled(False)

    def update_deduction_plan(self):
        self.custom_deduction_breakdown = None
        is_deductible = self.deduct_from_balance_checkbox.isChecked()
        self.deduction_group.setVisible(is_deductible)
        if not is_deductible: return

        reg_number = self.employee_combo.currentData()
        if not reg_number: return

        balance_data = self.db_manager.get_employee_leave_balance(reg_number)
        total_balance = balance_data.get('total', 0)
        self.balance_label.setText(f"<b>رصيد الموظف الإجمالي:</b> {total_balance} {get_arabic_day_term(total_balance)}")

        leave_days = self.start_date_edit.date().daysTo(self.end_date_edit.date()) + 1
        if leave_days <= 0:
            self.deduction_plan_label.setText("الرجاء تحديد تواريخ صحيحة.")
            self.customize_button.setEnabled(False)
            return

        temp_balance = balance_data.get("breakdown", {}).copy()
        fifo_plan = {}
        days_to_deduct = leave_days
        
        for year_str in sorted(temp_balance.keys()):
            if days_to_deduct == 0: break
            available_days = temp_balance[year_str]
            if available_days > 0:
                deduct_amount = min(days_to_deduct, available_days)
                fifo_plan[year_str] = deduct_amount
                days_to_deduct -= deduct_amount
        
        if days_to_deduct > 0:
            plan_text = "<font color='red'>تحذير: الرصيد غير كافٍ!</font>"
            self.customize_button.setEnabled(False)
        else:
            plan_text = "<b>الخطة التلقائية (FIFO):</b> " + ", ".join([f"{days} {get_arabic_day_term(days)} من {year}" for year, days in fifo_plan.items()])
            self.customize_button.setEnabled(True)
        
        self.deduction_plan_label.setText(plan_text)

    def open_custom_deduction_dialog(self):
        reg_number = self.employee_combo.currentData()
        leave_days = self.start_date_edit.date().daysTo(self.end_date_edit.date()) + 1
        balance_data = self.db_manager.get_employee_leave_balance(reg_number)
        
        dialog = CustomizeDeductionDialog(leave_days, balance_data.get('breakdown', {}), self)
        if dialog.exec():
            self.custom_deduction_breakdown = dialog.get_data()
            plan_text = "<b>الخطة المخصصة:</b> " + ", ".join([f"{days} {get_arabic_day_term(days)} من {year}" for year, days in self.custom_deduction_breakdown.items()])
            self.deduction_plan_label.setText(plan_text)

    def accept(self):
        if self.start_date_edit.date() > self.end_date_edit.date():
            QMessageBox.warning(self, "خطأ في التاريخ", "تاريخ نهاية العطلة لا يمكن أن يكون قبل تاريخ بدايتها.")
            return
        
        is_deductible = self.deduct_from_balance_checkbox.isChecked()
        if is_deductible:
            leave_days = self.start_date_edit.date().daysTo(self.end_date_edit.date()) + 1
            reg_number = self.employee_combo.currentData()
            balance_data = self.db_manager.get_employee_leave_balance(reg_number)
            total_balance = balance_data.get('total', 0)
            if leave_days > total_balance:
                QMessageBox.warning(self, "رصيد غير كافٍ", f"رصيد الموظف ({total_balance} {get_arabic_day_term(total_balance)}) غير كافٍ لهذه العطلة ({leave_days} {get_arabic_day_term(leave_days)}).")
                return

        super().accept()

    def get_data(self):
        start_date = self.start_date_edit.date()
        end_date = self.end_date_edit.date()
        days_count = start_date.daysTo(end_date) + 1
        
        return {
            "employee_reg_number": self.employee_combo.currentData(),
            "leave_type": self.leave_type_combo.currentText(),
            "start_date": start_date.toString("yyyy-MM-dd"),
            "end_date": end_date.toString("yyyy-MM-dd"),
            "days_count": days_count,
            "was_deducted": 1 if self.deduct_from_balance_checkbox.isChecked() else 0,
            "deduction_breakdown": self.custom_deduction_breakdown
        }

class CustomizeDeductionDialog(QDialog):
    def __init__(self, total_days_to_deduct, balance_breakdown, parent=None):
        super().__init__(parent)
        self.total_days = total_days_to_deduct
        self.balance = {year: days for year, days in balance_breakdown.items() if days > 0}
        
        self.setWindowTitle("تخصيص خصم الرصيد")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumWidth(400)

        self.spin_boxes = {}
        self.layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.info_label = QLabel(f"مجموع الأيام المطلوب خصمها: {self.total_days} {get_arabic_day_term(self.total_days)}")
        self.remaining_label = QLabel()
        self.layout.addWidget(self.info_label)
        self.layout.addWidget(self.remaining_label)

        for year, days_available in sorted(self.balance.items()):
            spin = QSpinBox()
            spin.setRange(0, days_available)
            spin.valueChanged.connect(self.update_remaining)
            self.spin_boxes[year] = spin
            label_text = f"رصيد سنة {year} (المتاح: {days_available} {get_arabic_day_term(days_available)}):"
            form_layout.addRow(label_text, spin)
        
        self.layout.addLayout(form_layout)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.validate_and_accept)
        self.buttons.rejected.connect(self.reject)
        self.layout.addWidget(self.buttons)

        self.update_remaining()

    def update_remaining(self):
        allocated_days = sum(spin.value() for spin in self.spin_boxes.values())
        remaining = self.total_days - allocated_days
        self.remaining_label.setText(f"الأيام المتبقية للتوزيع: {remaining} {get_arabic_day_term(remaining)}")
        
        if remaining == 0: self.remaining_label.setStyleSheet("color: green;")
        else: self.remaining_label.setStyleSheet("color: red;")

    def validate_and_accept(self):
        allocated_days = sum(spin.value() for spin in self.spin_boxes.values())
        if allocated_days != self.total_days:
            QMessageBox.warning(self, "خطأ", f"يجب أن يكون مجموع الأيام الموزعة مساوياً لـ {self.total_days}.")
            return
        self.accept()

    def get_data(self):
        return {year: spin.value() for year, spin in self.spin_boxes.items() if spin.value() > 0}

class AddEmployeeDialog(QDialog):
    def __init__(self, db_manager, departments, positions_data, parent=None, original_reg_number=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.original_reg_number = original_reg_number
        self.setWindowTitle("إضافة موظف جديد")
        if os.path.exists(PATHS["icons"]["add_employee"]): self.setWindowIcon(QIcon(PATHS["icons"]["add_employee"]))
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumWidth(400)
        self.departments = departments
        self.positions_data = positions_data
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.reg_number = QLineEdit()
        self.reg_number.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.full_name = QLineEdit()
        self.birth_date = QDateEdit(); self.birth_date.setCalendarPopup(True); self.birth_date.setDate(QDate.currentDate())
        self.phone_number = QLineEdit()
        self.department_combo = QComboBox(); self.position_combo = QComboBox()
        self.employment_date = QDateEdit(); self.employment_date.setCalendarPopup(True); self.employment_date.setDate(QDate.currentDate())
        if self.departments: self.department_combo.addItems(self.departments.keys())
        self.department_combo.currentTextChanged.connect(self.update_positions)
        form_layout.addRow("الرقم الوظيفي:", self.reg_number); form_layout.addRow("الاسم الكامل:", self.full_name)
        form_layout.addRow("تاريخ الميلاد:", self.birth_date); form_layout.addRow("رقم الهاتف:", self.phone_number)
        form_layout.addRow("القسم:", self.department_combo); form_layout.addRow("المنصب:", self.position_combo)
        form_layout.addRow("تاريخ التعيين:", self.employment_date)
        layout.addLayout(form_layout)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("إضافة الموظف")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("إلغاء")
        layout.addWidget(self.buttons)
        self.update_positions(self.department_combo.currentText())

    def accept(self):
        reg_number = self.reg_number.text().strip()
        full_name = self.full_name.text().strip()
        phone_number = self.phone_number.text().strip()

        if not all([reg_number, full_name, self.department_combo.currentText(), self.position_combo.currentText()]):
            QMessageBox.warning(self, "بيانات ناقصة", "الرجاء ملء جميع الحقول الإلزامية (الرقم الوظيفي، الاسم، القسم، المنصب).")
            return

        if not reg_number.isdigit():
            QMessageBox.warning(self, "خطأ في الإدخال", "الرقم الوظيفي يجب أن يحتوي على أرقام فقط.")
            return

        if self.original_reg_number:
            if reg_number != self.original_reg_number and self.db_manager.employee_exists(reg_number):
                QMessageBox.warning(self, "خطأ", "الرقم الوظيفي الجديد الذي أدخلته موجود بالفعل لموظف آخر.")
                return
        else:
            if self.db_manager.employee_exists(reg_number):
                QMessageBox.warning(self, "خطأ", "موظف بهذا الرقم الوظيفي موجود بالفعل.")
                return

        if phone_number and not re.match(r'^\d+$', phone_number):
             QMessageBox.warning(self, "خطأ في الإدخال", "رقم الهاتف يجب أن يحتوي على أرقام فقط.")
             return

        super().accept()

    def update_positions(self, department):
        self.position_combo.clear()
        if department in self.positions_data and self.positions_data[department]:
            self.position_combo.addItems(self.positions_data[department])
            self.position_combo.setEnabled(True)
            self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(True)
            self.position_combo.setPlaceholderText("")
        else:
            self.position_combo.setEnabled(False)
            self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
            self.position_combo.setPlaceholderText("لا توجد مناصب. أضف منصباً أولاً.")

    def get_data(self):
        personal_data = {
            "reg_number": self.reg_number.text().strip(), 
            "full_name": self.full_name.text().strip(), 
            "birth_date": self.birth_date.date().toString("yyyy-MM-dd"), 
            "phone_number": self.phone_number.text().strip(), 
            "employment_date": self.employment_date.date().toString("yyyy-MM-dd")
        }
        position_data = {
            "department": self.department_combo.currentText(), 
            "position": self.position_combo.currentText()
        }
        return personal_data, position_data

    def get_personal_data_for_update(self):
        return {
            "full_name": self.full_name.text().strip(), 
            "birth_date": self.birth_date.date().toString("yyyy-MM-dd"), 
            "phone_number": self.phone_number.text().strip(), 
            "employment_date": self.employment_date.date().toString("yyyy-MM-dd")
        }

class TransferEmployeeDialog(QDialog):
    def __init__(self, db_manager, employee_data, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.employee_data = employee_data
        self.setWindowTitle("نقل أو ترقية موظف")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumWidth(450)

        self.departments = self.db_manager.get_departments()
        self.positions_data = self.db_manager.get_positions()

        layout = QVBoxLayout(self)
        
        info_group = QGroupBox("البيانات الحالية للموظف")
        info_layout = QFormLayout(info_group)
        info_layout.addRow("الاسم:", QLabel(self.employee_data.get('full_name')))
        info_layout.addRow("الرقم الوظيفي:", QLabel(self.employee_data.get('reg_number')))
        info_layout.addRow("القسم الحالي:", QLabel(self.employee_data.get('department_name')))
        info_layout.addRow("المنصب الحالي:", QLabel(self.employee_data.get('position_name')))
        layout.addWidget(info_group)

        transfer_group = QGroupBox("البيانات الجديدة")
        form_layout = QFormLayout(transfer_group)
        
        self.department_combo = QComboBox()
        if self.departments: self.department_combo.addItems(self.departments.keys())
        self.department_combo.currentTextChanged.connect(self.update_positions)

        self.position_combo = QComboBox()
        self.transfer_date_edit = QDateEdit(QDate.currentDate())
        self.transfer_date_edit.setCalendarPopup(True)
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("اكتب سبب النقل أو الترقية هنا...")

        form_layout.addRow("القسم الجديد:", self.department_combo)
        form_layout.addRow("المنصب الجديد:", self.position_combo)
        form_layout.addRow("تاريخ النقل/الترقية:", self.transfer_date_edit)
        form_layout.addRow("ملاحظات:", self.notes_input)
        layout.addWidget(transfer_group)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("تأكيد النقل")
        layout.addWidget(self.buttons)

        self.update_positions(self.department_combo.currentText())

    def update_positions(self, department):
        self.position_combo.clear()
        if department in self.positions_data and self.positions_data[department]:
            self.position_combo.addItems(self.positions_data[department])
            self.position_combo.setEnabled(True)
            self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(True)
        else:
            self.position_combo.setEnabled(False)
            self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)

    def get_data(self):
        return {
            "reg_number": self.employee_data.get('reg_number'),
            "new_dept": self.department_combo.currentText(),
            "new_pos": self.position_combo.currentText(),
            "transfer_date": self.transfer_date_edit.date().toString("yyyy-MM-dd"),
            "notes": self.notes_input.toPlainText().strip()
        }

class AdjustBalanceDialog(QDialog):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("تعديل رصيد العطل")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumWidth(600)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.employee_combo = QComboBox()
        self.populate_employees()

        self.year_spin = QSpinBox()
        current_year = QDate.currentDate().year()
        self.year_spin.setRange(2000, current_year)
        self.year_spin.setValue(current_year)
        self.year_spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        self.year_spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        self.adjustment_spin = QSpinBox()
        self.adjustment_spin.setRange(-365, 365)
        self.adjustment_spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        self.adjustment_spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        form_layout.addRow("اختر الموظف:", self.employee_combo)
        form_layout.addRow("اختر السنة:", self.year_spin)
        form_layout.addRow("قيمة التعديل (أيام):", self.adjustment_spin)

        layout.addLayout(form_layout)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def populate_employees(self):
        employees = self.db_manager.get_all_employees()
        for emp in employees:
            self.employee_combo.addItem(f"{emp['full_name']} ({emp['reg_number']})", emp['reg_number'])

    def get_data(self):
        return {
            "reg_number": self.employee_combo.currentData(),
            "year": self.year_spin.value(),
            "adjustment_days": self.adjustment_spin.value()
        }

class ManageLeaveTypesDialog(QDialog):
    ANNUAL_LEAVE_NAME = "عطلة سنوية"

    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setWindowTitle("إدارة أنواع العطل")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumSize(700, 600)

        layout = QVBoxLayout(self)
        info_label = QLabel(f"ملاحظة: يتم التحكم في إعدادات '{self.ANNUAL_LEAVE_NAME}' من شاشة 'الإعدادات' الرئيسية. لا يمكن حذفها أو تعديلها من هنا.")
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #2c3e50; background-color: #ecf0f1; border: 1px solid #bdc3c7; padding: 8px; border-radius: 4px;")
        layout.addWidget(info_label)

        self.table_view = QTableView()
        self.table_view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["نوع العطلة", "المدة (أيام)", "يخصم من الرصيد السنوي"])
        self.table_view.setModel(self.model)
        layout.addWidget(self.table_view)

        add_group = QGroupBox("إضافة نوع جديد")
        add_layout = QFormLayout(add_group)
        self.name_input = QLineEdit()
        self.duration_input = QSpinBox()
        self.duration_input.setRange(0, 365)
        self.duration_input.setSuffix(" يوم")
        self.duration_input.setSpecialValueText("غير محددة")
        self.deduct_checkbox = QCheckBox("يخصم من الرصيد السنوي")
        self.deduct_checkbox.setChecked(True)
        add_button = QPushButton("إضافة النوع")
        add_button.clicked.connect(self.add_leave_type)
        add_layout.addRow("اسم النوع:", self.name_input)
        add_layout.addRow("المدة بالأيام:", self.duration_input)
        add_layout.addRow(self.deduct_checkbox)
        add_layout.addRow(add_button)
        layout.addWidget(add_group)

        delete_group = QGroupBox("حذف نوع محدد")
        delete_layout = QVBoxLayout(delete_group)
        delete_button = QPushButton("حذف النوع المحدد")
        delete_button.clicked.connect(self.delete_leave_type)
        delete_layout.addWidget(delete_button)
        layout.addWidget(delete_group)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        self.populate_table()

    def populate_table(self):
        self.model.removeRows(0, self.model.rowCount())
        leave_types = self.db_manager.get_leave_types()
        
        special_bg_color = QColor("#fffbe6")
        special_fg_color = QColor("#333333")

        for leave_type in leave_types:
            name_item = QStandardItem(leave_type['name'])
            duration_val = leave_type['duration_days']
            duration_text = str(duration_val) if duration_val > 0 else "غير محددة"
            duration_item = QStandardItem(duration_text)
            deduct_item = QStandardItem("نعم" if leave_type['deduct_from_annual'] else "لا")
            
            flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled

            if leave_type['name'] == self.ANNUAL_LEAVE_NAME:
                flags = Qt.ItemFlag.ItemIsEnabled
                for item in [name_item, duration_item, deduct_item]:
                    item.setBackground(special_bg_color)
                    item.setForeground(special_fg_color)
                name_item.setToolTip(f"لا يمكن تعديل أو حذف '{self.ANNUAL_LEAVE_NAME}'.")

            for item in [name_item, duration_item, deduct_item]:
                item.setFlags(flags)

            self.model.appendRow([name_item, duration_item, deduct_item])

    def add_leave_type(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "بيانات ناقصة", "الرجاء إدخال اسم نوع العطلة.")
            return

        if name == self.ANNUAL_LEAVE_NAME:
            QMessageBox.warning(self, "اسم محجوز", f"لا يمكن إضافة نوع عطلة باسم '{self.ANNUAL_LEAVE_NAME}'.")
            return

        duration = self.duration_input.value()
        deduct_from_annual = 1 if self.deduct_checkbox.isChecked() else 0

        if self.db_manager.add_leave_type(name, duration, deduct_from_annual):
            self.populate_table()
            self.name_input.clear()
            self.duration_input.setValue(0)
            QMessageBox.information(self, "نجاح", "تمت إضافة نوع العطلة بنجاح.")
        else:
            QMessageBox.warning(self, "خطأ", "نوع العطلة هذا موجود بالفعل.")

    def delete_leave_type(self):
        selected_rows = self.table_view.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "لم يتم التحديد", "الرجاء تحديد نوع عطلة لحذفه.")
            return

        selected_row = selected_rows[0].row()
        leave_type_name = self.model.item(selected_row, 0).text()

        if leave_type_name == self.ANNUAL_LEAVE_NAME:
            QMessageBox.warning(self, "غير مسموح", f"لا يمكن حذف '{self.ANNUAL_LEAVE_NAME}'.")
            return

        reply = QMessageBox.question(self, "تأكيد الحذف",
                                     f"هل أنت متأكد من حذف نوع العطلة '{leave_type_name}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            if self.db_manager.delete_leave_type(leave_type_name):
                self.populate_table()
                QMessageBox.information(self, "نجاح", "تم حذف نوع العطلة بنجاح.")
            else:
                QMessageBox.critical(self, "خطأ في الحذف", "حدث خطأ أثناء حذف نوع العطلة.")

class ChangePasswordDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("تغيير كلمة المرور")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumWidth(400)
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        self.new_password_input = QLineEdit()
        self.new_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addRow("كلمة المرور الجديدة:", self.new_password_input)
        form_layout.addRow("تأكيد كلمة المرور:", self.confirm_password_input)
        layout.addLayout(form_layout)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def get_passwords(self):
        new_password = self.new_password_input.text()
        confirm_password = self.confirm_password_input.text()
        if new_password and new_password == confirm_password:
            return new_password
        return None

class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("عن البرنامج")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setFixedSize(400, 500)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(15)
        logo_label = QLabel()
        logo_path = PATHS["images"].get("my_logo")
        if logo_path and os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            logo_label.setPixmap(pixmap.scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo_label)
        title_label = QLabel("برنامج إدارة عطل الموظفين \n(M.G.A.P.C)")
        title_label.setFont(QFont(UI_FONT_FAMILY, 14, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        dev_label = QLabel("تم تطويره بواسطة F.M")
        dev_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(dev_label)
        user_credit_label = QLabel("تم تطوير هذا البرنامج \nلموضفي تعاضدية العامة لأعوان الحماية المدنية\nبتوجهات مدير المركز الطبي الجهوي لولاية غرداية \n السيد قسوم إبراهيم \n  ©  جميع الحقوق محفوظة FM")
        user_credit_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(user_credit_label)
        ok_button = QPushButton("موافق")
        ok_button.clicked.connect(self.accept)
        layout.addWidget(ok_button, alignment=Qt.AlignmentFlag.AlignCenter)