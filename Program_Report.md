
# تقرير فني: نظام إدارة إجازات الموظفين

## 1. مقدمة

هذا التقرير يقدم نظرة فنية شاملة على "نظام إدارة إجازات الموظفين". الهدف من المشروع هو تطوير تطبيق مكتبي مستقل، آمن، وسهل الاستخدام لإدارة بيانات الموظفين، وتتبع الإجازات، وحساب الأرصدة، وإنشاء التقارير اللازمة. تم تصميم النظام ليعمل محليًا لضمان أقصى درجات الخصوصية وأمان البيانات.

## 2. المكونات الأساسية (Modules)

تم تقسيم المشروع إلى وحدات منطقية لتسهيل التطوير والصيانة:

- **الوحدة الرئيسية (`main.py`):** تعمل كنقطة انطلاق للتطبيق. مسؤولة عن تهيئة البيئة، تحميل الإعدادات، إدارة نافذة تسجيل الدخول، وإطلاق الواجهة الرئيسية بعد التحقق من الصلاحيات.
- **وحدة قاعدة البيانات (`database.py`):** هي طبقة الوصول إلى البيانات (Data Access Layer). تستخدم مكتبة `sqlite3` لإدارة جميع التفاعلات مع قاعدة البيانات المحلية. تشمل إنشاء الجداول، وإدارة الاتصال، وتنفيذ جميع استعلامات CRUD (Create, Read, Update, Delete).
- **وحدات الواجهة الرسومية (`widgets.py`, `dialogs.py`):** تشكل طبقة العرض (Presentation Layer). تم تطويرها باستخدام `PyQt6`. `widgets.py` يحتوي على المكونات الرئيسية التي تظهر في الواجهة الدائمة، بينما `dialogs.py` يحتوي على النوافذ المنبثقة المؤقتة التي تتفاعل مع المستخدم.
- **محرك التقارير (`report_generator.py`):** وحدة متخصصة مسؤولة عن تحويل البيانات من قاعدة البيانات إلى تنسيقات قابلة للقراءة. تستخدم `WeasyPrint` لإنشاء تقارير PDF احترافية و `Pandas` لتصدير البيانات إلى ملفات Excel.

## 3. تصميم قاعدة البيانات (Database Design)

تم اختيار SQLite كنظام لإدارة قاعدة البيانات نظرًا لطبيعته الخفيفة والمدمجة، مما يجعله مثاليًا للتطبيقات المكتبية المستقلة. تتكون قاعدة البيانات من الجداول الرئيسية التالية:

- **`employees`**: يخزن البيانات الشخصية للموظفين (الرقم الوظيفي، الاسم، تاريخ الميلاد، إلخ).
- **`employment_history`**: يسجل التاريخ الوظيفي لكل موظف، بما في ذلك القسم، المنصب، وتاريخ البدء والانتهاء لكل وظيفة.
- **`leaves`**: يخزن جميع سجلات الإجازات المأخوذة من قبل الموظفين.
- **`leave_types`**: جدول مرجعي لأنواع الإجازات المتاحة (سنوية، مرضية، إلخ) وخصائصها.
- **`balance_adjustments`**: لتسجيل أي تعديلات يدوية على رصيد إجازات الموظف.
- **`users`**: لإدارة مستخدمي النظام وصلاحياتهم (admin, user).

تم استخدام علاقات المفاتيح الخارجية (Foreign Keys) لضمان تكامل البيانات (Data Integrity) بين الجداول.

## 4. واجهة المستخدم (UI)

تم بناء واجهة المستخدم باستخدام مكتبة `PyQt6`، والتي توفر مجموعة غنية من الأدوات لإنشاء واجهات مستخدم تفاعلية. تم التركيز على تجربة المستخدم (UX) من خلال:

- **تصميم باللغة العربية:** الواجهة مصممة بالكامل لدعم اللغة العربية والتخطيط من اليمين إلى اليسار (RTL).
- **تصميم مرئي موحد:** تم استخدام ملف `style.qss` (مشابه لـ CSS) لتطبيق هوية بصرية متناسقة عبر جميع مكونات التطبيق.
- **سهولة الوصول:** تم تصميم الواجهات لتكون بديهية وسهلة الفهم للمستخدمين غير التقنيين.

## 5. الأداء والأمن

- **الأداء:** أداء التطبيق فعال للاستخدام في الشركات الصغيرة والمتوسطة. استخدام قاعدة بيانات SQLite محلية يضمن سرعة استجابة عالية للاستعلامات.
- **الأمن:**
    - **تشفير كلمات المرور:** يتم تشفير كلمات مرور المستخدمين باستخدام مكتبة `bcrypt` قبل تخزينها في قاعدة البيانات.
    - **خصوصية البيانات:** نظرًا لأن التطبيق يعمل محليًا، فإن جميع البيانات تظل على جهاز المستخدم ولا يتم نقلها عبر الإنترنت، مما يمنع مخاطر الوصول غير المصرح به.

## 6. خطط التحسين المستقبلية

- **المزامنة السحابية (Cloud Sync):** إضافة خيار لمزامنة قاعدة البيانات مع خدمة سحابية للسماح بالوصول من أجهزة متعددة.
- **تنبيهات متقدمة:** إرسال تنبيهات عبر البريد الإلكتروني للمديرين والموظفين بشأن الإجازات القادمة.
- **تطبيق ويب مصاحب:** تطوير واجهة ويب للقراءة فقط تتيح للمديرين عرض التقارير والإحصائيات من أي مكان.

---------------------------------------------------------------------------------------------------------------------------------
--------------------------------------------------------------------------------------------------------------------------------- 


# Technical Report: Employee Leave Management System

## 1. Introduction

This report provides a comprehensive technical overview of the "Employee Leave Management System." The project's objective is to develop a standalone, secure, and user-friendly desktop application for managing employee data, tracking leaves, calculating balances, and generating necessary reports. The system is designed to run locally to ensure maximum data privacy and security.

## 2. Core Modules

The project is divided into logical modules to facilitate development and maintenance:

- **Main Module (`main.py`):** Serves as the application's entry point. It is responsible for initializing the environment, loading settings, managing the login window, and launching the main interface after verifying credentials.
- **Database Module (`database.py`):** This is the Data Access Layer. It uses the `sqlite3` library to manage all interactions with the local database. This includes table creation, connection management, and executing all CRUD (Create, Read, Update, Delete) queries.
- **GUI Modules (`widgets.py`, `dialogs.py`):** These form the Presentation Layer. Developed using `PyQt6`, `widgets.py` contains the main components that appear in the permanent interface, while `dialogs.py` contains temporary pop-up windows that interact with the user.
- **Reporting Engine (`report_generator.py`):** A specialized module responsible for transforming data from the database into human-readable formats. It uses `WeasyPrint` to create professional PDF reports and `Pandas` to export data to Excel files.

## 3. Database Design

SQLite was chosen as the database management system due to its lightweight and embedded nature, making it ideal for standalone desktop applications. The database consists of the following main tables:

- **`employees`**: Stores employees' personal data (registration number, name, date of birth, etc.).
- **`employment_history`**: Records the job history of each employee, including department, position, and the start/end date for each role.
- **`leaves`**: Stores all leave records taken by employees.
- **`leave_types`**: A reference table for available leave types (annual, sick, etc.) and their properties.
- **`balance_adjustments`**: For recording any manual adjustments to an employee's leave balance.
- **`users`**: To manage system users and their roles (admin, user).

Foreign key relationships are used to ensure data integrity between the tables.

## 4. User Interface (UI)

The user interface was built using the `PyQt6` library, which provides a rich set of tools for creating interactive user interfaces. The focus was on user experience (UX) through:

- **Arabic-First Design:** The interface is fully designed to support the Arabic language and Right-to-Left (RTL) layout.
- **Unified Visual Design:** A `style.qss` file (similar to CSS) was used to apply a consistent visual identity across all application components.
- **Accessibility:** The interfaces are designed to be intuitive and easy to understand for non-technical users.

## 5. Performance and Security

- **Performance:** The application's performance is efficient for use in small to medium-sized enterprises. The use of a local SQLite database ensures a high response speed for queries.
- **Security:**
    - **Password Encryption:** User passwords are encrypted using the `bcrypt` library before being stored in the database.
    - **Data Privacy:** Since the application runs locally, all data remains on the user's machine and is not transmitted over the internet, preventing risks of unauthorized access.

## 6. Future Improvement Plans

- **Cloud Sync:** Add an option to synchronize the database with a cloud service to allow access from multiple devices.
- **Advanced Notifications:** Send email notifications to managers and employees about upcoming leaves.
- **Companion Web App:** Develop a read-only web interface that allows managers to view reports and statistics from anywhere.
