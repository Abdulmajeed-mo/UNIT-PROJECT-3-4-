# BAYYINAH User Stories

The people who use BAYYINAH and YAQEEN, and what each of them needs. Every story below is done in the current version.

## How to read this file

- **Story:** As a *role*, I want *something*, so that *a benefit*.
- **Acceptance criteria:** what must be true for the story to count as done.
- **Priority:** Must, Should or Could. Must stories are the core of the project.

## Personas

### The user: Sara, verification employee

| | |
|---|---|
| Works at | Alnokhba Car Rental |
| Role in BAYYINAH | Employee. Her manager, Faisal, has the same tools plus team management |
| Goal | Check a customer's identity, vehicle or document in under a minute before handing over a car |
| Today's problem | Photos of documents on her phone, no record of who checked what, and expired documents slip through |
| Needs | A short form, a clear result, a report she can find later, and an Arabic interface |

> "I need to know in seconds whether I can hand over the car."

### The admin: Reem, platform admin

| | |
|---|---|
| Works at | The BAYYINAH platform team |
| Role | Platform admin in BAYYINAH and admin of the YAQEEN portal |
| Goal | Keep organizations trustworthy and make sure the registry service is healthy |
| Today's problem | Organizations could change their details without review, and there is no view of what each organization does or how the registry API performs |
| Needs | One dashboard for all organizations, an approval queue, activity logs, and API request logs with response times |

> "I want to see every organization's activity and approve changes before they go live."

## Roles

| Role | System | Persona |
|---|---|---|
| Employee | BAYYINAH | The user |
| Manager | BAYYINAH | The user, with team management |
| Platform admin | BAYYINAH | The admin |
| YAQEEN admin | YAQEEN portal | The admin |
| BAYYINAH server | YAQEEN API | Not a person: the system that calls the API |

## Summary

| ID | Story | Role | Priority |
|---|---|---|---|
| US-01 | Register an organization | Manager | Must |
| US-02 | Sign in with an email code | All users | Must |
| US-03 | Lock sign-in after wrong passwords | All users | Should |
| US-04 | Change the temporary password | Employee | Must |
| US-05 | Add a profile photo | All users | Could |
| US-06 | Choose language and theme | All users | Should |
| US-07 | Verify an identity | Employee | Must |
| US-08 | Verify a vehicle | Employee | Must |
| US-09 | Verify a document | Employee | Must |
| US-10 | Save a draft | Employee | Should |
| US-11 | Retry when YAQEEN is down | Employee | Must |
| US-12 | Re-verify an old inquiry | Employee | Should |
| US-13 | Search the history | Employee | Must |
| US-14 | Add employees | Manager | Must |
| US-15 | Deactivate an employee | Manager | Must |
| US-16 | See the manager dashboard | Manager | Must |
| US-17 | See the activity log | Manager | Should |
| US-18 | Request a change to organization details | Manager | Should |
| US-19 | Keep records private between organizations | Manager | Must |
| US-20 | See the platform dashboard | Platform admin | Must |
| US-21 | Approve or reject change requests | Platform admin | Must |
| US-22 | Open an organization's activity log | Platform admin | Should |
| US-23 | Deactivate an organization | Platform admin | Should |
| US-24 | See YAQEEN statistics | YAQEEN admin | Should |
| US-25 | Search API request logs | YAQEEN admin | Should |
| US-26 | Browse registry records read-only | YAQEEN admin | Could |
| US-27 | Accept only BAYYINAH's requests | BAYYINAH server | Must |

## The user

### Accounts and sign in

**US-01: Register an organization**
As a manager, I want to register my organization and my account in one step, so that my team can start verifying customers right away.
- The form asks for the organization's name, type, email, region and city, and my account details.
- The organization and my account are created together, or neither is.
- I become the manager of the new organization.

**US-02: Sign in with an email code**
As a user, I want to sign in with my password and a six-digit code sent to my email, so that nobody can enter my account with my password alone.
- The code works once and expires after five minutes.
- Five wrong codes end the attempt.
- A new code can be requested after 60 seconds, up to five times an hour.
- On a local machine with no Resend key and `DEBUG` on, the code appears in the server terminal.

**US-03: Lock sign-in after wrong passwords**
As a user, I want sign-in to lock after repeated wrong passwords, so that nobody can guess my password.
- After five wrong passwords for the same username, sign-in locks for 15 minutes.
- The message appears in Arabic and English.
- A correct password resets the count.

**US-04: Change the temporary password**
As an employee, I want to change the temporary password my manager gave me, so that only I know my password.
- I enter my current password and the new one twice.
- Every password field has a button to show or hide what I typed.

**US-05: Add a profile photo**
As a user, I want to upload a photo and place my face inside the circle before saving, so that my team recognizes me.
- I drag and zoom the photo and see a preview.
- The server checks the photo's size and type.
- The photo appears in the account menu, the employees list and the activity log.

**US-06: Choose language and theme**
As a user, I want Arabic or English and light or dark mode, so that I can work the way I'm comfortable.
- Arabic uses a right-to-left layout.
- My choice stays the same across pages.

### Verifications

**US-07: Verify an identity**
As an employee, I want to verify a customer's national ID with their date of birth, so that I know the person is who they say they are.
- The result is Verified, Needs Review when the ID expires within 30 days, or Failed when the data doesn't match or the ID has expired.
- The report is saved in the organization's history with a reference number.

**US-08: Verify a vehicle**
As an employee, I want to verify a vehicle by its sequence number or plate, so that I know the customer owns it and its papers are valid.
- The result is Failed when the vehicle belongs to someone else or its registration has expired.
- The result is Needs Review when the registration or inspection expires within 30 days.

**US-09: Verify a document**
As an employee, I want to verify a document by its number and type, so that I know it belongs to the customer and is still valid.
- I choose the type from a list: driving license, vehicle registration, insurance policy or periodic inspection certificate.
- A document checked under the wrong type fails.

**US-10: Save a draft**
As an employee, I want to save an inquiry as a draft and edit or delete it, so that I can finish it later.
- I can only edit or delete my own drafts.

**US-11: Retry when YAQEEN is down**
As an employee, I want my data kept when the registry is unavailable, so that I can retry without typing it again.
- The inquiry is saved with the status Unavailable.
- A retry button sends the same data again.

**US-12: Re-verify an old inquiry**
As an employee, I want to re-verify an old inquiry, so that I get a fresh result and keep the old one.
- Re-verification creates a new inquiry linked to the previous one.

**US-13: Search the history**
As an employee, I want to search inquiries by reference number and filter them by status, so that I find a report quickly.
- Employees see their own inquiries. Managers see every inquiry in the organization.
- The list has filters, sorting and pagination.

### Organization management

**US-14: Add employees**
As a manager, I want to add employees with a temporary password, so that my team works under our organization.
- The new employee belongs to my organization only.

**US-15: Deactivate an employee**
As a manager, I want to deactivate or reactivate an employee, so that someone who left can't sign in.

**US-16: See the manager dashboard**
As a manager, I want a dashboard with counts, "Needs your attention" and team activity, so that I see what needs my action first.
- Each count opens the history already filtered by that status.

**US-17: See the activity log**
As a manager, I want to see everything my team did, so that I know who checked what and when.

**US-18: Request a change to organization details**
As a manager, I want to request a change to my organization's name, type, email, region or city, so that our details stay correct.
- The change applies only after the platform admin approves it.

**US-19: Keep records private between organizations**
As a manager, I want my organization's records hidden from other organizations, so that customer data stays private.
- Opening another organization's record, even by typing its URL, shows a 404 page.

## The admin

### Platform administration

**US-20: See the platform dashboard**
As a platform admin, I want to see every organization with its employees, verifications and last activity, so that I know how the platform is used.

**US-21: Approve or reject change requests**
As a platform admin, I want to approve or reject changes to an organization's details, so that no organization changes its identity without review.
- The request shows the current and the requested values side by side, with the changes highlighted.
- Approving applies the change. Rejecting keeps the current details.

**US-22: Open an organization's activity log**
As a platform admin, I want to open any organization's activity log, so that I can investigate a problem.

**US-23: Deactivate an organization**
As a platform admin, I want to deactivate an organization from Django Admin, so that it stops using the platform.

### YAQEEN

**US-24: See YAQEEN statistics**
As a YAQEEN admin, I want registry statistics, API request counts and the average response time, so that I know the service is healthy.
- Only superusers can open the portal.

**US-25: Search API request logs**
As a YAQEEN admin, I want to search and filter API request logs, so that I can trace a failed verification.
- Every API request is logged with its status and duration.

**US-26: Browse registry records read-only**
As a YAQEEN admin, I want to browse citizens, vehicles and documents without editing them, so that reference data can't change by mistake.
- National IDs are masked.

**US-27: Accept only BAYYINAH's requests**
As the YAQEEN API, I want to accept requests only with a valid API key, so that only BAYYINAH can read the registry.
- A missing or wrong `X-API-KEY` header returns `401`.
- Missing data returns `400`, and a record that isn't found returns `404`.
- A mismatch or an expired record is a result with `200`, not an error.
