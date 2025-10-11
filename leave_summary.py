
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTableView,
    QLineEdit, QHeaderView, QMessageBox, QFileDialog, QGroupBox
)
from PyQt6.QtGui import QIcon, QStandardItemModel, QStandardItem
from PyQt6.QtCore import Qt, QSize

from report_generator import create_employee_report_pdf
from config import PATHS

class LeaveSummaryWidget(QWidget):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.init_ui()
        self.refresh_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Top controls
        top_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("ابحث عن موظف بالاسم أو الرقم الوظيفي...")
        self.search_input.textChanged.connect(self.filter_table)
        top_layout.addWidget(self.search_input)

        self.print_report_button = QPushButton("طباعة تقرير الموظف")
        self.print_report_button.setIcon(QIcon(PATHS["icons"]["print"]))
        self.print_report_button.setEnabled(False)
        self.print_report_button.clicked.connect(self.print_employee_report)
        top_layout.addWidget(self.print_report_button)
        
        main_layout.addLayout(top_layout)

        # Table view
        self.table_view = QTableView()
        self.table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table_view.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["الرقم الوظيفي", "الاسم الكامل", "الرصيد الإجمالي للعطل (أيام)"])
        self.table_view.setModel(self.model)
        self.table_view.selectionModel().selectionChanged.connect(self.on_selection_changed)
        
        main_layout.addWidget(self.table_view)
        
        # No data label
        self.no_data_label = QLabel("لا يوجد موظفون لعرضهم. يرجى إضافة موظفين أولاً من قسم إدارة الموظفين.")
        self.no_data_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_data_label.setStyleSheet("font-size: 16px; color: grey;")
        main_layout.addWidget(self.no_data_label)
        self.no_data_label.hide()


    def refresh_data(self):
        try:
            self.model.removeRows(0, self.model.rowCount())
            balances = self.db_manager.get_all_employee_balances()

            if not balances:
                self.table_view.hide()
                self.no_data_label.show()
                return

            self.table_view.show()
            self.no_data_label.hide()

            # Dynamically determine columns from the data itself
            all_years = set()
            for data in balances.values():
                all_years.update(data.get("breakdown", {}).keys())
            
            # Sort years numerically, descending
            years_to_display = sorted([int(y) for y in all_years], reverse=True)

            headers = ["الرقم الوظيفي", "الاسم الكامل"]
            for year in years_to_display:
                headers.append(f"رصيد {year}")
            headers.append("الرصيد الإجمالي")
            self.model.setHorizontalHeaderLabels(headers)

            for reg_number, data in balances.items():
                row_items = [
                    QStandardItem(reg_number),
                    QStandardItem(data.get("full_name", ""))
                ]
                
                yearly_breakdown = data.get("breakdown", {})
                for year in years_to_display:
                    balance_for_year = yearly_breakdown.get(str(year), 0)
                    item = QStandardItem(str(balance_for_year))
                    row_items.append(item)

                total_balance_item = QStandardItem(str(data.get("total", 0)))
                row_items.append(total_balance_item)
                
                row_items[0].setData(reg_number, Qt.ItemDataRole.UserRole)

                self.model.appendRow(row_items)
            
            self.table_view.setColumnHidden(0, True) # Hide the reg_number column
        except Exception as e:
            QMessageBox.critical(self, "خطأ في تحميل البيانات", f"حدث خطأ أثناء تحميل أرصدة الموظفين: {e}")
            self.table_view.hide()
            self.no_data_label.setText(f"خطأ في تحميل البيانات: {e}")
            self.no_data_label.show()


    def filter_table(self, text):
        for i in range(self.model.rowCount()):
            match = False
            reg_number = self.model.item(i, 0).data(Qt.ItemDataRole.UserRole)
            full_name = self.model.item(i, 1).text()
            
            if text.lower() in full_name.lower() or text in str(reg_number):
                match = True
            
            self.table_view.setRowHidden(i, not match)

    def on_selection_changed(self, selected, deselected):
        self.print_report_button.setEnabled(len(selected.indexes()) > 0)

    def print_employee_report(self):
        selected_rows = self.table_view.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "خطأ", "يرجى تحديد موظف أولاً.")
            return

        reg_number_index = selected_rows[0].sibling(selected_rows[0].row(), 0)
        reg_number = self.model.data(reg_number_index, Qt.ItemDataRole.UserRole)

        if not reg_number:
            QMessageBox.critical(self, "خطأ فادح", "لا يمكن استرداد الرقم الوظيفي للموظف.")
            return

        employee_name = self.model.item(selected_rows[0].row(), 1).text().replace(" ", "_")
        default_path = os.path.join(os.path.expanduser("~"), "Desktop", f"تقرير_{employee_name}.pdf")
        
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ التقرير", default_path, "PDF Files (*.pdf)")

        if file_path:
            try:
                create_employee_report_pdf(self.db_manager, reg_number, file_path)
                QMessageBox.information(self, "نجاح", f"تم حفظ التقرير بنجاح في: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل إنشاء التقرير: {e}")

