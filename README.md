
# 🧠 نظام إدارة إجازات الموظفين | Employee Leave Management System

## 🇸🇦 الوصف بالعربية

### 🧩 1. نظرة عامة على المشروع

نظام **إدارة إجازات الموظفين** هو تطبيق مكتبي (Desktop Application) شامل ومصمم خصيصًا لإدارة بيانات الموظفين، وتتبع الإجازات، وحساب الأرصدة بكفاءة ودقة.
تم تطويره كحل محلي (Standalone) يضمن **أمان وخصوصية البيانات** دون الحاجة إلى اتصال دائم بالإنترنت.

يهدف هذا النظام إلى **تسهيل مهام الموارد البشرية** من خلال واجهة رسومية سهلة الاستخدام باللغة العربية،
تُمكِّن المستخدم من إدارة الموظفين والإجازات والتقارير بضغطة زر.

---

### ⚙️ 2. المميزات الأساسية

* 🧭 **لوحة تحكم رئيسية:** عرض سريع للإحصائيات الهامة (عدد الموظفين، الإجازات الحالية، التنبيهات).
* 👥 **إدارة الموظفين:** إضافة، تعديل، وحذف الموظفين مع سجل وظيفي كامل.
* 🗓️ **إدارة الإجازات:** تسجيل الإجازات (سنوية، مرضية...) مع حساب تلقائي للرصيد.
* 🏢 **الأقسام والمناصب:** تنظيم هيكل المؤسسة بشكل احترافي.
* 📊 **التقارير:**

  * إنشاء تقارير **PDF** فردية لكل موظف.
  * تصدير بيانات الموظفين إلى **Excel**.
* 🔐 **إدارة المستخدمين:** تسجيل دخول آمن مع صلاحيات (مدير / مستخدم).
* 💾 **النسخ الاحتياطي والاستعادة:** لحماية البيانات من الضياع.
* 🌐 **واجهة عربية بالكامل** مع دعم الاتجاه من اليمين إلى اليسار (RTL).

---

### 💻 3. التقنيات المستخدمة

* **Python**
* **PyQt6** لواجهة المستخدم
* **SQLite** كقاعدة بيانات
* **Pandas** لتصدير البيانات إلى Excel
* **WeasyPrint** لتوليد تقارير PDF
* **Matplotlib** للرسوم البيانية
* **Bcrypt** لتشفير كلمات المرور

---

### 🚀 4. التثبيت والاستخدام

1. قم بتثبيت المكتبات المطلوبة:

   ```bash
   pip install -r requirements.txt
   ```
2. قم بتشغيل التطبيق:

   ```bash
   python main.py
   ```
3. عند التشغيل الأول، يتم إنشاء مستخدم افتراضي:

   * اسم المستخدم: **admin**
   * كلمة المرور: **admin**
     (سيُطلب منك تغييرها فورًا لأسباب أمنية).

---

### 💼 5. حالات الاستخدام

* الشركات الصغيرة والمتوسطة (SMEs).
* أقسام الموارد البشرية (HR).
* المؤسسات الحكومية والخاصة التي تفضل حلولًا محلية.
* المطورون الراغبون في تخصيص النظام أو البناء عليه.

---

### 🧠 6. القيمة المضافة

* 🧩 **حل متكامل** يغطي جميع احتياجات إدارة الإجازات.
* 🎯 **سهولة الاستخدام** بواجهة عربية كاملة.
* 🔒 **أمان وخصوصية عالية** للبيانات المحلية.
* ⚡ **كفاءة عالية** في حساب الإجازات وتتبع الموظفين.
* 🧱 **قابل للتخصيص** لتوسيع الوظائف مستقبلاً.

---

### 🔒 7. الترخيص والحقوق

هذا المشروع مرخص بموجب **MIT License**.
تم تطويره بواسطة **F.M.** — جميع الحقوق محفوظة.

---

## 🇬🇧 English Description

### 🧩 1. Project Overview

**Employee Leave Management System** is a standalone desktop application designed to efficiently manage employee data, leave records, and balance calculations.
It provides a secure, local solution that ensures **data privacy** and **reliable performance** without requiring a cloud connection.

The system simplifies HR tasks with an **intuitive Arabic user interface**, enabling easy employee management, leave tracking, and professional reporting.

---

### ⚙️ 2. Key Features

* 🧭 **Dashboard:** Quick overview of employees, active leaves, and alerts.
* 👥 **Employee Management:** Add, edit, or delete employees with detailed job history.
* 🗓️ **Leave Management:** Register different types of leaves (annual, sick, etc.) with automatic balance calculations.
* 🏢 **Departments & Positions:** Organize company structure efficiently.
* 📊 **Reports:**

  * Generate **PDF reports** per employee.
  * Export full employee lists to **Excel**.
* 🔐 **User Roles & Security:** Login system with admin/user privileges.
* 💾 **Backup & Restore:** Built-in tool to secure and recover data.
* 🌐 **Full Arabic UI** with RTL layout support.

---

### 💻 3. Technologies Used

* Python
* PyQt6 (GUI)
* SQLite (Database)
* Pandas (Excel Export)
* WeasyPrint (PDF Reports)
* Matplotlib (Charts)
* Bcrypt (Password Encryption)

---

### 🚀 4. Installation & Usage

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```
2. Run the app:

   ```bash
   python main.py
   ```
3. Default login credentials:

   * Username: **admin**
   * Password: **admin**
     (You’ll be prompted to change it for security reasons.)

---

### 💼 5. Use Cases

* Small and medium businesses (SMEs).
* HR departments for internal leave tracking.
* Private or public organizations preferring on-premise HR tools.
* Developers seeking a customizable HR base project.

---

### 🧠 6. Why It’s Valuable

* Comprehensive all-in-one HR leave management solution.
* Simple Arabic interface with logical workflow.
* Secure local data storage (no external servers).
* Accurate automation of leave balance calculations.
* Clean, modular code structure for customization.

---

### 🔒 7. License & Credits

Licensed under the **MIT License**.
Developed by **F.M.** — All rights reserved.

---

