import sqlite3
import bcrypt
import os
import json
from datetime import datetime, date, timedelta
from collections import defaultdict

class DatabaseManager:
    """
    A class to manage all database operations for the Employee Leave Management System.
    Includes employee transfer history.
    """
    DB_VERSION = 3 # New database version

    def __init__(self, db_name):
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        
        db_dir = os.path.dirname(db_name)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
            
        self.connect()
        self.create_tables()
        self._run_migrations() # Run migrations after creating tables
        self.create_special_leave_types()

    def connect(self):
        try:
            self.conn = sqlite3.connect(self.db_name)
            self.conn.row_factory = self.dict_factory
            self.cursor = self.conn.cursor()
            self.cursor.execute("PRAGMA foreign_keys = ON;")
        except sqlite3.Error as e:
            print(f"Database connection error: {e}")
            raise

    def dict_factory(self, cursor, row):
        d = {}
        for idx, col in enumerate(cursor.description):
            d[col[0]] = row[idx]
        return d

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None

    def reconnect(self):
        if not self.conn:
            self.connect()

    def execute_query(self, query, params=(), fetch=None):
        try:
            self.cursor.execute(query, params)
            if fetch == 'one':
                return self.cursor.fetchone()
            elif fetch == 'all':
                return self.cursor.fetchall()
            else:
                self.conn.commit()
                return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"Query failed: {query} with params {params} -> {e}")
            return None

    def create_tables(self):
        queries = [
            """CREATE TABLE IF NOT EXISTS employees (
                reg_number TEXT PRIMARY KEY, 
                full_name TEXT NOT NULL, 
                birth_date TEXT, 
                phone_number TEXT, 
                employment_date TEXT NOT NULL
            );""",
            """CREATE TABLE IF NOT EXISTS employment_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_reg_number TEXT NOT NULL,
                department_name TEXT NOT NULL,
                position_name TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT,
                notes TEXT,
                FOREIGN KEY (employee_reg_number) REFERENCES employees (reg_number) ON DELETE CASCADE,
                FOREIGN KEY (department_name, position_name) REFERENCES positions (department_name, name) ON UPDATE CASCADE
            );""",
            """CREATE TABLE IF NOT EXISTS leaves (
                id INTEGER PRIMARY KEY AUTOINCREMENT, employee_reg_number TEXT NOT NULL, leave_type TEXT NOT NULL,
                start_date TEXT NOT NULL, end_date TEXT NOT NULL, days_count INTEGER NOT NULL, status TEXT DEFAULT 'Approved',
                was_deducted INTEGER DEFAULT 0, deduction_breakdown TEXT,
                FOREIGN KEY (employee_reg_number) REFERENCES employees (reg_number) ON DELETE CASCADE
            );""",
            """CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin', 'user')));""",
            """CREATE TABLE IF NOT EXISTS departments (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE);""",
            """CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, department_name TEXT NOT NULL, 
                UNIQUE(name, department_name), FOREIGN KEY (department_name) REFERENCES departments (name) ON DELETE CASCADE
            );""",
            """CREATE TABLE IF NOT EXISTS leave_types (name TEXT PRIMARY KEY, duration_days INTEGER DEFAULT 0, deduct_from_annual INTEGER DEFAULT 1);""",
            """CREATE TABLE IF NOT EXISTS balance_adjustments (
                id INTEGER PRIMARY KEY AUTOINCREMENT, employee_reg_number TEXT NOT NULL, year INTEGER NOT NULL, 
                adjustment_days INTEGER NOT NULL, UNIQUE(employee_reg_number, year),
                FOREIGN KEY (employee_reg_number) REFERENCES employees (reg_number) ON DELETE CASCADE
            );""",
            """CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT);"""
        ]
        for query in queries:
            self.execute_query(query)
        self.execute_query("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('db_version', '1')")

    def _run_migrations(self):
        current_version_row = self.execute_query("SELECT value FROM app_settings WHERE key = 'db_version'", fetch='one')
        current_version = int(current_version_row['value']) if current_version_row else 1
        
        if current_version < 2:
            self._migrate_v1_to_v2()

        if current_version < 3:
            self._migrate_v2_to_v3()

        if current_version < self.DB_VERSION:
            self.execute_query("UPDATE app_settings SET value = ? WHERE key = 'db_version'", (str(self.DB_VERSION),))

    def _migrate_v1_to_v2(self):
        print("Running migration from v1 to v2...")
        try:
            # Check if old columns exist before trying to migrate
            self.cursor.execute("PRAGMA table_info(employees)")
            columns = [row['name'] for row in self.cursor.fetchall()]
            if 'department' not in columns or 'position' not in columns:
                print("Migration already applied or not needed. Skipping.")
                return

            # Fetch all employees with their old department and old position
            employees = self.execute_query("SELECT reg_number, department, position, employment_date FROM employees", fetch='all')
            
            for emp in employees:
                self.execute_query(
                    """INSERT INTO employment_history (employee_reg_number, department_name, position_name, start_date, notes)
                       VALUES (?, ?, ?, ?, ?)""",
                    (emp['reg_number'], emp['department'], emp['position'], emp['employment_date'], 'بيانات مرحّلة من النظام القديم')
                )
            
            # Re-create the employees table without the old columns
            self.execute_query("CREATE TABLE employees_new (reg_number TEXT PRIMARY KEY, full_name TEXT NOT NULL, birth_date TEXT, phone_number TEXT, employment_date TEXT NOT NULL);")
            self.execute_query("INSERT INTO employees_new (reg_number, full_name, birth_date, phone_number, employment_date) SELECT reg_number, full_name, birth_date, phone_number, employment_date FROM employees;")
            self.execute_query("DROP TABLE employees;")
            self.execute_query("ALTER TABLE employees_new RENAME TO employees;")
            
            self.conn.commit()
            print("Migration to v2 completed successfully.")
        except sqlite3.Error as e:
            print(f"An error occurred during migration: {e}")
            self.conn.rollback()
            raise

    def _migrate_v2_to_v3(self):
        print("Running migration from v2 to v3...")
        try:
            # Create a new employment_history table with the correct foreign key
            self.execute_query("""CREATE TABLE IF NOT EXISTS employment_history_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_reg_number TEXT NOT NULL,
                department_name TEXT NOT NULL,
                position_name TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT,
                notes TEXT,
                FOREIGN KEY (employee_reg_number) REFERENCES employees (reg_number) ON DELETE CASCADE,
                FOREIGN KEY (department_name, position_name) REFERENCES positions (department_name, name) ON UPDATE CASCADE
            );""")

            # Copy data from the old table to the new table
            self.execute_query("""INSERT INTO employment_history_new (id, employee_reg_number, department_name, position_name, start_date, end_date, notes)
               SELECT id, employee_reg_number, department_name, position_name, start_date, end_date, notes FROM employment_history;""")

            # Drop the old table
            self.execute_query("DROP TABLE employment_history;")

            # Rename the new table to the original name
            self.execute_query("ALTER TABLE employment_history_new RENAME TO employment_history;")
            
            self.conn.commit()
            print("Migration to v3 completed successfully.")
        except sqlite3.Error as e:
            print(f"An error occurred during migration to v3: {e}")
            self.conn.rollback()
            raise

    def create_special_leave_types(self):
        self.execute_query(
            "INSERT OR IGNORE INTO leave_types (name, duration_days, deduct_from_annual) VALUES (?, ?, ?)",
            ("عطلة سنوية", 0, 1)
        )
        self.execute_query(
            "UPDATE leave_types SET deduct_from_annual = 1, duration_days = 0 WHERE name = ?",
            ("عطلة سنوية",)
        )

    def create_default_user(self):
        if not self.get_all_users():
            password = "admin"
            self.add_user('admin', password, 'admin')
            return password
        return None

    def verify_user(self, username, password):
        user = self.execute_query("SELECT * FROM users WHERE username = ?", (username,), fetch='one')
        if user and user.get('password_hash') and bcrypt.checkpw(password.encode('utf-8'), user['password_hash']):
            return user['role']
        return None

    def add_user(self, username, password, role):
        if self.execute_query("SELECT * FROM users WHERE username = ?", (username,), fetch='one'):
            return False
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        self.execute_query("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", (username, hashed_password, role))
        return True

    def get_all_users(self):
        return self.execute_query("SELECT username, role FROM users", fetch='all')

    def update_user_password(self, username, new_password):
        hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
        self.execute_query("UPDATE users SET password_hash = ? WHERE username = ?", (hashed_password, username))

    def update_user_role(self, username, new_role):
        """Updates the role of an existing user."""
        self.execute_query("UPDATE users SET role = ? WHERE username = ?", (new_role, username))

    def delete_user(self, username):
        if username == 'admin': return
        self.execute_query("DELETE FROM users WHERE username = ?", (username,))

    def get_all_employees(self, search_term=None):
        query = """
            SELECT e.*, h.department_name, h.position_name
            FROM employees e
            JOIN employment_history h ON e.reg_number = h.employee_reg_number
            WHERE h.end_date IS NULL
        """
        params = ()
        if search_term:
            query += " AND (e.full_name LIKE ? OR e.reg_number LIKE ?)"
            params = (f'%{search_term}%', f'%{search_term}%')
        return self.execute_query(query, params, fetch='all')

    def employee_exists(self, reg_number):
        return self.execute_query("SELECT 1 FROM employees WHERE reg_number = ?", (reg_number,), fetch='one') is not None

    def add_employee(self, personal_data, position_data):
        if self.employee_exists(personal_data['reg_number']):
            return False, "موظف بهذا الرقم الوظيفي موجود بالفعل."
        
        dept_name = position_data['department']
        pos_name = position_data['position']

        # Check if the department and position combination exists in the positions table
        # This prevents foreign key mismatch errors
        position_exists_query = "SELECT 1 FROM positions WHERE name = ? AND department_name = ?"
        if not self.execute_query(position_exists_query, (pos_name, dept_name), fetch='one'):
            return False, f"القسم أو المنصب المحدد غير موجود: القسم '{dept_name}', المنصب '{pos_name}'. يرجى إضافتهما أولاً من شاشة إدارة الأقسام والمناصب."

        emp_query = "INSERT INTO employees (reg_number, full_name, birth_date, phone_number, employment_date) VALUES (?, ?, ?, ?, ?)"
        emp_params = (personal_data['reg_number'], personal_data['full_name'], personal_data['birth_date'], personal_data['phone_number'], personal_data['employment_date'])
        
        # Execute employee insertion and check for success
        if self.execute_query(emp_query, emp_params) is None:
            return False, "فشل إضافة بيانات الموظف الأساسية."

        # Explicitly set end_date to NULL to ensure the employee is considered active
        hist_query = "INSERT INTO employment_history (employee_reg_number, department_name, position_name, start_date, end_date, notes) VALUES (?, ?, ?, ?, ?, ?)"
        hist_params = (personal_data['reg_number'], dept_name, pos_name, personal_data['employment_date'], None, 'تعيين جديد')
        
        # Execute employment history insertion and check for success
        if self.execute_query(hist_query, hist_params) is None:
            # If history insertion fails, consider rolling back the employee insertion if needed,
            # but for now, returning an error is sufficient.
            return False, "فشل إضافة سجل التوظيف للموظف. قد يكون هناك مشكلة في القسم أو المنصب."
        
        return True, "تمت إضافة الموظف بنجاح."

    def update_employee(self, reg_number, data):
        query = "UPDATE employees SET full_name=?, birth_date=?, phone_number=?, employment_date=? WHERE reg_number=?"
        params = (data['full_name'], data['birth_date'], data['phone_number'], data['employment_date'], reg_number)
        self.execute_query(query, params)
        return True

    def update_employee_full(self, old_reg_number, personal_data, position_data, old_position_data):
        try:
            self.execute_query("PRAGMA foreign_keys=off;")
            self.cursor.execute("BEGIN TRANSACTION;")

            new_reg_number = personal_data['reg_number']

            # 1. Update reg_number in all related tables if it has changed
            if old_reg_number != new_reg_number:
                # employees table is handled below
                self.cursor.execute("UPDATE employment_history SET employee_reg_number = ? WHERE employee_reg_number = ?", (new_reg_number, old_reg_number))
                self.cursor.execute("UPDATE leaves SET employee_reg_number = ? WHERE employee_reg_number = ?", (new_reg_number, old_reg_number))
                self.cursor.execute("UPDATE balance_adjustments SET employee_reg_number = ? WHERE employee_reg_number = ?", (new_reg_number, old_reg_number))

            # 2. Update the main employees table
            update_emp_query = "UPDATE employees SET reg_number=?, full_name=?, birth_date=?, phone_number=?, employment_date=? WHERE reg_number=?"
            update_emp_params = (
                new_reg_number,
                personal_data['full_name'],
                personal_data['birth_date'],
                personal_data['phone_number'],
                personal_data['employment_date'],
                old_reg_number
            )
            self.cursor.execute(update_emp_query, update_emp_params)

            # 3. Check if department or position has changed and update history
            new_dept = position_data['department']
            new_pos = position_data['position']
            old_dept = old_position_data['department_name']
            old_pos = old_position_data['position_name']

            if new_dept != old_dept or new_pos != old_pos:
                transfer_date = date.today().isoformat()
                notes = "تعديل من شاشة إدارة الموظفين"
                
                # End the current position
                end_query = "UPDATE employment_history SET end_date = ? WHERE employee_reg_number = ? AND end_date IS NULL"
                self.cursor.execute(end_query, (transfer_date, new_reg_number)) # Use new_reg_number here

                # Add the new position
                start_query = "INSERT INTO employment_history (employee_reg_number, department_name, position_name, start_date, notes) VALUES (?, ?, ?, ?, ?)"
                self.cursor.execute(start_query, (new_reg_number, new_dept, new_pos, transfer_date, notes))

            self.conn.commit()
            return True, "تم تحديث بيانات الموظف بنجاح."
        except sqlite3.Error as e:
            self.conn.rollback()
            print(f"Full employee update failed: {e}")
            return False, f"فشل تحديث بيانات الموظف: {e}"
        finally:
            self.execute_query("PRAGMA foreign_keys=on;")

    def delete_employee(self, reg_number):
        self.execute_query("DELETE FROM employees WHERE reg_number = ?", (reg_number,))

    def transfer_employee(self, reg_number, new_dept, new_pos, transfer_date, notes):
        # End the current position
        end_query = "UPDATE employment_history SET end_date = ? WHERE employee_reg_number = ? AND end_date IS NULL"
        self.execute_query(end_query, (transfer_date, reg_number))

        # Add the new position
        start_query = "INSERT INTO employment_history (employee_reg_number, department_name, position_name, start_date, notes) VALUES (?, ?, ?, ?, ?)"
        self.execute_query(start_query, (reg_number, new_dept, new_pos, transfer_date, notes))
        return True

    def get_employee_history(self, reg_number):
        query = "SELECT * FROM employment_history WHERE employee_reg_number = ? ORDER BY start_date DESC"
        return self.execute_query(query, (reg_number,), fetch='all')

    def add_leave(self, data):
        query = "INSERT INTO leaves (employee_reg_number, leave_type, start_date, end_date, days_count, was_deducted, deduction_breakdown) VALUES (?, ?, ?, ?, ?, ?, ?)"
        deduction_breakdown_json = json.dumps(data.get('deduction_breakdown')) if data.get('deduction_breakdown') else None
        params = (data.get('employee_reg_number'), data.get('leave_type'), data.get('start_date'), data.get('end_date'), data.get('days_count'), data.get('was_deducted', 0), deduction_breakdown_json)
        result = self.execute_query(query, params)
        return result is not None

    def get_leaves_for_employee(self, reg_number):
        return self.execute_query("SELECT * FROM leaves WHERE employee_reg_number = ? ORDER BY start_date DESC", (reg_number,), fetch='all')

    # New method to get all leaves
    def get_all_leaves(self):
        """
        Fetches all leave records from the database, joining with the employees table
        to get the employee's full name.
        """
        query = """
            SELECT l.*, e.full_name
            FROM leaves l
            JOIN employees e ON l.employee_reg_number = e.reg_number
            ORDER BY l.start_date DESC
        """
        return self.execute_query(query, fetch='all')

    def delete_leave(self, leave_id):
        self.execute_query("DELETE FROM leaves WHERE id = ?", (leave_id,))

    def get_departments(self):
        return {d['name']: d['name'] for d in self.execute_query("SELECT name FROM departments ORDER BY name", fetch='all') or []}

    def add_department(self, name):
        if self.execute_query("SELECT 1 FROM departments WHERE name = ?", (name,), fetch='one'): return False
        self.execute_query("INSERT INTO departments (name) VALUES (?)", (name,))
        return True

    def delete_department(self, name):
        # Check if any employee is currently in this department
        active_employees = self.execute_query(
            "SELECT 1 FROM employment_history WHERE department_name = ? AND end_date IS NULL", (name,), fetch='one'
        )
        if active_employees:
            return False, "لا يمكن حذف القسم لوجود موظفين حاليين فيه. يرجى نقلهم أولاً."
        
        self.execute_query("DELETE FROM departments WHERE name = ?", (name,))
        return True, "تم حذف القسم بنجاح."

    def get_positions(self):
        positions_data = self.execute_query("SELECT name, department_name FROM positions ORDER BY name", fetch='all')
        positions = defaultdict(list)
        if positions_data: 
            for pos in positions_data: positions[pos['department_name']].append(pos['name'])
        return positions

    def add_position(self, name, department):
        if self.execute_query("SELECT 1 FROM positions WHERE name = ? AND department_name = ?", (name, department), fetch='one'): return False
        self.execute_query("INSERT INTO positions (name, department_name) VALUES (?, ?)", (name, department))
        return True

    def delete_position(self, name, department):
        self.execute_query("DELETE FROM positions WHERE name = ? AND department_name = ?", (name, department))

    def get_leave_types(self):
        return self.execute_query("SELECT * FROM leave_types ORDER BY name", fetch='all')

    def add_leave_type(self, name, duration, deduct_from_annual):
        if self.execute_query("SELECT 1 FROM leave_types WHERE name = ?", (name,), fetch='one'): return False
        self.execute_query("INSERT INTO leave_types (name, duration_days, deduct_from_annual) VALUES (?, ?, ?)", (name, duration, deduct_from_annual))
        return True

    def delete_leave_type(self, name):
        self.execute_query("DELETE FROM leave_types WHERE name = ?", (name,))

    def get_all_employee_balances(self, current_date=None):
        if current_date is None:
            current_date = date.today()

        ANNUAL_LEAVE_ALLOWANCE = 46
        BALANCE_START_YEAR = 2025
        
        current_year = current_date.year
        cutoff_date = date(current_year, 6, 1)

        employees = self.get_all_employees() or []
        all_leaves = self.execute_query("SELECT * FROM leaves WHERE was_deducted = 1 ORDER BY start_date", fetch='all') or []
        all_adjustments = self.execute_query("SELECT * FROM balance_adjustments", fetch='all') or []

        leaves_by_employee = defaultdict(list)
        for leave in all_leaves:
            leaves_by_employee[leave['employee_reg_number']].append(leave)

        adjustments_by_employee = defaultdict(dict)
        for adj in all_adjustments:
            adjustments_by_employee[adj['employee_reg_number']][str(adj['year'])] = int(adj['adjustment_days'])

        final_balances = {}
        for emp in employees:
            reg_number = emp['reg_number']
            try:
                employment_date = datetime.strptime(emp['employment_date'], '%Y-%m-%d').date()
            except (ValueError, TypeError):
                employment_date = date.today()

            start_year_of_balance = max(BALANCE_START_YEAR, employment_date.year)
            full_balance_breakdown = {}
            for year in range(start_year_of_balance, current_year + 1):
                full_balance_breakdown[str(year)] = ANNUAL_LEAVE_ALLOWANCE

            if reg_number in adjustments_by_employee:
                for year_str, adj_days in adjustments_by_employee[reg_number].items():
                    if year_str in full_balance_breakdown:
                        full_balance_breakdown[year_str] += adj_days

            if reg_number in leaves_by_employee:
                for leave in leaves_by_employee[reg_number]:
                    days_to_deduct = int(leave['days_count'])
                    sorted_years = sorted(full_balance_breakdown.keys())
                    
                    for year_str in sorted_years:
                        if days_to_deduct <= 0: break
                        available_days = full_balance_breakdown.get(year_str, 0)
                        if available_days > 0:
                            deduct_amount = min(days_to_deduct, available_days)
                            full_balance_breakdown[year_str] -= deduct_amount
                            days_to_deduct -= deduct_amount
            
            oldest_year_to_keep = current_year - 2
            if current_date >= cutoff_date:
                oldest_year_to_keep = current_year - 1

            final_breakdown = {
                year_str: balance
                for year_str, balance in full_balance_breakdown.items()
                if int(year_str) >= oldest_year_to_keep and int(year_str) >= BALANCE_START_YEAR
            }
            
            total_balance = sum(final_breakdown.values())
            
            final_balances[reg_number] = {
                "full_name": emp['full_name'],
                "total": total_balance,
                "breakdown": final_breakdown,
            }
        return final_balances

    def get_employee_leave_balance(self, reg_number, current_date=None):
        all_balances = self.get_all_employee_balances(current_date)
        return all_balances.get(reg_number, {"total": 0, "breakdown": {}})
    
    # --- Unchanged methods from original file ---
    def get_employees_on_leave_today(self):
        today = date.today().isoformat()
        query = "SELECT COUNT(DISTINCT employee_reg_number) as count FROM leaves WHERE start_date <= ? AND end_date >= ?"
        result = self.execute_query(query, (today, today), fetch='one')
        return result['count'] if result else 0

    def get_employees_nearing_leave_end(self, days=3):
        today = date.today()
        end_date_limit = (today + timedelta(days=days)).isoformat()
        query = """
            SELECT e.full_name, l.end_date
            FROM employees e
            JOIN leaves l ON e.reg_number = l.employee_reg_number
            WHERE l.end_date >= ? AND l.end_date <= ?
            ORDER BY l.end_date ASC
        """
        return self.execute_query(query, (today.isoformat(), end_date_limit), fetch='all')

    def set_balance_adjustment(self, reg_number, year, adjustment_days):
        self.execute_query("INSERT OR REPLACE INTO balance_adjustments (employee_reg_number, year, adjustment_days) VALUES (?, ?, ?)", (reg_number, year, adjustment_days))
