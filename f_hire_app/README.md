# F-HIRE Mobile App (Flutter)

Native Android & iOS Flutter application connected to the F-HIRE Django REST Framework + JWT backend.

## Included Features
- **Authentication & RBAC:** Student self-registration (with PDF resume upload), JWT login/refresh, password change, and automatic routing to **Student**, **Placement Admin**, or **College Management** portals.
- **Glassmorphism & Dark/Light Mode:** Animated floating translucent glass shapes (`GlassBackground` + `GlassCard`) and persistent Dark/Light theme toggle.
- **Student Module:** Dashboard KPIs, ongoing/all drives with `"Eligible"`, `"Applied"`, `"Ineligible (Criteria)"`, and `"Blocked (Placement Policy)"` badges, 1-click apply (`Dream > Core > Mass` & 2-offer cap), application tracker with offer letter PDF download, off-campus tracker CRUD, profile & resume editor, and placement policy view.
- **Placement Admin Module:** Interactive `fl_chart` analytics + Branch/Course tables, Company Drive CRUD (`B.Tech`, `M.Tech`, `BCA`, `MCA`, `BBA`, `MBA`, `B.Sc`, `B.Com` & 15 branches), filterable student directory with CSV export/share, application status & offer letter upload, and off-campus management.
- **College Management Module:** Read-only oversight across analytics, drives, student directory, off-campus placed records, and placement policy.

---

## Setup & Run (Requires Flutter SDK)

1. **Start the Django backend** (from `college_placement_system/`):
   ```powershell
   .\venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
   ```
2. **Generate native platform folders & fetch dependencies** (inside `f_hire_app/`):
   ```powershell
   cd f_hire_app
   flutter create .
   flutter pub get
   flutter run
   ```
3. **Connecting to the Backend:**
   - **Android Emulator:** Uses `http://10.0.2.2:8000` by default.
   - **Physical Phone (same Wi-Fi):** Tap the server icon (top-left on the Login screen) and enter your PC's LAN IP (e.g. `http://192.168.1.25:8000`) or your deployed Render/PythonAnywhere HTTPS URL.
4. **Build Release APK:**
   ```powershell
   flutter build apk --release
   ```
