<div align="center">

<img src="bayyinah/main/static/images/favicon.svg" alt="BAYYINAH shield logo" width="84">

# BAYYINAH | بيّــــــنة

**More than checking a fact. BAYYINAH is a safe future.**

Verify a customer's identity, vehicle ownership and documents before closing a deal.

![Python](https://img.shields.io/badge/Python-3.13%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-105%20passing-047857)
![Languages](https://img.shields.io/badge/interface-Arabic%20%7C%20English-047857)

[Features](#features) · [Screenshots](#screenshots) · [How it works](#how-it-works) · [Setup](#setup) · [Demo accounts](#demo-accounts) · [YAQEEN API](#yaqeen-api) · [Tests](#tests) · [Team](#team)

</div>

![BAYYINAH home page](docs/screenshots/home.png)

BAYYINAH is a SaaS platform that helps car dealers, rental companies and insurers verify a customer's identity, vehicle ownership and documents before closing a deal. Each organization works in its own private space, and every verification is saved as a report the team can find later.

> [!NOTE]
> This is a training project. The names in YAQEEN are our classmates' names; every ID number, date, vehicle and document is made up.

## The problem

Organizations often verify customers by looking at photos of their documents. Records get lost, nobody knows who checked what, and an expired document or a vehicle the customer doesn't own can slip through.

BAYYINAH lets an employee enter the customer's data, checks it against the reference registry, and saves a clear report in the organization's history.

## Two projects, one platform

The project is made of two independent Django projects that talk over HTTP only:

| Project | Port | Role |
|---|---|---|
| `bayyinah/` | 8000 | The platform: accounts, organizations, verifications, dashboard |
| `yaqeen/` | 8001 | A read-only mock registry that answers verification requests in JSON, with its own admin portal |

```mermaid
flowchart TB
    U["Employees, managers and platform admin"] -->|web pages| B["BAYYINAH<br/>Django, port 8000"]
    A["YAQEEN admin"] -->|portal| Y["YAQEEN API<br/>Django, port 8001"]
    B <-->|"JSON over HTTP<br/>X-API-KEY"| Y
    B -->|sign-in code| R["Resend email"]
    B --- DB1[("SQLite<br/>BAYYINAH")]
    Y --- DB2[("SQLite<br/>YAQEEN")]
```

The two databases have no direct link. Each project has its own accounts, session and CSRF cookies.

## Features

### Verification

- Identity, vehicle and document verification against the YAQEEN registry.
- Bilingual document type dropdown with four supported document categories.
- Five inquiry statuses: Draft, Verified, Needs Review (expires within 30 days), Failed and Unavailable.
- Drafts can be edited or deleted. A failed connection keeps the data so the employee can retry.
- Re-verification creates a new inquiry linked to the previous one, so the history is kept.
- Inquiry history with search by reference number, filters, sorting and pagination.
- Dashboard with counts, "Needs your attention", latest inquiries and team activity for managers. Its cards open the history already filtered by status.

### Organizations and roles

- Organization sign up: the organization, with its region and city, and its manager account are created together in one transaction.
- Employee management: managers add employees with a temporary password, and can deactivate or reactivate them.
- Organization detail changes (name, type, email, region and city) wait for the platform admin's approval before they apply.
- Activity log of everything the team did.
- Platform dashboard for the admin: totals, every organization with its employees, verifications and last activity, and each organization's activity log.
- Organization data isolation: users only see their own organization's records, even when opening a URL directly.

### Security

- Two-step login with a six-digit email verification code using Resend.
- OTP expiration after five minutes, hashed code storage, limited verification attempts and resend protection.
- Local OTP demonstration mode when no Resend API key is configured and DEBUG is enabled.
- Sign-in protection against repeated incorrect passwords.
- API key authentication and strict input validation for YAQEEN.
- Reliable handling of API errors, invalid responses and service interruptions.
- Independent session and CSRF cookies for BAYYINAH and YAQEEN.

### Accounts

- Users can change their password from their profile, so employees can replace the temporary one.
- Every password field has a button to show or hide what was typed.
- Profile photos for managers and employees, shown in the account menu, the employees list and the activity log. Before saving, users drag and zoom the photo to place their face inside the circle.

### Interface

- Arabic and English interface with a language button, including a right-to-left layout for Arabic.
- Light and dark mode that stays the same across pages.
- Responsive layout for phones, tablets and desktops.
- Animated welcome page with a Riyadh scene that turns from day to night with the theme, made with SVG and CSS only.
- Animated team page introducing the project developers.
- Arabic and English heading typography with a unified visual identity.
- Smooth page transitions, animated toast notifications with automatic dismissal, an animated footer, and icon-based language and theme controls.

### YAQEEN portal

- Independent YAQEEN administration portal restricted to superusers.
- YAQEEN dashboard with registry statistics, API request counts and average response duration.
- API request logs with search, status filters and pagination.
- Read-only access to citizen, vehicle and document records.

## Screenshots

| Dashboard | Verification report |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Verification report](docs/screenshots/report.png) |

| Arabic interface | Platform dashboard |
|---|---|
| ![Dashboard in Arabic](docs/screenshots/arabic.png) | ![Platform dashboard](docs/screenshots/platform.png) |

| Welcome page in Arabic, dark mode | On a phone, dark mode |
|---|---|
| ![Welcome page in Arabic in dark mode](docs/screenshots/home-ar-dark.png) | <img src="docs/screenshots/mobile-dark.png" alt="Inquiry history on a phone in dark mode" width="260"> |

## How it works

### A verification

```mermaid
sequenceDiagram
    actor E as Employee
    participant B as BAYYINAH
    participant Y as YAQEEN API
    E->>B: Customer data (ID, birth date, vehicle or document)
    B->>Y: POST /api/v1/... with X-API-KEY
    Y-->>B: Match result and expiry dates
    B->>B: Decide the status
    B-->>E: Report saved in the organization's history
```

| Status | When |
|---|---|
| ✅ Verified | The data matches and nothing expires within 30 days |
| 🟡 Needs Review | The data matches, but something expires within 30 days |
| ❌ Failed | The data doesn't match, or something has expired |
| ⚠️ Unavailable | YAQEEN didn't answer. The data is kept for a retry |
| 📝 Draft | Saved without verifying |

### Signing in

```mermaid
sequenceDiagram
    actor U as User
    participant B as BAYYINAH
    participant R as Resend
    U->>B: Username and password
    B->>B: Check the password
    B->>R: Send a six-digit code
    R-->>U: Email with the code
    U->>B: Enter the code
    B-->>U: Signed in
```

- The code works once, expires after five minutes and is stored hashed.
- Five wrong codes end the attempt. A new code can be requested after 60 seconds, up to five times an hour.
- After five wrong passwords for the same username, sign-in locks for 15 minutes.
- In local demo mode, the code is printed in the BAYYINAH server terminal instead of being emailed.

## Project documents

| Document | What's inside |
|---|---|
| [User stories](docs/user_stories.md) | Two personas and 27 user stories with acceptance criteria |
| [UML](docs/uml.md) | The models of both projects and their relationships |
| [Wireframes](docs/wireframes.md) | Low-fidelity layout of every BAYYINAH page |

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python, Django 6.1 |
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons, Cropper.js |
| Data | SQLite, Pillow |
| Integration | requests, Resend API, python-dotenv |

## Setup

### 1. Clone and create a virtual environment

```bash
git clone <repository-url>
cd UNIT-PROJECT-3-4-
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
```

On macOS or Linux, activate with `source venv/bin/activate`.

### 2. Create the environment files

```bash
cp bayyinah/.env.example bayyinah/.env
cp yaqeen/.env.example yaqeen/.env
```

Set the same `YAQEEN_API_KEY` in both files, and a new `SECRET_KEY` in each one.

<details>
<summary><b>Email verification settings</b></summary>

Add these variables to `bayyinah/.env`:

```env
RESEND_API_KEY=
RESEND_FROM_EMAIL=onboarding@resend.dev
```

To send real verification emails, provide a valid Resend API key and an authorized sender address.

For local demonstrations, leave `RESEND_API_KEY` empty and set `DEBUG=True`. The verification code will appear in the BAYYINAH server terminal instead of being sent by email.

</details>

> [!WARNING]
> The demonstration mode must never be used on a public or production server. Never commit real API keys or `.env` files.

### 3. Set up YAQEEN

```bash
cd yaqeen
python manage.py migrate
python manage.py loaddata registry_data
python manage.py createsuperuser
cd ..
```

### 4. Set up BAYYINAH

```bash
cd bayyinah
python manage.py migrate
python manage.py setup_roles
python manage.py createsuperuser
cd ..
```

`setup_roles` creates the Managers and Employees groups with their permissions. Run it again after any new migration that adds models.

> [!IMPORTANT]
> Enter an email for the BAYYINAH superuser. The sign-in code is sent to it, so an account without an email can't sign in.

### 5. Run both servers (two terminals)

```bash
cd yaqeen
python manage.py runserver 8001
```

```bash
cd bayyinah
python manage.py runserver
```

| Open | Address |
|---|---|
| BAYYINAH platform | http://127.0.0.1:8000/ |
| YAQEEN administration portal | http://127.0.0.1:8001/ |
| YAQEEN Django Admin | http://127.0.0.1:8001/admin/ |

The two projects have independent databases and administrator accounts.

### 6. Load the demo data (optional)

With both servers running, in a third terminal:

```bash
cd bayyinah
python manage.py seed_demo
```

It creates two organizations with their managers and employees, runs real verifications through YAQEEN, and adds one pending change request. It asks for one password for every demo account. If your terminal can't hide typing, pass it with `--password`. Run it with `--reset` to delete the demo data and create it again.

## Demo accounts

`seed_demo` (setup step 6) creates these accounts, all with the password you give it:

| Organization | Manager | Employees |
|---|---|---|
| Alnokhba Car Rental (Riyadh) | `faisal` | `sara`, `khalid` |
| Aman Insurance (Jeddah) | `noura` | `omar` |

To create your own accounts instead:

1. Open **Register organization** and create an organization. This account becomes the organization's **manager**.
2. Sign in as the manager, open **Employees** and add an employee with a temporary password.
3. Sign in as the employee to try the employee view.
4. Repeat step 1 with a second organization to test that organizations can't see each other's records.
5. Sign in with the superuser from `createsuperuser` to review **Change requests** from organizations, or open **Django Admin** at `/admin/`.

Test data for verifications is shown on the **New verification** page under **Demo Data**.

## Roles and permissions

| Role | How they get it | What they can do |
|---|---|---|
| Platform admin | `createsuperuser` | See every organization and its activity log on the platform dashboard, approve or reject organization change requests, manage organizations, memberships and inquiries in Django Admin, and deactivate an organization |
| Manager | Registers the organization | Everything an employee can do, plus manage employees, request changes to the organization's details, see all the organization's inquiries and the activity log |
| Employee | Added by a manager | Run verifications, save and edit their own drafts, and see their own inquiries |

| Group | Permissions |
|---|---|
| Managers | `view/change_organization`, `view/add/change_membership`, `view_auditlog`, `view/add/change/delete_inquiry` |
| Employees | `view/add/change/delete_inquiry` |

Every view also checks the user's organization, so a record from another organization returns a 404 page.

## YAQEEN API

The `POST` endpoints need the `X-API-KEY` header. The health check is open.

| Method | Endpoint | Body |
|---|---|---|
| POST | `/api/v1/identity/verify/` | `national_id`, `date_of_birth` |
| POST | `/api/v1/vehicles/lookup/` | `national_id`, `date_of_birth`, and `sequence_number` or `plate_number` with `plate_letters` |
| POST | `/api/v1/documents/lookup/` | `document_number`, `document_type`, `holder_national_id` |
| GET | `/api/v1/health/` | |

Responses: `200` with the result, `400` for missing data, `401` for a wrong API key, and `404` when the record isn't found. A mismatch or an expired record is a result with `200`, not an error.

<details>
<summary><b>Example request and response</b></summary>

```bash
curl -X POST http://127.0.0.1:8001/api/v1/identity/verify/ \
  -H "Content-Type: application/json" \
  -H "X-API-KEY: <your key>" \
  -d '{"national_id": "1000000013", "date_of_birth": "2003-01-23"}'
```

```json
{
  "found": true,
  "match": true,
  "data": {
    "full_name": "م*** ا****** ا******",
    "nationality": "سعودي",
    "identity_expiry_date": "2030-10-15"
  }
}
```

With a wrong birth date the answer is `{"found": true, "match": false, "data": {}}`, and with a wrong key it is `401` with `{"error": "Unauthorized"}`.

</details>

## Translations

The language button saves the choice in a cookie named `lang`. On every request, `main/middleware.py` reads that cookie and `main/context_processors.py` hands the templates the matching texts as `t`, so a template writes `{{ t.inquiry_history }}`.

All texts are in `bayyinah/main/translate.py`, in an English and an Arabic dictionary with the same keys. To add a text, add its key to both dictionaries. Python code uses `text("key")`, and forms and models use `text_lazy("key")`.

## Tests

```bash
python bayyinah/manage.py test accounts organizations dashboard main inquiries
python yaqeen/manage.py test registry portal
```

Results from 18 Dec 2026, all passing:

| Project | App | Tests | What they cover |
|---|---|---|---|
| BAYYINAH | `accounts` | 24 | Sign up with region and city, sign in with an email code (code stored hashed, wrong and expired codes, attempt limit, resend wait, failed email, cancel), sign-in lock after 5 wrong passwords, sign out, profile and account menu, profile photos (upload, size and type checks, cropped photo, replace, remove), show password button, change password |
| BAYYINAH | `organizations` | 18 | Employees, settings, change requests and admin approval, activity log, the `seed_demo` command |
| BAYYINAH | `dashboard` | 8 | Manager dashboard, platform dashboard, organization logs, admin-only access, active link in the navigation |
| BAYYINAH | `main` | 8 | Home page, team page, language and theme switch, unsafe redirects, 404 page |
| BAYYINAH | `inquiries` | 18 | Verification logic, expiry validation, API errors, malformed responses and connection timeouts |
| YAQEEN | `registry` | 15 | Health check, identity, vehicle and document lookups, API key checks, invalid input, mismatches |
| YAQEEN | `portal` | 14 | Administrator authentication, access control, logout, dashboard statistics, API request logging, search, filtering, pagination, registry records, theme switching and unsafe redirect protection |
| **Total** | | **105** | |

Every page was also opened as a visitor, a manager, an employee and the platform admin, in both languages and both themes, with no server errors.

## Team

<table>
  <tr>
    <td align="center" width="50%">
      <img src="bayyinah/main/static/images/team/majeed.jpg" alt="Abdulmajeed Mohammed" width="110"><br>
      <b>Abdulmajeed Mohammed</b><br>
      Project leader<br>
      <a href="https://www.linkedin.com/in/abdulmajeed-mohammed1">LinkedIn</a>
    </td>
    <td align="center" width="50%">
      <img src="bayyinah/main/static/images/team/mohammed.jpg" alt="Mohammed Alnsafi" width="110"><br>
      <b>Mohammed Alnsafi</b><br>
      Developer<br>
      <a href="https://www.linkedin.com/in/mohammed-alnsafi-015b28453">LinkedIn</a>
    </td>
  </tr>
  <tr>
    <td valign="top">YAQEEN mock API, API security and input validation, integration service, inquiry and verification workflow, verification result evaluation, error handling, email OTP authentication using Resend, YAQEEN administration portal, API request logging, automated testing, typography and visual identity improvements, navigation, animated footer and toast notifications.</td>
    <td valign="top">Accounts (organization sign up, sign in, profile and profile photos), organizations and employees, roles and permissions, dashboard, inquiry history, activity log, platform admin dashboard and change approval, Arabic translation, welcome page, shared layout, design system and light/dark theme, demo data command, tests.</td>
  </tr>
</table>

## Credits

- Arabic heading font: The Year of Handicrafts, from the Saudi Ministry of Culture.
- Readex Pro, IBM Plex Sans and IBM Plex Sans Arabic from Google Fonts.
- Bootstrap and Bootstrap Icons.
- Cropper.js for cropping profile photos, licensed under the MIT License.
- English heading font: Libre Baskerville, licensed under the SIL Open Font License 1.1.

## Known limitations

- YAQEEN holds 93 made-up records (30 citizens, 30 vehicles and 33 documents) and is read-only.
- Document verification checks the registry record only. It doesn't read or check document images.
- There is no password reset by email. A user who forgets their password needs the platform admin to set a new one.
- The project runs on SQLite and the Django development server only. Profile photos are served by Django only while `DEBUG` is on.
- Real email verification requires a configured Resend account and authorized sender.
- Console-based OTP delivery is available only for local development when DEBUG is enabled and no Resend API key is configured.
