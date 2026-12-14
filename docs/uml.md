# BAYYINAH UML

Every inquiry belongs to one organization, and BAYYINAH talks to YAQEEN over HTTP only. The two databases have no direct link.

## BAYYINAH

```mermaid
erDiagram
    USER ||--|| MEMBERSHIP : "has"
    ORGANIZATION ||--o{ MEMBERSHIP : "has members"
    ORGANIZATION ||--o{ INQUIRY : "owns"
    USER ||--o{ INQUIRY : "creates"
    INQUIRY ||--o| VERIFICATION_RESULT : "has"
    INQUIRY |o--o{ INQUIRY : "re-verified as"
    ORGANIZATION ||--o{ AUDIT_LOG : "records"
    USER |o--o{ AUDIT_LOG : "performs"

    USER {
        string username
        string email
        string first_name
        string last_name
        bool is_active
    }
    ORGANIZATION {
        string name
        string organization_type
        string email
        bool is_active
        datetime created_at
    }
    MEMBERSHIP {
        int user_id
        int organization_id
        datetime created_at
    }
    AUDIT_LOG {
        int organization_id
        int user_id
        string action
        string reference
        datetime created_at
    }
    INQUIRY {
        string reference_number
        int organization_id
        int created_by_id
        string inquiry_type
        string status
        string national_id
        date date_of_birth
        string sequence_number
        string plate_number
        string plate_letters
        string document_number
        string document_type
        int previous_inquiry_id
        datetime created_at
        datetime updated_at
    }
    VERIFICATION_RESULT {
        int inquiry_id
        bool identity_match
        bool ownership_match
        bool document_valid
        json details
        string message
        datetime verified_at
    }
```

## YAQEEN

```mermaid
erDiagram
    CITIZEN ||--o{ VEHICLE : "owns"
    CITIZEN ||--o{ DOCUMENT : "holds"

    CITIZEN {
        string national_id
        string full_name
        date date_of_birth
        string nationality
        date identity_expiry_date
    }
    VEHICLE {
        string sequence_number
        string plate_number
        string plate_letters
        string make
        string model
        int model_year
        string color
        int owner_id
        date registration_expiry_date
        date inspection_expiry_date
    }
    DOCUMENT {
        string document_number
        string document_type
        int holder_id
        string issuing_authority
        date issue_date
        date expiry_date
    }
```

## Relationships

| Relationship | Type | Why |
|---|---|---|
| User and Membership | One to one | Each user belongs to one organization |
| Organization and Membership | One to many | An organization has many members |
| Organization and Inquiry | One to many | Every inquiry belongs to one organization, which keeps data isolated |
| User and Inquiry | One to many | Each inquiry records who created it |
| Inquiry and VerificationResult | One to one | Each verification has one saved result |
| Inquiry and Inquiry | Self relation | A re-verification links to the inquiry it repeats |
| Organization and AuditLog | One to many | Each organization has its own activity log |
| Citizen and Vehicle / Document | One to many | A citizen can own many vehicles and hold many documents |

Roles come from Django groups (Managers and Employees), not from a field on Membership.
