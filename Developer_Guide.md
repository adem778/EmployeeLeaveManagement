

# دليل المطورين لنظام إدارة إجازات الموظفين

## مقدمة

هذا الدليل مخصص للمطورين الذين يرغبون في فهم بنية "نظام إدارة إجازات الموظفين"، والمساهمة في تطويره، أو تعديله. المشروع هو تطبيق مكتبي تم تطويره باستخدام Python و PyQt6، ويهدف إلى توفير حل شامل ومستقل لإدارة شؤون الموظفين والإجازات.

## بنية المشروع (Project Structure)

يتكون المشروع من مجموعة من الملفات والمجلدات المنظمة لضمان سهولة الصيانة والتطوير:

- **`main.py`**: نقطة الدخول الرئيسية للتطبيق. مسؤول عن تهيئة الواجهة الرسومية، تحميل الأنماط والخطوط، وإطلاق النافذة الرئيسية.
- **`database.py`**: يحتوي على كلاس `DatabaseManager` الذي يدير جميع عمليات قاعدة البيانات (SQLite)، بما في ذلك إنشاء الجداول، والاستعلامات، والإضافات، والتحديثات.
- **`widgets.py`**: يضم الواجهات (Widgets) الرئيسية لكل قسم في التطبيق، مثل لوحة التحكم، إدارة الموظفين، وإدارة الإجازات.
- **`dialogs.py`**: يحتوي على جميع النوافذ الحوارية (Dialogs) المنبثقة المستخدمة لجمع مدخلات المستخدم، مثل إضافة موظف، إضافة إجازة، وتسجيل الدخول.
- **`report_generator.py`**: مسؤول عن إنشاء التقارير بصيغة PDF (باستخدام WeasyPrint) وتصدير البيانات إلى Excel (باستخدام Pandas).
- **`config.py`**: ملف مركزي لتخزين الثوابت، مثل مسارات الملفات (الأيقونات، الخطوط)، أسماء الخطوط، وإعدادات أخرى.
- **`style.qss`**: ملف Qt StyleSheet (مشابه لـ CSS) الذي يحدد المظهر المرئي الكامل للتطبيق.
- **`requirements.txt`**: قائمة بجميع المكتبات الخارجية التي يعتمد عليها المشروع.
- **`assets/`**: مجلد يحتوي على جميع الموارد الثابتة:
    - `fonts/`: ملفات الخطوط العربية المستخدمة في الواجهة.
    - `Icons/`: الأيقونات المستخدمة في الأزرار والنوافذ.
    - `Images/`: الصور مثل الشعارات والعلامات المائية.

## التثبيت والتشغيل (Installation & Run)

1.  **استنساخ المستودع (اختياري):**
    ```bash
    git clone <repository-url>
    cd EmployeeLeaveManagement
    ```
2.  **تثبيت المكتبات:**
    تأكد من أن لديك Python مثبتًا، ثم قم بتشغيل الأمر التالي في المجلد الرئيسي للمشروع:
    ```bash
    pip install -r requirements.txt
    ```
3.  **تشغيل التطبيق:**
    ```bash
    python main.py
    ```

## كيفية المساهمة أو التعديل

لتعديل الكود أو إضافة ميزة جديدة، اتبع الخطوات العامة التالية:

**مثال: إضافة حقل "الجنسية" (Nationality) للموظف:**

1.  **تعديل قاعدة البيانات:**
    - في `database.py`، قم بتعديل جدول `employees` في دالة `create_tables` لإضافة حقل `nationality TEXT`.
    - قم بتحديث دوال `add_employee` و `update_employee` لتشمل الحقل الجديد.

2.  **تعديل واجهة المستخدم:**
    - في `dialogs.py`، داخل كلاس `AddEmployeeDialog`، أضف `QLineEdit` جديدًا لإدخال الجنسية.
    - قم بتحديث دالة `get_data` في نفس الكلاس لتجميع البيانات من الحقل الجديد.

3.  **عرض البيانات:**
    - في `widgets.py`، داخل `EmployeeManagementWidget`، قم بتحديث `setup_model` لإضافة عمود "الجنسية" في جدول عرض الموظفين.

## أفضل الممارسات (Best Practices)

- **فصل الاهتمامات (Separation of Concerns):** احتفظ بمنطق قاعدة البيانات في `database.py`، ومنطق الواجهة في `widgets.py` و `dialogs.py`.
- **استخدام `config.py`:** لا تقم بكتابة مسارات الملفات أو القيم الثابتة مباشرة في الكود. استخدم دائمًا ملف `config.py` لسهولة التعديل.
- **التعليقات والتوثيق:** أضف تعليقات واضحة للكود المعقد واحرص على تحديث هذا الدليل عند إجراء تغييرات كبيرة.
- **تحديث `requirements.txt`:** عند إضافة مكتبة جديدة، قم بتحديث الملف فورًا عبر الأمر: `pip freeze > requirements.txt`.

------------------------------------------------------------------------------------------------------------------------------
------------------------------------------------------------------------------------------------------------------------------


# Developer Guide for Employee Leave Management System

## Introduction

This guide is intended for developers who want to understand the architecture of the "Employee Leave Management System," contribute to its development, or modify it. The project is a desktop application developed using Python and PyQt6, aiming to provide a comprehensive and standalone solution for managing employees and their leaves.

## Project Structure

The project consists of a set of organized files and folders to ensure ease of maintenance and development:

- **`main.py`**: The main entry point of the application. It's responsible for initializing the GUI, loading styles and fonts, and launching the main window.
- **`database.py`**: Contains the `DatabaseManager` class, which handles all database operations (SQLite), including table creation, queries, insertions, and updates.
- **`widgets.py`**: Includes the main widgets for each section of the application, such as the Dashboard, Employee Management, and Leave Management.
- **`dialogs.py`**: Contains all pop-up dialogs used to gather user input, such as adding an employee, adding a leave, and logging in.
- **`report_generator.py`**: Responsible for generating reports in PDF format (using WeasyPrint) and exporting data to Excel (using Pandas).
- **`config.py`**: A central file for storing constants, such as file paths (icons, fonts), font names, and other settings.
- **`style.qss`**: A Qt StyleSheet file (similar to CSS) that defines the entire visual theme of the application.
- **`requirements.txt`**: A list of all external libraries the project depends on.
- **`assets/`**: A folder containing all static resources:
    - `fonts/`: Arabic font files used in the interface.
    - `Icons/`: Icons used in buttons and windows.
    - `Images/`: Images like logos and watermarks.

## Installation & Run

1.  **Clone the Repository (Optional):**
    ```bash
    git clone <repository-url>
    cd EmployeeLeaveManagement
    ```
2.  **Install Dependencies:**
    Ensure you have Python installed, then run the following command in the project's root directory:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Run the Application:**
    ```bash
    python main.py
    ```

## How to Contribute or Modify

To modify the code or add a new feature, follow these general steps:

**Example: Adding a "Nationality" field for an employee:**

1.  **Modify the Database:**
    - In `database.py`, modify the `employees` table in the `create_tables` function to add a `nationality TEXT` field.
    - Update the `add_employee` and `update_employee` functions to include the new field.

2.  **Modify the User Interface:**
    - In `dialogs.py`, within the `AddEmployeeDialog` class, add a new `QLineEdit` for entering the nationality.
    - Update the `get_data` function in the same class to collect data from the new field.

3.  **Display the Data:**
    - In `widgets.py`, within `EmployeeManagementWidget`, update `setup_model` to add a "Nationality" column to the employee display table.

## Best Practices

- **Separation of Concerns:** Keep database logic in `database.py` and UI logic in `widgets.py` and `dialogs.py`.
- **Use `config.py`:** Do not hard-code file paths or static values directly in the code. Always use the `config.py` file for easy modification.
- **Comments and Documentation:** Add clear comments for complex code and be sure to update this guide when making significant changes.
- **Update `requirements.txt`:** When adding a new library, update the file immediately using the command: `pip freeze > requirements.txt`.
