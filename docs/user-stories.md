# BAYYINAH User Stories

## Platform admin

| ID | Story |
|---|---|
| US01 | As a platform admin, I can see all organizations in Django Admin and search them by name or email. |
| US02 | As a platform admin, I can deactivate an organization so it can't run verifications. |
| US03 | As a platform admin, I can filter inquiries by status and type, and search them by reference number. |

## Organization manager

| ID | Story |
|---|---|
| US04 | As a manager, I can register my organization and my account in one step. |
| US05 | As a manager, I can add an employee with a temporary password. |
| US06 | As a manager, I can deactivate an employee who leaves, and reactivate them later. |
| US07 | As a manager, I can edit my organization's name, type and email. |
| US08 | As a manager, I can see all my organization's inquiries and filter them by employee. |
| US09 | As a manager, I can see how many inquiries each employee ran and how many were verified or failed. |
| US10 | As a manager, I can see an activity log of everything my team did. |

## Organization employee

| ID | Story |
|---|---|
| US11 | As an employee, I can sign in with the account my manager created. |
| US12 | As an employee, I can verify a customer's identity with their national ID and date of birth. |
| US13 | As an employee, I can verify a vehicle and its ownership by sequence number or plate number. |
| US14 | As an employee, I can verify a document and see whether it is still valid. |
| US15 | As an employee, I can save a verification as a draft, then edit, delete or run it later. |
| US16 | As an employee, I can retry a verification when the registry is unavailable without entering the data again. |
| US17 | As an employee, I can re-verify a completed inquiry and keep the old result. |
| US18 | As an employee, I can see what needs my attention as soon as I open the dashboard. |
| US19 | As an employee, I can search my inquiry history by reference number, type, status and date. |

## Every user

| ID | Story |
|---|---|
| US20 | As a user, I can sign in and sign out securely. |
| US21 | As a user, I can view and edit my name and email. |
| US22 | As a user, I can switch between light and dark mode, and my choice stays across pages. |
| US23 | As a user, I can't open another organization's records, even by typing the URL. |
| US24 | As a user, I can use the site comfortably on a phone, a tablet or a desktop. |

## Main journey

```mermaid
flowchart LR
    A[Register organization] --> B[Sign in as manager]
    B --> C[Add employee]
    C --> D[Employee signs in]
    D --> E[New verification]
    E --> F{Verify now or save draft?}
    F -- Verify now --> G[BAYYINAH asks YAQEEN]
    F -- Save draft --> H[Draft in dashboard]
    H --> G
    G --> I{Result}
    I -- Verified / Needs review / Failed --> J[Report saved in history]
    I -- Unavailable --> K[Retry later]
    K --> G
    J --> L[Manager reviews dashboard and activity log]
```
