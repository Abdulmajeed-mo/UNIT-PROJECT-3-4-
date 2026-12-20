# BAYYINAH Wireframes

Low-fidelity wireframes for every page in BAYYINAH. No colors or styling: each page shows its name, who can open it, and the elements on it.

## Shared Layout

Every page extends `base.html`.

```
+----------------------------------------------------------------+
| BAYYINAH        [nav links by role]          [Light/Dark] [User]|
+----------------------------------------------------------------+
| [messages: success / error / warning]                          |
|                                                                |
|                        PAGE CONTENT                            |
|                                                                |
+----------------------------------------------------------------+
| BAYYINAH - Training project, all data is synthetic             |
+----------------------------------------------------------------+
```

| Visitor | Nav links |
|---|---|
| Guest | Home, Sign in, Register organization |
| Employee | Dashboard, New verification, History, Profile, Log out |
| Manager | Dashboard, New verification, History, Employees, Activity, Settings, Profile, Log out |

On phones the nav links collapse into a menu button, and tables become stacked cards.

---

## 1. Home

Who: everyone

```
+----------------------------------------------------------------+
| NAVBAR                                                         |
+----------------------------------------------------------------+
|  Trust before every transaction                                |
|  Verify identity, vehicle ownership and documents in seconds.  |
|  [Register your organization]   [Sign in]                      |
+----------------------------------------------------------------+
|  SERVICES                                                      |
|  +----------------+ +----------------+ +----------------+      |
|  | Identity       | | Vehicle        | | Document       |      |
|  | short text     | | short text     | | short text     |      |
|  +----------------+ +----------------+ +----------------+      |
+----------------------------------------------------------------+
|  HOW IT WORKS                                                  |
|  1 Enter customer data  2 We check the registry  3 Get report  |
+----------------------------------------------------------------+
|  ABOUT BAYYINAH: one paragraph                                 |
+----------------------------------------------------------------+
| FOOTER                                                         |
+----------------------------------------------------------------+
```

## 2. Register Organization

Who: guests

```
+----------------------------------------------------------------+
|  Register your organization                                    |
|                                                                |
|  ORGANIZATION                                                  |
|  Organization name     [______________________]                |
|  Organization type     [Car Dealer        v]                   |
|  Organization email    [______________________]                |
|                                                                |
|  MANAGER ACCOUNT                                               |
|  First name [__________]   Last name [__________]              |
|  Username              [______________________]                |
|  Email                 [______________________]                |
|  Password              [______________________]                |
|  Confirm password      [______________________]                |
|                                                                |
|  [Create organization]                                         |
|  Already registered? Sign in                                   |
+----------------------------------------------------------------+
```

Errors show under each field, and valid values stay filled in.

## 3. Sign In

Who: guests

```
+----------------------------------------------------------------+
|  Sign in                                                       |
|  [error: Too many wrong attempts. Try again in 15 minutes.]    |
|  Username   [______________________]                           |
|  Password   [______________________] [eye]                     |
|  [Sign in]                                                     |
|  New organization? Register                                    |
+----------------------------------------------------------------+
```

A correct password doesn't sign the user in yet. BAYYINAH sends a six-digit code to the account's email and opens this window over the page:

```
+--------------------------------------------+
|                                        [x] |
|              [envelope icon]               |
|          Verification code sent            |
|  Check your email to complete signing in.  |
|               n***@noor.test               |
|  [Continue]                                |
+--------------------------------------------+
```

Behind the window, the card shows the same message with [Continue verification] and [Cancel] in place of the form.

- [eye] shows or hides the password.
- After 5 wrong passwords for the same username, sign-in locks for 15 minutes.
- An account without an email can't get a code: "No email address is associated with this account."
- On a local machine with no Resend key and `DEBUG` on, the code is printed in the BAYYINAH terminal instead of being emailed.

## 4. Verify Sign-in Code

Who: a guest who entered a correct password

```
+----------------------------------------------------------------+
|                        [shield icon]                           |
|                     Verification code                          |
|              Enter the 6-digit verification code.              |
|                       n***@noor.test                           |
|  [error message]                                               |
|  Verification code   [ 0 0 0 0 0 0 ]                           |
|                The code expires in 5 minutes.                  |
|  [Verify]                                                      |
|            Didn't receive the code? Resend code                |
|                          [Cancel]                              |
+----------------------------------------------------------------+
```

| Case | Message |
|---|---|
| Wrong code | The verification code is incorrect. |
| Code older than 5 minutes | The code has expired. Request a new code. |
| 5 wrong codes | You have exceeded the allowed verification attempts. |
| Resend within 60 seconds | Wait 60 seconds before requesting another code. |
| More than 5 codes in an hour | You have reached the sending limit. Try again later. |

A correct code signs the user in and opens `next`, or the dashboard. [Cancel] returns to Sign In.

## 5. Dashboard

Who: manager and employee

```
+----------------------------------------------------------------+
|  Welcome, Sara - Al Noor Motors          [New verification]    |
+----------------------------------------------------------------+
|  +--------+ +--------+ +--------+ +--------+ +--------+        |
|  | Total  | |Verified| | Review | | Failed | | Drafts |        |
|  |  42    | |  30    | |   5    | |   4    | |   3    |        |
|  +--------+ +--------+ +--------+ +--------+ +--------+        |
+----------------------------------------------------------------+
|  NEEDS YOUR ATTENTION                                          |
|  BYN-000041  Vehicle   Draft         [Open]                    |
|  BYN-000039  Identity  Unavailable   [Retry]                   |
|  BYN-000035  Document  Review        [Open]                    |
|  (empty: "Nothing needs your attention")                       |
+----------------------------------------------------------------+
|  LATEST INQUIRIES                          [See all history]   |
|  Ref | Type | Status | By | Date        (last 5)               |
+----------------------------------------------------------------+
|  TEAM ACTIVITY (manager only)                                  |
|  Employee | Inquiries | Verified | Failed                      |
+----------------------------------------------------------------+
```

First use: "Add your first employee or start your first verification."

## 6. New Verification

Who: manager and employee

```
+----------------------------------------------------------------+
|  New verification                                              |
|  +----------------+ +----------------+ +----------------+      |
|  | Identity   (*) | | Vehicle        | | Document       |      |
|  +----------------+ +----------------+ +----------------+      |
|  (each card is a link: ?type=identity | vehicle | document)    |
+----------------------------------------------------------------+
|  National ID     [__________]                                  |
|  Date of birth   [YYYY-MM-DD] [calendar]                       |
|  Vehicle only:   Find the vehicle by [Sequence number] [Plate] |
|                  Sequence number [_______]                     |
|                  or Plate number [____] Letters [___]          |
|  Document only:  Document number [_______] Type [_______ v]    |
|                                                                |
|  [Verify now]   [Save as draft]                                |
+----------------------------------------------------------------+
|  > Test data (click to open)                                   |
|    sample IDs, plates and document numbers from YAQEEN         |
+----------------------------------------------------------------+
```

## 7. Inquiry Report

Who: the inquiry's creator and the manager

```
+----------------------------------------------------------------+
|  BYN-000123 - Vehicle verification        Sara - 13 Dec 2026   |
+----------------------------------------------------------------+
|  [ icon ]  VERIFIED / NEEDS REVIEW / FAILED / UNAVAILABLE      |
|  one-line message explaining the result                        |
+----------------------------------------------------------------+
|  CHECKS                                                        |
|  Identity match         Yes / No                               |
|  Ownership match        Yes / No                               |
|  Registration expiry    2027-03-01  (78 days left)             |
|  Inspection expiry      2026-12-30  (17 days left)  ! review   |
+----------------------------------------------------------------+
|  DETAILS                                                       |
|  National ID 1******234 | Make | Model | Year | Color | Plate  |
+----------------------------------------------------------------+
|  Re-verification of BYN-000098 (link)                          |
|  [Re-verify]  or for drafts/unavailable: [Edit] [Delete]       |
|  [Retry] (unavailable only)          [Back to history]         |
+----------------------------------------------------------------+
```

## 8. Edit Draft

Who: the draft's creator

Same form as New Verification, filled with the draft's data.

```
+----------------------------------------------------------------+
|  Edit draft BYN-000041                                         |
|  [same fields, pre-filled]                                     |
|  [Verify now]   [Save changes]   [Cancel]                      |
+----------------------------------------------------------------+
```

## 9. Delete Draft

Who: the draft's creator

```
+----------------------------------------------------------------+
|  Delete draft BYN-000041?                                      |
|  Vehicle - National ID 1******234 - saved 13 Dec 2026          |
|  This cannot be undone.                                        |
|  [Delete draft]   [Cancel]                                     |
+----------------------------------------------------------------+
```

## 10. Inquiry History

Who: manager (whole organization) and employee (own inquiries)

```
+----------------------------------------------------------------+
|  Inquiry history                                               |
|  Search ref [__________]  Type [All v]  Status [All v]         |
|  From [__/__/____] To [__/__/____]  Employee [All v] (manager) |
|  Sort [Newest first v]                       [Apply] [Clear]   |
+----------------------------------------------------------------+
|  Ref        | Type     | Status    | By    | Date              |
|  BYN-000123 | Vehicle  | Verified  | Sara  | 13 Dec 2026       |
|  ...                                                           |
|  (empty: "No inquiries match these filters" [Clear filters])   |
+----------------------------------------------------------------+
|  [< Previous]   Page 2 of 5   [Next >]                         |
+----------------------------------------------------------------+
```

## 11. Employees

Who: manager

```
+----------------------------------------------------------------+
|  Employees                                    [Add employee]   |
+----------------------------------------------------------------+
|  Name        | Username | Role     | Status   | Action         |
|  Sara Ahmed  | sara     | Employee | Active   | [Deactivate]   |
|  Omar Ali    | omar     | Employee | Inactive | [Activate]     |
|  (empty: "No employees yet" [Add employee])                    |
+----------------------------------------------------------------+
```

## 12. Add Employee

Who: manager

```
+----------------------------------------------------------------+
|  Add employee                                                  |
|  First name [__________]   Last name [__________]              |
|  Username          [______________________]                    |
|  Email             [______________________]                    |
|  Temporary password[______________________]                    |
|  [Add employee]   [Cancel]                                     |
+----------------------------------------------------------------+
```

## 13. Organization Settings

Who: manager

```
+----------------------------------------------------------------+
|  Organization settings                                         |
|  Organization name [______________________]                    |
|  Organization type [Car Dealer        v]                       |
|  Organization email[______________________]                    |
|  [Save changes]                                                |
+----------------------------------------------------------------+
```

## 14. Activity Log

Who: manager

```
+----------------------------------------------------------------+
|  Activity log                                                  |
|  Action [All v]   Employee [All v]               [Apply]       |
+----------------------------------------------------------------+
|  13 Dec 2026 21:10  Sara  Ran a verification   BYN-000123      |
|  13 Dec 2026 20:55  You   Added an employee                    |
|  ...                                                           |
+----------------------------------------------------------------+
|  [< Previous]   Page 1 of 3   [Next >]                         |
+----------------------------------------------------------------+
```

## 15. Profile and Edit Profile

Who: every signed-in user (own profile only)

```
+----------------------------------------------------------------+
|  Sara Ahmed                                                    |
|  @sara - sara@example.com                                      |
|  Al Noor Motors - Employee                                     |
|  [Edit profile]                                                |
+----------------------------------------------------------------+

+----------------------------------------------------------------+
|  Edit profile                                                  |
|  First name [__________]   Last name [__________]              |
|  Email      [______________________]                           |
|  [Save changes]   [Back to profile]                            |
+----------------------------------------------------------------+
```

## 16. Page Not Found and Access Denied

Who: everyone

```
+----------------------------------------------------------------+
|  404 - Page not found              403 - Access denied         |
|  The page does not exist or        You don't have permission   |
|  you can't open it.                to open this page.          |
|  [Back to dashboard]               [Back to dashboard]         |
+----------------------------------------------------------------+
```
