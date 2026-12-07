# Database Schema Specification (docs/database/database-schema.md)

> **Official Engineering Database & Persistence Layer Specification for KEEP**  
> *Approved by: Member 1 (Project Lead & AI Architect)*  
> *Target Implementer: Member 2 (Backend Lead) | Consumer: Member 3 (Frontend Lead) | Ops: Member 4 (DevOps Lead)*  
> *Derived from: devdocs/p1/p1.3.txt (Chapters 1–22)*

---

## 1. Relational Database Overview & Technology Stack

KEEP uses **PostgreSQL 16** enhanced with the **pgvector** extension as its unified multi-tenant relational persistence and vector similarity store. All application models are defined using **SQLAlchemy 2.0 ORM** (fully typed, async-first via `asyncpg`), and schema migrations are tracked and applied via **Alembic**.

### 1.1 Technology Matrix
| Layer / Component | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Relational Database** | PostgreSQL | 16 Alpine | Primary multi-tenant relational data store |
| **Vector Search Extension** | pgvector | 0.7+ | 1536-dim / 384-dim dense embedding index (HNSW / IVFFlat) |
| **ORM & Query Builder** | SQLAlchemy | 2.0+ (Async) | Typed models, session lifecycle, Unit of Work |
| **Database Driver** | asyncpg / psycopg2 | latest | High-performance asynchronous PostgreSQL driver |
| **Schema Migrations** | Alembic | latest | Version-controlled, reproducible schema revisions |
| **Data Validation** | Pydantic v2 | 2.8+ | Ingestion DTO validation & serialization |

---

## 2. Global Model Mixins & Standards

All database tables in KEEP conform to strict enterprise standards:
1. **UUID Primary Keys**: Every table uses a RFC 4122 compliant UUID primary key generated via `uuid.uuid4()` / `gen_random_uuid()`.
2. **Audit Timestamps (`TimestampMixin`)**: Every record tracks `created_at` (UTC timestamp) and `updated_at` (UTC timestamp automatically updated on change).
3. **Soft Deletion (`SoftDeleteMixin`)**: Critical entities implement `is_deleted` (boolean, default `FALSE`) and `deleted_at` (timestamp, default `NULL`).
4. **Tenant Segregation (`TenantMixin`)**: All tenant-scoped tables enforce a foreign key `organization_id` referencing `organizations(id)` with `ON DELETE CASCADE`.

---

## 3. Entity Schemas & Tables

### 3.1 `organizations` Table
Root container for enterprise multi-tenancy.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique organization identifier |
| `name` | `VARCHAR(255)` | NOT NULL | Enterprise display name |
| `domain` | `VARCHAR(255)` | NOT NULL, Unique | Organization primary domain (e.g. `enterprise.com`) |
| `subscription_tier` | `VARCHAR(50)` | NOT NULL, Default `'Enterprise'` | Billing / SLA tier (`Free`, `Pro`, `Enterprise`) |
| `max_users` | `INT` | NOT NULL, Default `1000` | User seat quota |
| `max_storage_bytes` | `BIGINT` | NOT NULL, Default `107374182400` | Storage quota (default 100 GB) |
| `ai_monthly_token_quota` | `BIGINT` | NOT NULL, Default `10000000` | Monthly LLM token quota |
| `is_active` | `BOOLEAN` | NOT NULL, Default `TRUE` | Tenant operational status |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Registration timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

---

### 3.2 `users` Table
Stores enterprise user credentials, profile information, and role assignments.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique user identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary foreign key |
| `email` | `VARCHAR(255)` | NOT NULL | User login email |
| `hashed_password` | `VARCHAR(255)` | NOT NULL | Bcrypt / Argon2 hashed password |
| `full_name` | `VARCHAR(255)` | NOT NULL | User full legal/display name |
| `role` | `VARCHAR(50)` | NOT NULL, Default `'Member'` | RBAC role (`SuperAdmin`, `OrgAdmin`, `Manager`, `Member`, `Guest`) |
| `avatar_url` | `VARCHAR(512)` | NULL | Optional profile avatar image URL |
| `is_active` | `BOOLEAN` | NOT NULL, Default `TRUE` | User account active status |
| `is_verified` | `BOOLEAN` | NOT NULL, Default `FALSE` | Email verification flag |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Registration timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

**Table Constraints**:
- `CONSTRAINT uq_users_org_email UNIQUE (organization_id, email)`

---

### 3.3 `departments` Table (Phase 1.5 Hierarchy)
Functional business units grouping teams, projects, and organizational domains.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique department identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` ON DELETE CASCADE | Tenant boundary foreign key |
| `name` | `VARCHAR(255)` | NOT NULL | Department name (e.g. `Engineering`, `Human Resources`) |
| `description` | `TEXT` | NULL | Department mission charter |
| `manager_id` | `UUID` | NULL, FK -> `users.id` | Department head / manager |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

**Table Constraints**:
- `CONSTRAINT uq_departments_org_name UNIQUE (organization_id, name)`

---

### 3.4 `invitations` Table (Phase 1.5 User Onboarding)
Tracks pending, accepted, and revoked enterprise member invitations.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique invitation identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` ON DELETE CASCADE | Tenant boundary foreign key |
| `department_id` | `UUID` | NULL, FK -> `departments.id` ON DELETE SET NULL | Pre-assigned department |
| `team_id` | `UUID` | NULL, FK -> `teams.id` ON DELETE SET NULL | Pre-assigned team |
| `email` | `VARCHAR(255)` | NOT NULL | Invitee destination email |
| `role` | `VARCHAR(50)` | NOT NULL, Default `'Member'` | Pre-assigned role (`OrgAdmin`, `ProjectManager`, `Member`, `Viewer`) |
| `token` | `VARCHAR(255)` | NOT NULL, Unique | Secure one-time onboarding token |
| `status` | `VARCHAR(50)` | NOT NULL, Default `'PENDING'` | Invitation status (`PENDING`, `ACCEPTED`, `REVOKED`, `EXPIRED`) |
| `invited_by_id` | `UUID` | NOT NULL, FK -> `users.id` | Inviting admin or manager |
| `expires_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL | Token expiration timestamp (default 7 days) |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Invitation dispatch timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last status update |

**Table Constraints**:
- `CONSTRAINT uq_invitations_org_email_pending UNIQUE (organization_id, email, status)`

---

### 3.5 `teams` & `team_members` Tables
Models departmental divisions and collaborative workspaces.

#### `teams` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique team identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary foreign key |
| `department_id` | `UUID` | NULL, FK -> `departments.id` ON DELETE SET NULL | Parent department (Phase 1.5 hierarchy) |
| `name` | `VARCHAR(255)` | NOT NULL | Department / Team name (e.g. `Backend Team`) |
| `description` | `TEXT` | NULL | Team charter or description |
| `lead_user_id` | `UUID` | NULL, FK -> `users.id` | Assigned team lead |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

**Table Constraints**:
- `CONSTRAINT uq_teams_org_name UNIQUE (organization_id, name)`

#### `team_members` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `team_id` | `UUID` | NOT NULL, FK -> `teams.id` ON DELETE CASCADE | Parent team |
| `user_id` | `UUID` | NOT NULL, FK -> `users.id` ON DELETE CASCADE | Member user |
| `role_in_team` | `VARCHAR(50)` | NOT NULL, Default `'Member'` | Team-level role (`Lead`, `Member`, `Observer`) |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Join timestamp |

**Table Constraints**:
- `PRIMARY KEY (team_id, user_id)`

---

### 3.4 `projects` Table
Enterprise initiatives, workspaces, and knowledge groupings.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique project identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary foreign key |
| `team_id` | `UUID` | NULL, FK -> `teams.id` | Associated team |
| `owner_id` | `UUID` | NOT NULL, FK -> `users.id` | Project creator / owner |
| `name` | `VARCHAR(255)` | NOT NULL | Project name |
| `description` | `TEXT` | NULL | Project scope and details |
| `status` | `VARCHAR(50)` | NOT NULL, Default `'ACTIVE'` | Status (`ACTIVE`, `ARCHIVED`, `COMPLETED`) |
| `priority` | `VARCHAR(50)` | NOT NULL, Default `'MEDIUM'` | Priority (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

---

### 3.5 `documents` Table
Represents logical digital knowledge assets, metadata headers, and container references for document version lineage.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique document identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` ON DELETE CASCADE | Tenant boundary foreign key |
| `uploader_id` | `UUID` | NOT NULL, FK -> `users.id` | User who uploaded the file |
| `project_id` | `UUID` | NULL, FK -> `projects.id` ON DELETE SET NULL | Associated project container |
| `current_version_id`| `UUID` | NULL, FK -> `document_versions.id` ON DELETE SET NULL | Pointer to active document version snapshot |
| `current_version_number`| `INT` | NOT NULL, Default `1` | Latest sequential version number |
| `filename` | `VARCHAR(255)` | NOT NULL | Sanitized storage filename |
| `original_filename`| `VARCHAR(255)` | NOT NULL | Original user filename at upload |
| `title` | `VARCHAR(255)` | NULL | User-specified display title |
| `description` | `TEXT` | NULL | Document description / abstract |
| `file_path` | `TEXT` | NOT NULL | Storage path (`storage/{org_id}/documents/{doc_id}/v{ver}/{filename}`) |
| `file_type` | `VARCHAR(50)` | NOT NULL | Normalized extension (`pdf`, `docx`, `txt`, `png`) |
| `mime_type` | `VARCHAR(100)` | NOT NULL | Canonical MIME type (e.g. `application/pdf`) |
| `file_size` | `BIGINT` | NOT NULL | File size in bytes |
| `checksum_sha256` | `VARCHAR(64)` | NOT NULL | SHA-256 cryptographic digest for integrity & deduplication |
| `category` | `VARCHAR(50)` | NOT NULL, Default `'REPORTS'` | Category (`POLICIES`, `REPORTS`, `MEETING_MINUTES`, `RESEARCH`, `LEGAL`, `FINANCE`, `HR`, `TECHNICAL_DOCUMENTATION`, `PRESENTATIONS`, `TRAINING_MATERIALS`) |
| `tags` | `JSONB` | NOT NULL, Default `'[]'::jsonb` | Categorization tags array |
| `status` | `VARCHAR(50)` | NOT NULL, Default `'AWAITING_PROCESSING'` | State (`PENDING`, `VALIDATED`, `AWAITING_PROCESSING`, `QUEUED`, `EXTRACTING`, `CHUNKING`, `EMBEDDING`, `READY_FOR_AI`, `FAILED`, `ARCHIVED`) |
| `chunk_count` | `INT` | NOT NULL, Default `0` | Number of generated chunks in pgvector |
| `error_message` | `TEXT` | NULL | Parsing or vectorization failure details |
| `metadata_json` | `JSONB` | NOT NULL, Default `'{}'::jsonb` | Extracted attributes (page_count, author, word_count, language, ocr_applied) |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Upload timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

---

### 3.5.1 `document_versions` Table (Phase 1.8 Versioning & Lineage)
Stores immutable physical file revisions, author attributions, change notes, and version snapshots for audit and rollback.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique version snapshot identifier |
| `document_id` | `UUID` | NOT NULL, FK -> `documents.id` ON DELETE CASCADE | Parent document reference |
| `version_number` | `INT` | NOT NULL | Sequential version index ($1, 2, 3, \dots$) |
| `file_path` | `TEXT` | NOT NULL | Physical storage path on disk or cloud bucket |
| `file_size` | `BIGINT` | NOT NULL | Revision file size in bytes |
| `checksum_sha256` | `VARCHAR(64)` | NOT NULL | SHA-256 digest of this version's binary stream |
| `mime_type` | `VARCHAR(100)` | NOT NULL | MIME type of this version's content |
| `uploader_id` | `UUID` | NOT NULL, FK -> `users.id` | User who authored or uploaded this revision |
| `change_notes` | `TEXT` | NULL | User-provided summary of modifications |
| `metadata_json` | `JSONB` | NOT NULL, Default `'{}'::jsonb` | Version-specific extraction metadata |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Revision creation timestamp |

**Table Constraints**:
- `CONSTRAINT uq_doc_versions_doc_num UNIQUE (document_id, version_number)`

---

### 3.6 `document_chunks` Table (Vector Persistence Layer)
Stores text chunks, vector embeddings, and chunk metadata for Hybrid RAG.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique chunk identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` ON DELETE CASCADE | Multi-tenant boundary |
| `document_id` | `UUID` | NOT NULL, FK -> `documents.id` ON DELETE CASCADE | Parent document reference |
| `document_version_id`| `UUID`| NULL, FK -> `document_versions.id` ON DELETE CASCADE | Provenanced version snapshot reference (Phase 1.8) |
| `chunk_index` | `INT` | NOT NULL | Sequential chunk index within document |
| `content` | `TEXT` | NOT NULL | Raw chunk text content |
| `token_count` | `INT` | NOT NULL, Default `0` | Estimated token count |
| `page_number` | `INT` | NULL | Provenanced page number in source document |
| `section_title` | `VARCHAR(255)` | NULL | Heading / Section title |
| `embedding` | `vector(1536)` | NULL | Vector embedding (OpenAI / HuggingFace) |
| `metadata_json` | `JSONB` | NOT NULL, Default `'{}'::jsonb` | Additional chunk metadata (e.g. bounding boxes) |
| `tsv_content` | `tsvector` | GENERATED STORED | Full-text search vector for lexical BM25 matching |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

**Table Constraints**:
- `CONSTRAINT uq_chunks_doc_idx UNIQUE (document_id, chunk_index)`

---

### 3.7 `kg_entities` & `kg_relationships` Tables (Knowledge Graph MVP)
Models interconnected enterprise semantic entities and relations in PostgreSQL.

#### `kg_entities` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique entity identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` ON DELETE CASCADE | Tenant boundary |
| `name` | `VARCHAR(255)` | NOT NULL | Normalized entity name |
| `entity_type` | `VARCHAR(100)` | NOT NULL | Entity type (`Person`, `Project`, `Technology`, `Department`, `Document`) |
| `description` | `TEXT` | NULL | Semantic description |
| `source_document_id`| `UUID` | NULL, FK -> `documents.id` ON DELETE SET NULL | Origin document if extracted by AI |
| `properties` | `JSONB` | NOT NULL, Default `'{}'::jsonb` | Arbitrary key-value properties |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

**Table Constraints**:
- `CONSTRAINT uq_kg_entity_org_name_type UNIQUE (organization_id, name, entity_type)`

#### `kg_relationships` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique relationship edge identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` ON DELETE CASCADE | Tenant boundary |
| `source_entity_id` | `UUID` | NOT NULL, FK -> `kg_entities.id` ON DELETE CASCADE | Origin entity |
| `target_entity_id` | `UUID` | NOT NULL, FK -> `kg_entities.id` ON DELETE CASCADE | Target entity |
| `relation_type` | `VARCHAR(100)` | NOT NULL | Directed relation (`AUTHOR_OF`, `ASSIGNED_TO`, `DEPENDS_ON`, `BELONGS_TO`) |
| `weight` | `FLOAT` | NOT NULL, Default `1.0` | Edge strength / frequency |
| `confidence_score`| `FLOAT` | NOT NULL, Default `1.0` | AI extraction confidence (0.0 to 1.0) |
| `source_document_id`| `UUID` | NULL, FK -> `documents.id` ON DELETE SET NULL | Origin document |
| `properties` | `JSONB` | NOT NULL, Default `'{}'::jsonb` | Edge metadata |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

---

### 3.8 `meetings` & `tasks` Tables

#### `meetings` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique meeting identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary |
| `project_id` | `UUID` | NULL, FK -> `projects.id` | Related project |
| `organizer_id` | `UUID` | NOT NULL, FK -> `users.id` | Meeting organizer |
| `title` | `VARCHAR(255)` | NOT NULL | Meeting title |
| `scheduled_start` | `TIMESTAMP WITH TIME ZONE` | NOT NULL | Start time |
| `scheduled_end` | `TIMESTAMP WITH TIME ZONE` | NOT NULL | End time |
| `recording_url` | `VARCHAR(512)` | NULL | Optional recording link |
| `transcript_text`| `TEXT` | NULL | Raw or processed transcript text |
| `summary_text` | `TEXT` | NULL | AI-generated summary |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

#### `tasks` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique task identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary |
| `project_id` | `UUID` | NULL, FK -> `projects.id` | Related project |
| `creator_id` | `UUID` | NOT NULL, FK -> `users.id` | Task creator |
| `assignee_id` | `UUID` | NULL, FK -> `users.id` | Assigned user |
| `title` | `VARCHAR(255)` | NOT NULL | Task title |
| `description` | `TEXT` | NULL | Task details |
| `priority` | `VARCHAR(50)` | NOT NULL, Default `'MEDIUM'` | Priority (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) |
| `status` | `VARCHAR(50)` | NOT NULL, Default `'TODO'` | Status (`TODO`, `IN_PROGRESS`, `DONE`, `CANCELLED`) |
| `due_date` | `TIMESTAMP WITH TIME ZONE` | NULL | Due date |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

---

### 3.9 `chat_sessions`, `chat_messages` & `ai_feedback` Tables

#### `chat_sessions` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique conversation session ID |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary |
| `user_id` | `UUID` | NOT NULL, FK -> `users.id` | User owner |
| `project_id` | `UUID` | NULL, FK -> `projects.id` | Optional project context filter |
| `title` | `VARCHAR(255)` | NOT NULL, Default `'New Conversation'` | Session topic |
| `is_archived` | `BOOLEAN` | NOT NULL, Default `FALSE` | Archived state |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

#### `chat_messages` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique message ID |
| `session_id` | `UUID` | NOT NULL, FK -> `chat_sessions.id` ON DELETE CASCADE | Parent conversation session |
| `role` | `VARCHAR(50)` | NOT NULL | Message role (`user`, `assistant`, `system`, `tool`) |
| `content` | `TEXT` | NOT NULL | Message text |
| `model_name` | `VARCHAR(100)` | NULL | AI model used (e.g. `gpt-4o`) |
| `tokens_prompt` | `INT` | NOT NULL, Default `0` | Prompt token count |
| `tokens_completion`| `INT` | NOT NULL, Default `0` | Completion token count |
| `latency_ms` | `FLOAT` | NOT NULL, Default `0.0` | Response generation latency |
| `citations_json` | `JSONB` | NOT NULL, Default `'[]'::jsonb` | Provenanced citations array |
| `tool_calls_json` | `JSONB` | NOT NULL, Default `'[]'::jsonb` | Tool invocations & arguments |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Timestamp |

#### `ai_feedback` Table:
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Feedback ID |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary |
| `user_id` | `UUID` | NOT NULL, FK -> `users.id` | Feedback author |
| `message_id` | `UUID` | NOT NULL, FK -> `chat_messages.id` ON DELETE CASCADE | Evaluated AI message |
| `rating` | `INT` | NOT NULL | Rating (`1` for positive, `-1` for negative) |
| `comment` | `TEXT` | NULL | Optional text explanation |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Timestamp |

---

### 3.10 `activity_logs` Table (Audit Trail)
Immutable security and audit event logging. Captures authentication, workspace operations, and all Phase 1.6 authorization verdicts (`PERMISSION_GRANTED` and `PERMISSION_DENIED`).

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique audit event identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary |
| `user_id` | `UUID` | NULL, FK -> `users.id` | Actor user ID (NULL for system events) |
| `action` | `VARCHAR(100)` | NOT NULL | Action name (e.g. `USER_LOGIN`, `PERMISSION_GRANTED`, `PERMISSION_DENIED`, `DOCUMENT_UPLOAD`, `AI_QUERY`) |
| `resource_type` | `VARCHAR(100)` | NOT NULL | Target entity type (`document`, `project`, `meeting`, `organization`, `chat_session`, `user`) |
| `resource_id` | `VARCHAR(255)` | NULL | Target entity UUID string |
| `ip_address` | `VARCHAR(45)` | NULL | Client IP address |
| `user_agent` | `VARCHAR(512)` | NULL | Client user agent string |
| `metadata_json` | `JSONB` | NOT NULL, Default `'{}'::jsonb` | Detailed event payload (e.g. `{"required_permission": "document.delete", "decision": "ALLOW", "error_code": null, "reason": "owner_override"}`) |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Event timestamp |

---

### 3.11 `notifications` Table (Phase 1.7 Dashboard & User Experience)
Stores user-directed notifications with status tracking, categorization, action links, and soft-delete capabilities.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique notification identifier |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` ON DELETE CASCADE | Tenant boundary foreign key |
| `user_id` | `UUID` | NOT NULL, FK -> `users.id` ON DELETE CASCADE | Recipient user identifier |
| `type` | `VARCHAR(50)` | NOT NULL, Default `'info'` | Category (`info`, `warning`, `success`, `error`, `reminder`) |
| `title` | `VARCHAR(255)` | NOT NULL | Short notification title |
| `body` | `TEXT` | NOT NULL | Detailed notification body message |
| `action_url` | `VARCHAR(512)` | NULL | Optional deep-link destination URL |
| `is_read` | `BOOLEAN` | NOT NULL, Default `FALSE` | Read receipt flag |
| `is_deleted` | `BOOLEAN` | NOT NULL, Default `FALSE` | Soft delete flag |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Soft delete timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Last modification timestamp |

---

### 3.12 System Observability, Request Tracing & AI Telemetry Schemas

To support distributed tracing, structured audit querying, and Phase 2 AI observability, operational records are linked with correlation identifiers.

#### `activity_logs` Observability Metadata Schema
The `metadata_json` JSONB column in `activity_logs` is formally standardized to capture distributed tracing and latency context across all recorded audit operations:

```json
{
  "request_id": "req-98f24a1b-312c-47ea-8d19-bca128f73110",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "execution_time_ms": 14.82,
  "module": "authorization_engine",
  "decision": "ALLOW",
  "required_permission": "document.read",
  "actor_role": "Member",
  "details": {
    "document_id": "e8b23f11-9a1c-4b62-9e22-83bfa99321e1"
  }
}
```

#### `ai_telemetry_logs` Specification (Phase 2 Ingestion & RAG Foundation)
For high-volume AI telemetry (LLM calls, embeddings, vector retrieval evaluations), operational events in Phase 2 are structured with the following schema:

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default `gen_random_uuid()` | Unique AI telemetry event ID |
| `organization_id` | `UUID` | NOT NULL, FK -> `organizations.id` | Tenant boundary for AI cost attribution |
| `user_id` | `UUID` | NULL, FK -> `users.id` | Invoking user |
| `project_id` | `UUID` | NULL, FK -> `projects.id` | Associated workspace container |
| `operation_type` | `VARCHAR(50)` | NOT NULL | `EMBEDDING_GENERATION`, `VECTOR_SEARCH`, `LLM_COMPLETION`, `RAG_QUERY` |
| `model_name` | `VARCHAR(100)` | NOT NULL | Model identifier (e.g., `gpt-4o`, `text-embedding-3-small`) |
| `prompt_tokens` | `INT` | NOT NULL, Default `0` | Number of prompt tokens |
| `completion_tokens` | `INT` | NOT NULL, Default `0` | Number of completion tokens |
| `total_tokens` | `INT` | NOT NULL, Default `0` | Sum of prompt and completion tokens |
| `latency_ms` | `FLOAT` | NOT NULL, Default `0.0` | Total operation latency in milliseconds |
| `cost_usd` | `NUMERIC(10, 6)` | NOT NULL, Default `0.000000` | Estimated financial cost in USD |
| `trace_id` | `VARCHAR(64)` | NULL | W3C trace identifier |
| `request_id` | `VARCHAR(64)` | NULL | Request correlation identifier |
| `metrics_json` | `JSONB` | NOT NULL, Default `'{}'::jsonb` | Additional telemetry (TTFT, similarity scores, candidate count) |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, Default `NOW()` | Event timestamp |

---

## 4. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    ORGANIZATION ||--o{ DEPARTMENT : "divides_into"
    ORGANIZATION ||--o{ INVITATION : "issues"
    ORGANIZATION ||--o{ USER : "has"
    ORGANIZATION ||--o{ TEAM : "has"
    ORGANIZATION ||--o{ PROJECT : "contains"
    ORGANIZATION ||--o{ DOCUMENT : "owns"
    ORGANIZATION ||--o{ KG_ENTITY : "scopes"
    ORGANIZATION ||--o{ CHAT_SESSION : "scopes"
    ORGANIZATION ||--o{ ACTIVITY_LOG : "records"

    DEPARTMENT ||--o{ TEAM : "contains"
    DEPARTMENT ||--o{ INVITATION : "assigns"

    TEAM ||--o{ TEAM_MEMBER : "includes"
    TEAM ||--o{ PROJECT : "executes"
    USER ||--o{ TEAM_MEMBER : "belongs_to"

    PROJECT ||--o{ DOCUMENT : "groups"
    PROJECT ||--o{ MEETING : "schedules"
    PROJECT ||--o{ TASK : "tracks"

    DOCUMENT ||--o{ DOCUMENT_VERSION : "tracks_versions"
    DOCUMENT_VERSION ||--o{ DOCUMENT_CHUNK : "chunks_into"
    DOCUMENT ||--o{ KG_ENTITY : "extracted_from"

    KG_ENTITY ||--o{ KG_RELATIONSHIP : "source_of"
    KG_ENTITY ||--o{ KG_RELATIONSHIP : "target_of"

    USER ||--o{ CHAT_SESSION : "conducts"
    USER ||--o{ NOTIFICATION : "receives"
    ORGANIZATION ||--o{ NOTIFICATION : "scopes"
    CHAT_SESSION ||--o{ CHAT_MESSAGE : "contains"
    CHAT_MESSAGE ||--o{ AI_FEEDBACK : "evaluated_by"
```

---

## 5. Indexing Matrix

| Table | Index Name | Index Method | Target Columns | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `departments` | `idx_depts_org_name` | B-tree (Unique) | `organization_id, name` | Tenant department uniqueness |
| `invitations` | `idx_invites_org_email` | B-tree | `organization_id, email, status` | Invitation token and status lookups |
| `invitations` | `idx_invites_token` | B-tree (Unique) | `token` | Rapid invitation redemption |
| `teams` | `idx_teams_dept` | B-tree | `organization_id, department_id` | Departmental team filtering |
| `users` | `idx_users_org_email` | B-tree (Unique) | `organization_id, email` | Multi-tenant auth lookup |
| `documents` | `idx_docs_org_status` | B-tree | `organization_id, status, created_at` | Ingestion status filtering |
| `documents` | `idx_docs_org_checksum` | B-tree | `organization_id, checksum_sha256` | Multi-tenant duplicate document detection |
| `documents` | `idx_docs_category` | B-tree | `organization_id, category` | Category-based document browsing & filtering |
| `documents` | `idx_docs_project` | B-tree | `organization_id, project_id` | Project workspace containment & permissions |
| `document_versions` | `idx_doc_versions_doc_ver` | B-tree (Unique) | `document_id, version_number` | Rapid version retrieval & lineage ordering |
| `document_versions` | `idx_doc_versions_checksum` | B-tree | `checksum_sha256` | Version file integrity & global dedup check |
| `document_chunks` | `idx_chunks_embedding_hnsw` | HNSW | `embedding (vector_cosine_ops)` | High-speed vector similarity |
| `document_chunks` | `idx_chunks_tsv` | GIN | `tsv_content` | BM25 lexical full-text search |
| `document_chunks` | `idx_chunks_org_doc` | B-tree | `organization_id, document_id` | Tenant chunk retrieval |
| `document_chunks` | `idx_chunks_doc_version` | B-tree | `document_version_id` | Version-scoped chunk activation & pruning |
| `kg_entities` | `idx_kg_entities_org_type` | B-tree | `organization_id, entity_type` | Semantic entity lookups |
| `kg_relationships` | `idx_kg_rel_src` | B-tree | `organization_id, source_entity_id` | Forward graph traversals |
| `kg_relationships` | `idx_kg_rel_tgt` | B-tree | `organization_id, target_entity_id` | Reverse graph traversals |
| `chat_messages` | `idx_chat_msg_session` | B-tree | `session_id, created_at ASC` | Chronological chat history |
| `activity_logs` | `idx_activity_org_date` | B-tree | `organization_id, created_at DESC` | Security audit queries |
| `notifications` | `ix_notifications_user_unread` | B-tree | `user_id, is_read` | High-frequency unread notifications lookup |
| `notifications` | `ix_notifications_org_created` | B-tree | `organization_id, created_at DESC` | Organization-scoped chronological feed |

---

## 6. Migration Strategy & Versioning

1. All database migrations are managed using **Alembic** under `backend/migrations/versions/`.
2. Migration filenames follow the convention: `<revision_id>_<phase>_<slug>.py` (e.g. `001_p1_3_core_persistence_schema.py`).
3. Migrations must implement both `upgrade()` and `downgrade()` methods cleanly.
4. Auto-generation commands:
   ```bash
   alembic revision --autogenerate -m "feat(phase-1.3): implement core persistence layer and vector models"
   ```
5. Applying migrations:
   ```bash
   alembic upgrade head
   ```

---

## 7. Domain Ownership

- **Architecture & AI Validation Lead**: Member 1 (Project Lead & AI Architect)
- **Primary Code Owner & Implementation**: Member 2 (Backend & Database Lead)
- **Frontend Alignment**: Member 3 (Frontend Lead)
- **Containerization & CI Validation**: Member 4 (DevOps & Integration Lead)

---

### 3.13 Ingestion Jobs & Background Pipeline Schema (`ingestion_jobs`) — Phase 2.1 Specification

To track the ten-stage asynchronous document ingestion pipeline, Phase 2.1 establishes the `ingestion_jobs` relational model, tracking progress, chunking statistics, OCR invocation, and failure diagnostics:

```sql
CREATE TABLE ingestion_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    document_version_id UUID NOT NULL REFERENCES document_versions(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',
    current_stage VARCHAR(50) NOT NULL DEFAULT 'pending',
    progress_percent FLOAT NOT NULL DEFAULT 0.0,
    total_pages INTEGER NOT NULL DEFAULT 0,
    processed_pages INTEGER NOT NULL DEFAULT 0,
    chunks_generated INTEGER NOT NULL DEFAULT 0,
    embeddings_generated INTEGER NOT NULL DEFAULT 0,
    ocr_applied BOOLEAN NOT NULL DEFAULT FALSE,
    chunking_strategy VARCHAR(50) NOT NULL DEFAULT 'SEMANTIC_HEADING_AWARE',
    embedding_provider VARCHAR(50) NOT NULL DEFAULT 'OPENAI',
    embedding_model VARCHAR(100) NOT NULL DEFAULT 'text-embedding-3-small',
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,
    error_message TEXT,
    error_details_json JSONB,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ingestion_job_status CHECK (
        status IN ('PENDING', 'EXTRACTING', 'OCR_PROCESSING', 'NORMALIZING', 
                   'CHUNKING', 'EMBEDDING', 'INDEXING', 'COMPLETED', 'FAILED', 'RETRYING')
    )
);

-- Composite & Performance Indexes
CREATE INDEX idx_ingestion_jobs_tenant_status ON ingestion_jobs(organization_id, status);
CREATE INDEX idx_ingestion_jobs_document ON ingestion_jobs(document_id, document_version_id);
CREATE INDEX idx_ingestion_jobs_created_at ON ingestion_jobs(created_at DESC);
```

#### Enhanced Metadata Mapping in `document_chunks`
During Phase 2.1 ingestion, generated chunks are persisted into `document_chunks` with enhanced metadata in `metadata_json`:
- `section_title`: Heading title extracted from the document hierarchy.
- `page_number`: 1-indexed document page where chunk originates.
- `token_count`: Accurate BPE token length.
- `character_count`: String character count.
- `checksum_sha256`: Cryptographic hash of the chunk text for deduplication.

---

### 3.14 Phase 2.2 — RAG Queries, Citations & Feedback Schema

#### 3.14.1 Full-Text Search Vector on `document_chunks`
To support Hybrid Sparse Retrieval alongside dense vector embeddings, `document_chunks` incorporates full-text search capabilities:
```sql
-- Generated tsvector column for English lexical indexing
ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS search_vector tsvector
    GENERATED ALWAYS AS (to_tsvector('english', coalesce(content, ''))) STORED;

-- GIN index for high-speed keyword matching
CREATE INDEX IF NOT EXISTS idx_document_chunks_search_vector ON document_chunks USING gin(search_vector);
```

#### 3.14.2 `rag_queries` Table
Logs all enterprise RAG interactions, tokens, latency, and grounded responses:
```sql
CREATE TABLE rag_queries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id UUID REFERENCES chat_sessions(id) ON DELETE SET NULL,
    query_text TEXT NOT NULL,
    normalized_query TEXT,
    response_text TEXT NOT NULL,
    confidence_score FLOAT NOT NULL DEFAULT 0.0,
    is_grounded BOOLEAN NOT NULL DEFAULT TRUE,
    dense_candidates_count INTEGER NOT NULL DEFAULT 0,
    sparse_candidates_count INTEGER NOT NULL DEFAULT 0,
    reranked_chunks_count INTEGER NOT NULL DEFAULT 0,
    retrieval_latency_ms FLOAT NOT NULL DEFAULT 0.0,
    generation_latency_ms FLOAT NOT NULL DEFAULT 0.0,
    total_latency_ms FLOAT NOT NULL DEFAULT 0.0,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    citations_json JSONB DEFAULT '[]'::jsonb,
    metadata_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rag_queries_org_created ON rag_queries(organization_id, created_at DESC);
CREATE INDEX idx_rag_queries_user ON rag_queries(user_id, created_at DESC);
CREATE INDEX idx_rag_queries_session ON rag_queries(session_id);
```

#### 3.14.3 `rag_feedbacks` Table
Captures human user evaluation and satisfaction signals:
```sql
CREATE TABLE rag_feedbacks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    query_id UUID NOT NULL REFERENCES rag_queries(id) ON DELETE CASCADE,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    is_helpful BOOLEAN NOT NULL DEFAULT TRUE,
    comment TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rag_feedbacks_query ON rag_feedbacks(query_id);
CREATE INDEX idx_rag_feedbacks_org ON rag_feedbacks(organization_id, created_at DESC);
```

---

### 3.15 Phase 2.3 — Assistant Workflows, Tasks, Approvals & Reports Schema

#### 3.15.1 `assistant_workflows` Table
Tracks agentic workflow execution plans, trigger sources, state progression, and context payloads:
```sql
CREATE TABLE assistant_workflows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id UUID REFERENCES chat_sessions(id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    trigger_type VARCHAR(50) NOT NULL DEFAULT 'CHAT',
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',
    current_step INTEGER NOT NULL DEFAULT 0,
    total_steps INTEGER NOT NULL DEFAULT 0,
    context_json JSONB DEFAULT '{}'::jsonb,
    error_message TEXT,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_workflow_status CHECK (
        status IN ('PENDING', 'RUNNING', 'WAITING_APPROVAL', 'COMPLETED', 'FAILED', 'CANCELLED')
    )
);

CREATE INDEX idx_assistant_workflows_tenant ON assistant_workflows(organization_id, status);
CREATE INDEX idx_assistant_workflows_user ON assistant_workflows(user_id, created_at DESC);
CREATE INDEX idx_assistant_workflows_session ON assistant_workflows(session_id);
```

#### 3.15.2 `assistant_tasks` Table
Tracks atomic DAG step nodes within a workflow:
```sql
CREATE TABLE assistant_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    workflow_id UUID NOT NULL REFERENCES assistant_workflows(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    tool_name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    input_parameters_json JSONB DEFAULT '{}'::jsonb,
    output_result_json JSONB DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',
    requires_approval BOOLEAN NOT NULL DEFAULT FALSE,
    approval_id UUID,
    execution_latency_ms FLOAT NOT NULL DEFAULT 0.0,
    error_message TEXT,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_task_status CHECK (
        status IN ('PENDING', 'RUNNING', 'WAITING_APPROVAL', 'COMPLETED', 'FAILED', 'SKIPPED')
    )
);

CREATE INDEX idx_assistant_tasks_workflow ON assistant_tasks(workflow_id, step_number);
CREATE INDEX idx_assistant_tasks_tenant ON assistant_tasks(organization_id, status);
```

#### 3.15.3 `assistant_approvals` Table
Captures Human-in-the-Loop review requests for destructive or policy-sensitive AI operations:
```sql
CREATE TABLE assistant_approvals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    workflow_id UUID REFERENCES assistant_workflows(id) ON DELETE CASCADE,
    task_id UUID REFERENCES assistant_tasks(id) ON DELETE CASCADE,
    action_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    payload_json JSONB DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',
    reviewed_by_id UUID REFERENCES users(id) ON DELETE SET NULL,
    reviewed_at TIMESTAMP WITH TIME ZONE,
    rejection_reason TEXT,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_approval_status CHECK (
        status IN ('PENDING', 'APPROVED', 'REJECTED', 'EXPIRED')
    )
);

CREATE INDEX idx_assistant_approvals_tenant ON assistant_approvals(organization_id, status);
CREATE INDEX idx_assistant_approvals_workflow ON assistant_approvals(workflow_id);
CREATE INDEX idx_assistant_approvals_user ON assistant_approvals(user_id, status);
```

#### 3.15.4 `assistant_reports` Table
Stores generated multi-format organizational summaries and executive reports:
```sql
CREATE TABLE assistant_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    report_type VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    format VARCHAR(50) NOT NULL DEFAULT 'MARKDOWN',
    content TEXT NOT NULL,
    metadata_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_report_format CHECK (
        format IN ('MARKDOWN', 'PDF', 'DOCX', 'JSON')
    )
);

CREATE INDEX idx_assistant_reports_tenant ON assistant_reports(organization_id, report_type);
CREATE INDEX idx_assistant_reports_user ON assistant_reports(user_id, created_at DESC);
```

---

### 3.16 Phase 2.4 — Knowledge Graph & Enterprise Intelligence Tables

The enterprise Knowledge Graph enables semantic relationship mapping, recursive multi-hop graph traversal, impact blast radius analysis, and expertise discovery.

#### 3.16.1 `kg_entities` Table
Stores unique organizational, operational, and knowledge nodes:
```sql
CREATE TABLE kg_entities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    properties_json JSONB DEFAULT '{}'::jsonb,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_entity_type CHECK (
        entity_type IN (
            'ORGANIZATION', 'DEPARTMENT', 'TEAM', 'EMPLOYEE',
            'DOCUMENT', 'POLICY', 'SOP', 'MEETING', 'REPORT', 'RESEARCH_PAPER',
            'PROJECT', 'TASK', 'MILESTONE', 'RISK', 'DECISION',
            'TECHNOLOGY', 'TOPIC'
        )
    )
);

CREATE INDEX idx_kg_entities_tenant_lookup ON kg_entities(organization_id, entity_type, is_deleted);
CREATE UNIQUE INDEX idx_kg_entities_tenant_unique ON kg_entities(organization_id, entity_type, name) WHERE (is_deleted = FALSE);
CREATE INDEX idx_kg_entities_properties ON kg_entities USING GIN (properties_json);
```

#### 3.16.2 `kg_relationships` Table
Stores directed, weighted semantic relations between entity nodes:
```sql
CREATE TABLE kg_relationships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    source_entity_id UUID NOT NULL REFERENCES kg_entities(id) ON DELETE CASCADE,
    target_entity_id UUID NOT NULL REFERENCES kg_entities(id) ON DELETE CASCADE,
    relation_type VARCHAR(100) NOT NULL,
    weight FLOAT NOT NULL DEFAULT 1.0,
    properties_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_relation_type CHECK (
        relation_type IN (
            'WORKS_IN', 'LEADS', 'PARTICIPATES_IN', 'AUTHORED',
            'CONTAINS', 'REFERENCES', 'APPLIES_TO', 'DEPENDS_ON',
            'DISCUSSED', 'EXPERT_IN', 'GOVERNED_BY', 'BLOCKS', 'REPORTS_TO'
        )
    ),
    CONSTRAINT chk_relationship_no_self_loop CHECK (source_entity_id <> target_entity_id)
);

CREATE INDEX idx_kg_rel_tenant_source ON kg_relationships(organization_id, source_entity_id, relation_type);
CREATE INDEX idx_kg_rel_tenant_target ON kg_relationships(organization_id, target_entity_id, relation_type);
CREATE UNIQUE INDEX idx_kg_rel_unique_edge ON kg_relationships(organization_id, source_entity_id, target_entity_id, relation_type);
```

---

### 3.17 Enterprise Intelligence & Analytics Schema (Phase 2.5)

#### 3.17.1 `analytics_snapshots` Table
Stores precomputed point-in-time analytical aggregations and Knowledge Health Score metrics:
```sql
CREATE TABLE analytics_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    snapshot_date DATE NOT NULL DEFAULT CURRENT_DATE,
    metric_category VARCHAR(50) NOT NULL,
    health_score INT,
    metrics_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_snapshot_health_score CHECK (health_score IS NULL OR (health_score >= 0 AND health_score <= 100))
);

CREATE INDEX idx_analytics_snapshots_tenant_date ON analytics_snapshots(organization_id, snapshot_date DESC);
CREATE INDEX idx_analytics_snapshots_category ON analytics_snapshots(organization_id, metric_category);
```

#### 3.17.2 `ai_recommendations` Table
Stores actionable, prioritized AI strategic recommendations:
```sql
CREATE TABLE ai_recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    category VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    impact_score FLOAT NOT NULL DEFAULT 5.0,
    effort_score FLOAT NOT NULL DEFAULT 3.0,
    priority_index FLOAT NOT NULL DEFAULT 2.5,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    action_payload JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_rec_status CHECK (status IN ('ACTIVE', 'APPLIED', 'DISMISSED')),
    CONSTRAINT chk_rec_category CHECK (category IN ('ARCHIVE', 'DEDUPLICATE', 'COVERAGE', 'OWNERSHIP', 'COLLABORATION', 'SECURITY'))
);

CREATE INDEX idx_recommendations_tenant_status ON ai_recommendations(organization_id, status, priority_index DESC);
```

#### 3.17.3 `detected_anomalies` Table
Stores operational anomaly detection events:
```sql
CREATE TABLE detected_anomalies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    metric_name VARCHAR(100) NOT NULL,
    anomaly_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL DEFAULT 'MEDIUM',
    description TEXT NOT NULL,
    deviation_score FLOAT NOT NULL DEFAULT 0.0,
    detected_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT chk_anomaly_severity CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL'))
);

CREATE INDEX idx_anomalies_tenant_time ON detected_anomalies(organization_id, detected_at DESC);
CREATE INDEX idx_anomalies_unresolved ON detected_anomalies(organization_id, severity) WHERE (resolved_at IS NULL);
```

---

### 3.18 Enterprise Integrations & Connectors Schema (Phase 3.1)

#### 3.18.1 `connectors` Table
Stores enterprise SaaS connector instances, authentication methods, encrypted credentials, synchronization settings, and operational health status:
```sql
CREATE TABLE connectors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    platform_type VARCHAR(50) NOT NULL,
    platform_category VARCHAR(50) NOT NULL,
    auth_type VARCHAR(50) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'CONFIGURED',
    config_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    encrypted_credentials TEXT,
    last_sync_at TIMESTAMP WITH TIME ZONE,
    last_sync_status VARCHAR(30),
    total_documents_synced INT NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_connector_status CHECK (
        status IN ('CONFIGURED', 'AUTHENTICATING', 'CONNECTED', 'SYNCING', 'HEALTHY', 'DEGRADED', 'ERROR', 'DISCONNECTED')
    ),
    CONSTRAINT chk_platform_category CHECK (
        platform_category IN ('CLOUD_STORAGE', 'DOCUMENTATION', 'COMMUNICATION', 'DEVELOPMENT', 'PROJECT_MANAGEMENT', 'CRM')
    ),
    CONSTRAINT chk_auth_type CHECK (
        auth_type IN ('OAUTH2', 'OPENID_CONNECT', 'PERSONAL_ACCESS_TOKEN', 'API_KEY', 'SERVICE_ACCOUNT')
    )
);

CREATE INDEX idx_connectors_tenant_platform ON connectors(organization_id, platform_type);
CREATE INDEX idx_connectors_tenant_status ON connectors(organization_id, status);
CREATE UNIQUE INDEX uq_connectors_org_name ON connectors(organization_id, name);
```

#### 3.18.2 `connector_sync_jobs` Table
Tracks asynchronous full and incremental synchronization batches, throughput counters, and execution runtimes:
```sql
CREATE TABLE connector_sync_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    connector_id UUID NOT NULL REFERENCES connectors(id) ON DELETE CASCADE,
    sync_mode VARCHAR(30) NOT NULL DEFAULT 'INCREMENTAL',
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    trigger_type VARCHAR(30) NOT NULL DEFAULT 'MANUAL',
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    duration_ms INT,
    documents_discovered INT NOT NULL DEFAULT 0,
    documents_added INT NOT NULL DEFAULT 0,
    documents_updated INT NOT NULL DEFAULT 0,
    documents_deleted INT NOT NULL DEFAULT 0,
    documents_skipped INT NOT NULL DEFAULT 0,
    documents_failed INT NOT NULL DEFAULT 0,
    error_summary TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_sync_mode CHECK (sync_mode IN ('FULL', 'INCREMENTAL', 'SCHEDULED', 'REAL_TIME')),
    CONSTRAINT chk_sync_job_status CHECK (status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED')),
    CONSTRAINT chk_trigger_type CHECK (trigger_type IN ('MANUAL', 'SCHEDULED', 'WEBHOOK'))
);

CREATE INDEX idx_sync_jobs_tenant_connector ON connector_sync_jobs(organization_id, connector_id, created_at DESC);
CREATE INDEX idx_sync_jobs_status ON connector_sync_jobs(organization_id, status);
```

#### 3.18.3 `connector_sync_logs` Table
Maintains detailed, immutable resource-level synchronization audit logs for provenance tracking and change verification:
```sql
CREATE TABLE connector_sync_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    connector_id UUID NOT NULL REFERENCES connectors(id) ON DELETE CASCADE,
    sync_job_id UUID REFERENCES connector_sync_jobs(id) ON DELETE CASCADE,
    external_document_id VARCHAR(255) NOT NULL,
    document_title VARCHAR(512) NOT NULL,
    source_url TEXT,
    action_taken VARCHAR(30) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'SUCCESS',
    error_detail TEXT,
    checksum VARCHAR(64),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_sync_log_action CHECK (action_taken IN ('ADDED', 'UPDATED', 'DELETED', 'SKIPPED', 'FAILED')),
    CONSTRAINT chk_sync_log_status CHECK (status IN ('SUCCESS', 'WARNING', 'FAILURE'))
);

CREATE INDEX idx_sync_logs_tenant_connector ON connector_sync_logs(organization_id, connector_id, created_at DESC);
CREATE INDEX idx_sync_logs_job ON connector_sync_logs(sync_job_id);
CREATE INDEX idx_sync_logs_external_doc ON connector_sync_logs(organization_id, connector_id, external_document_id);
```

---

### 3.19 Real-Time Collaboration, Team Workspaces & Knowledge Sharing (Phase 3.2)

#### 3.19.1 `workspaces` Table
Stores collaborative team workspaces (e.g., HR, Engineering, Legal, Marketing) within an organization:
```sql
CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(120) NOT NULL,
    slug VARCHAR(120) NOT NULL,
    description TEXT,
    avatar_color VARCHAR(30) DEFAULT '#4F46E5',
    is_private BOOLEAN NOT NULL DEFAULT FALSE,
    is_archived BOOLEAN NOT NULL DEFAULT FALSE,
    created_by_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_workspace_org_slug UNIQUE (organization_id, slug)
);

CREATE INDEX idx_workspaces_tenant ON workspaces(organization_id, is_archived);
CREATE INDEX idx_workspaces_slug ON workspaces(organization_id, slug);
```

#### 3.19.2 `workspace_members` Table
Stores memberships and granular RBAC roles for team members in each workspace:
```sql
CREATE TABLE workspace_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(30) NOT NULL DEFAULT 'MEMBER',
    joined_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_workspace_user UNIQUE (workspace_id, user_id),
    CONSTRAINT chk_workspace_member_role CHECK (role IN ('ADMIN', 'MEMBER', 'VIEWER', 'GUEST'))
);

CREATE INDEX idx_workspace_members_user ON workspace_members(user_id);
CREATE INDEX idx_workspace_members_workspace ON workspace_members(workspace_id, role);
```

#### 3.19.3 `document_comments` Table
Stores threaded comments and replies associated with specific documents:
```sql
CREATE TABLE document_comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    parent_comment_id UUID REFERENCES document_comments(id) ON DELETE CASCADE,
    author_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    page_number INT,
    highlight_text TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'OPEN',
    resolved_by_id UUID REFERENCES users(id) ON DELETE SET NULL,
    resolved_at TIMESTAMP WITH TIME ZONE,
    mentions_json JSONB NOT NULL DEFAULT '[]',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_comment_status CHECK (status IN ('OPEN', 'RESOLVED', 'ARCHIVED'))
);

CREATE INDEX idx_comments_doc ON document_comments(document_id, parent_comment_id, created_at ASC);
CREATE INDEX idx_comments_workspace ON document_comments(workspace_id, status);
CREATE INDEX idx_comments_author ON document_comments(author_id);
```

#### 3.19.4 `document_version_history` Table
Immutable historical version checkpoints for enterprise documents:
```sql
CREATE TABLE document_version_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    version_number INT NOT NULL,
    editor_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    change_summary TEXT NOT NULL,
    file_path VARCHAR(1024),
    file_size_bytes BIGINT,
    checksum VARCHAR(64),
    approval_status VARCHAR(30) NOT NULL DEFAULT 'APPROVED',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_doc_version UNIQUE (document_id, version_number),
    CONSTRAINT chk_approval_status CHECK (approval_status IN ('DRAFT', 'PENDING_REVIEW', 'APPROVED', 'REJECTED'))
);

CREATE INDEX idx_version_history_doc ON document_version_history(document_id, version_number DESC);
```

#### 3.19.5 `collaboration_activities` Table
Real-time workspace activity feed audit log:
```sql
CREATE TABLE collaboration_activities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    actor_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_type VARCHAR(60) NOT NULL,
    entity_id UUID NOT NULL,
    entity_type VARCHAR(60) NOT NULL,
    entity_title VARCHAR(512),
    description TEXT NOT NULL,
    metadata_json JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_activity_type CHECK (activity_type IN (
        'DOCUMENT_UPLOAD', 'DOCUMENT_UPDATE', 'COMMENT_ADDED',
        'REPLY_ADDED', 'USER_MENTION', 'PROJECT_CREATED',
        'MEMBER_JOINED', 'AI_SUMMARY_GENERATED', 'DISCUSSION_RESOLVED', 'VERSION_CHECKPOINT'
    ))
);

CREATE INDEX idx_activities_workspace ON collaboration_activities(workspace_id, created_at DESC);
CREATE INDEX idx_activities_actor ON collaboration_activities(actor_id, created_at DESC);
```

---

### 3.20 Phase 3.3 — Enterprise Security, Compliance, Governance & Data Protection Schema

#### 3.20.1 `security_mfa_credentials` Table
Maintains encrypted TOTP shared secrets and backup recovery codes:
```sql
CREATE TABLE security_mfa_credentials (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    secret_key VARCHAR(255) NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    backup_codes JSONB NOT NULL DEFAULT '[]',
    failed_attempts INT NOT NULL DEFAULT 0,
    last_verified_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_mfa_user UNIQUE (user_id)
);

CREATE INDEX idx_mfa_user ON security_mfa_credentials(user_id);
```

#### 3.20.2 `security_audit_logs` Table
Immutable enterprise audit log trail recording all security, authorization, and data access events:
```sql
CREATE TABLE security_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(80) NOT NULL,
    resource VARCHAR(80) NOT NULL,
    resource_id VARCHAR(255),
    ip_address VARCHAR(45) NOT NULL DEFAULT '127.0.0.1',
    user_agent VARCHAR(512),
    status VARCHAR(30) NOT NULL DEFAULT 'SUCCESS',
    details JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_audit_status CHECK (status IN ('SUCCESS', 'FAILURE', 'DENIED'))
);

CREATE INDEX idx_sec_audit_org_created ON security_audit_logs(organization_id, created_at DESC);
CREATE INDEX idx_sec_audit_action ON security_audit_logs(action, created_at DESC);
CREATE INDEX idx_sec_audit_user ON security_audit_logs(user_id, created_at DESC);
```

#### 3.20.3 `security_data_classifications` Table
Document data classification metadata, detected PII entities, and protection policies:
```sql
CREATE TABLE security_data_classifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    classification_level VARCHAR(30) NOT NULL DEFAULT 'INTERNAL',
    detected_pii_entities JSONB NOT NULL DEFAULT '[]',
    pii_count INT NOT NULL DEFAULT 0,
    confidence_score FLOAT NOT NULL DEFAULT 1.0,
    scan_status VARCHAR(30) NOT NULL DEFAULT 'COMPLETED',
    scanned_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_data_classification_doc UNIQUE (document_id),
    CONSTRAINT chk_classification_level CHECK (classification_level IN ('PUBLIC', 'INTERNAL', 'CONFIDENTIAL', 'RESTRICTED'))
);

CREATE INDEX idx_data_class_org ON security_data_classifications(organization_id, classification_level);
```

#### 3.20.4 `security_ai_governance_logs` Table
Inference auditing, prompt safety evaluations, token accountability, and guardrail flags:
```sql
CREATE TABLE security_ai_governance_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    session_id VARCHAR(255),
    prompt_text TEXT NOT NULL,
    response_text TEXT,
    model_name VARCHAR(100) NOT NULL,
    retrieved_sources JSONB NOT NULL DEFAULT '[]',
    guardrail_status VARCHAR(30) NOT NULL DEFAULT 'PASSED',
    guardrail_flags JSONB NOT NULL DEFAULT '[]',
    token_usage INT NOT NULL DEFAULT 0,
    latency_ms FLOAT NOT NULL DEFAULT 0.0,
    user_feedback VARCHAR(30),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_ai_gov_org ON security_ai_governance_logs(organization_id, created_at DESC);
CREATE INDEX idx_ai_gov_guardrail ON security_ai_governance_logs(guardrail_status);
```

#### 3.20.5 `security_compliance_policies` Table
Regulatory framework readiness controls and status (GDPR, ISO 27001, SOC 2, HIPAA):
```sql
CREATE TABLE security_compliance_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    standard VARCHAR(40) NOT NULL,
    control_key VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'COMPLIANT',
    score INT NOT NULL DEFAULT 100,
    last_evaluated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_compliance_control UNIQUE (organization_id, standard, control_key),
    CONSTRAINT chk_compliance_standard CHECK (standard IN ('GDPR', 'ISO_27001', 'SOC_2', 'HIPAA'))
);

CREATE INDEX idx_compliance_org_standard ON security_compliance_policies(organization_id, standard);
```

#### 3.20.6 `security_data_retention_rules` Table
Automated asset retention and purging policies per organizational resource type:
```sql
CREATE TABLE security_data_retention_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    resource_type VARCHAR(60) NOT NULL,
    retention_days INT NOT NULL DEFAULT 365,
    action_on_expiry VARCHAR(30) NOT NULL DEFAULT 'ARCHIVE',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_retention_resource UNIQUE (organization_id, resource_type)
);
```

#### 3.20.7 `security_erasure_requests` Table
GDPR Article 17 "Right to Erasure" tracking and immutable certificate generation:
```sql
CREATE TABLE security_erasure_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    requester_id UUID REFERENCES users(id) ON DELETE SET NULL,
    target_user_id UUID NOT NULL,
    target_email VARCHAR(255) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'COMPLETED',
    reason TEXT,
    anonymized_assets_count INT NOT NULL DEFAULT 0,
    certificate_hash VARCHAR(64) NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_erasure_org ON security_erasure_requests(organization_id, created_at DESC);
```

#### 3.20.8 `security_threat_alerts` Table
Automated security anomaly and threat monitoring alerts:
```sql
CREATE TABLE security_threat_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    alert_type VARCHAR(80) NOT NULL,
    severity VARCHAR(20) NOT NULL DEFAULT 'MEDIUM',
    description TEXT NOT NULL,
    source_ip VARCHAR(45) NOT NULL DEFAULT '127.0.0.1',
    resolved BOOLEAN NOT NULL DEFAULT FALSE,
    triggered_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_alert_severity CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL'))
);

CREATE INDEX idx_threat_alerts_org ON security_threat_alerts(organization_id, resolved, triggered_at DESC);
```

---

## 3.21 Phase 3.4 — Workflow Automation, Notifications & Event-Driven Intelligence Tables

### 3.21.1 `workflows` Table
Core workflow definitions and event trigger bindings:
```sql
CREATE TABLE workflows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    trigger_type VARCHAR(50) NOT NULL DEFAULT 'EVENT', -- 'EVENT', 'SCHEDULE', 'MANUAL'
    event_pattern VARCHAR(120),                       -- e.g. 'document.uploaded', 'user.registered'
    cron_expression VARCHAR(60),                      -- e.g. '0 9 * * 1'
    condition_rules JSONB DEFAULT '{}'::jsonb,        -- predicate filter rules
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_workflow_trigger CHECK (trigger_type IN ('EVENT', 'SCHEDULE', 'MANUAL'))
);

CREATE INDEX idx_workflows_org_active ON workflows(organization_id, is_active);
CREATE INDEX idx_workflows_event_pattern ON workflows(organization_id, event_pattern) WHERE is_active = TRUE;
```

### 3.21.2 `workflow_steps` Table
Ordered DAG action steps comprising a workflow:
```sql
CREATE TABLE workflow_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workflow_id UUID NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
    step_order INT NOT NULL DEFAULT 1,
    action_type VARCHAR(60) NOT NULL,                 -- 'AI_SUMMARIZE', 'AI_SUGGEST_REVIEWER', 'REQUIRE_APPROVAL', 'NOTIFY', 'DOCUMENT_ACTION'
    configuration JSONB NOT NULL DEFAULT '{}'::jsonb, -- Action specific parameters
    depends_on_step_id UUID REFERENCES workflow_steps(id) ON DELETE SET NULL,
    timeout_seconds INT NOT NULL DEFAULT 300,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_workflow_step_order UNIQUE (workflow_id, step_order)
);

CREATE INDEX idx_workflow_steps_order ON workflow_steps(workflow_id, step_order);
```

### 3.21.3 `workflow_executions` Table
Historical execution runs of workflows triggered by events, schedules, or manual invocations:
```sql
CREATE TABLE workflow_executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workflow_id UUID NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    triggered_by_event_id VARCHAR(100),
    status VARCHAR(40) NOT NULL DEFAULT 'RUNNING',    -- 'RUNNING', 'WAITING_APPROVAL', 'COMPLETED', 'FAILED', 'CANCELLED'
    current_step_order INT NOT NULL DEFAULT 1,
    input_payload JSONB DEFAULT '{}'::jsonb,
    output_payload JSONB DEFAULT '{}'::jsonb,
    error_details TEXT,
    duration_ms FLOAT DEFAULT 0.0,
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT chk_execution_status CHECK (status IN ('RUNNING', 'WAITING_APPROVAL', 'COMPLETED', 'FAILED', 'CANCELLED'))
);

CREATE INDEX idx_executions_org_status ON workflow_executions(organization_id, status, started_at DESC);
CREATE INDEX idx_executions_workflow ON workflow_executions(workflow_id, started_at DESC);
```

### 3.21.4 `workflow_execution_steps` Table
Detailed execution telemetry per individual action step in a run:
```sql
CREATE TABLE workflow_execution_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID NOT NULL REFERENCES workflow_executions(id) ON DELETE CASCADE,
    step_id UUID NOT NULL REFERENCES workflow_steps(id) ON DELETE CASCADE,
    status VARCHAR(40) NOT NULL DEFAULT 'PENDING',    -- 'PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'SKIPPED'
    input_payload JSONB DEFAULT '{}'::jsonb,
    output_payload JSONB DEFAULT '{}'::jsonb,
    error_message TEXT,
    duration_ms FLOAT DEFAULT 0.0,
    executed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_exec_steps_execution ON workflow_execution_steps(execution_id);
```

### 3.21.5 `workflow_approvals` Table
Human-in-the-loop approval tickets gating sensitive workflow transitions:
```sql
CREATE TABLE workflow_approvals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID NOT NULL REFERENCES workflow_executions(id) ON DELETE CASCADE,
    step_id UUID REFERENCES workflow_steps(id) ON DELETE SET NULL,
    requester_id UUID REFERENCES users(id) ON DELETE SET NULL,
    approver_id UUID REFERENCES users(id) ON DELETE SET NULL,
    approver_role VARCHAR(50) DEFAULT 'OrgAdmin',
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',    -- 'PENDING', 'APPROVED', 'REJECTED', 'EXPIRED'
    decision_comments TEXT,
    requested_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    responded_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT chk_approval_status CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'EXPIRED'))
);

CREATE INDEX idx_approvals_user_status ON workflow_approvals(approver_id, status);
CREATE INDEX idx_approvals_execution ON workflow_approvals(execution_id);
```

### 3.21.6 `notifications` Table
Multi-channel notification delivery records and user inbox items:
```sql
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    channel VARCHAR(30) NOT NULL DEFAULT 'IN_APP',    -- 'IN_APP', 'EMAIL', 'SLACK', 'TEAMS'
    priority VARCHAR(20) NOT NULL DEFAULT 'NORMAL',   -- 'LOW', 'NORMAL', 'HIGH', 'CRITICAL'
    category VARCHAR(40) NOT NULL DEFAULT 'WORKFLOW', -- 'WORKFLOW', 'APPROVAL', 'DOCUMENT', 'AI', 'SECURITY', 'SYSTEM'
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMP WITH TIME ZONE,
    link_url VARCHAR(500),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_notifications_user_read ON notifications(user_id, is_read, created_at DESC);
CREATE INDEX idx_notifications_org ON notifications(organization_id, created_at DESC);
```

### 3.21.7 `notification_preferences` Table
Granular user opt-in/opt-out matrix per channel and category:
```sql
CREATE TABLE notification_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    channel VARCHAR(30) NOT NULL,                     -- 'IN_APP', 'EMAIL', 'SLACK', 'TEAMS'
    category VARCHAR(40) NOT NULL,                    -- 'WORKFLOW', 'APPROVAL', 'DOCUMENT', 'AI', 'SECURITY', 'SYSTEM'
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_user_channel_category UNIQUE (user_id, channel, category)
);

CREATE INDEX idx_notification_prefs_user ON notification_preferences(user_id);
```

### 3.21.8 `workflow_templates` Table
Pre-configured reusable enterprise automation patterns:
```sql
CREATE TABLE workflow_templates (
    id VARCHAR(80) PRIMARY KEY,                       -- e.g. 'tpl-doc-approval'
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(50) NOT NULL,                    -- 'GOVERNANCE', 'AI', 'REPORTING', 'SECURITY'
    trigger_type VARCHAR(50) NOT NULL DEFAULT 'EVENT',
    event_pattern VARCHAR(120),
    steps_definition JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_system_template BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

---

## 3.22 Plugin SDK & Extension Framework Schema

### 3.22.1 `plugins` Table
Master registry of all marketplace catalog and enterprise plugins:
```sql
CREATE TABLE plugins (
    id VARCHAR(100) PRIMARY KEY,                      -- e.g. 'ai-anthropic-claude'
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(50) NOT NULL,                    -- 'AI', 'INTEGRATION', 'WORKFLOW', 'UI', 'ANALYTICS'
    developer VARCHAR(150) NOT NULL,
    current_version VARCHAR(30) NOT NULL DEFAULT '1.0.0',
    verification_tier VARCHAR(30) NOT NULL DEFAULT 'COMMUNITY', -- 'VERIFIED', 'COMMUNITY', 'INTERNAL'
    rating NUMERIC(3, 2) NOT NULL DEFAULT 5.00,
    installs_count INTEGER NOT NULL DEFAULT 0,
    is_public BOOLEAN NOT NULL DEFAULT TRUE,
    icon_url VARCHAR(500),
    documentation_url VARCHAR(500),
    source_repository VARCHAR(500),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_plugins_category ON plugins(category);
CREATE INDEX idx_plugins_tier ON plugins(verification_tier);
```

### 3.22.2 `plugin_manifests` Table
Versioned semantic configuration, capability permissions, and hook definitions:
```sql
CREATE TABLE plugin_manifests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plugin_id VARCHAR(100) NOT NULL REFERENCES plugins(id) ON DELETE CASCADE,
    version VARCHAR(30) NOT NULL,
    manifest_json JSONB NOT NULL,
    min_keep_version VARCHAR(30) NOT NULL DEFAULT '3.0.0',
    max_keep_version VARCHAR(30) NOT NULL DEFAULT '3.9.9',
    entry_point VARCHAR(255) NOT NULL,
    permissions JSONB NOT NULL DEFAULT '[]'::jsonb,
    event_hooks JSONB NOT NULL DEFAULT '[]'::jsonb,
    configuration_schema JSONB NOT NULL DEFAULT '{}'::jsonb,
    checksum_sha256 VARCHAR(64) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_plugin_manifest_version UNIQUE (plugin_id, version)
);

CREATE INDEX idx_plugin_manifests_lookup ON plugin_manifests(plugin_id, version);
```

### 3.22.3 `plugin_installations` Table
Tenant-specific installation and lifecycle state:
```sql
CREATE TABLE plugin_installations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    plugin_id VARCHAR(100) NOT NULL REFERENCES plugins(id) ON DELETE CASCADE,
    version VARCHAR(30) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',     -- 'ACTIVE', 'INACTIVE', 'ERROR', 'PAUSED'
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    configuration JSONB NOT NULL DEFAULT '{}'::jsonb,
    installed_by UUID NOT NULL REFERENCES users(id) ON DELETE SET NULL,
    installed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_org_plugin_installation UNIQUE (organization_id, plugin_id)
);

CREATE INDEX idx_plugin_installations_org ON plugin_installations(organization_id, status);
```

### 3.22.4 `plugin_permissions` Table
Granular granted capabilities per tenant installation:
```sql
CREATE TABLE plugin_permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    installation_id UUID NOT NULL REFERENCES plugin_installations(id) ON DELETE CASCADE,
    permission VARCHAR(80) NOT NULL,                  -- 'Documents.Read', 'AI.Query', etc.
    is_granted BOOLEAN NOT NULL DEFAULT TRUE,
    granted_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    granted_by UUID REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT uq_installation_permission UNIQUE (installation_id, permission)
);

CREATE INDEX idx_plugin_permissions_inst ON plugin_permissions(installation_id);
```

### 3.22.5 `plugin_event_hooks` Table
Runtime event subscriptions bound to active installations:
```sql
CREATE TABLE plugin_event_hooks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    installation_id UUID NOT NULL REFERENCES plugin_installations(id) ON DELETE CASCADE,
    event_topic VARCHAR(120) NOT NULL,                -- e.g. 'document.uploaded'
    handler_method VARCHAR(120) NOT NULL DEFAULT 'on_event',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_installation_event UNIQUE (installation_id, event_topic)
);

CREATE INDEX idx_plugin_event_hooks_topic ON plugin_event_hooks(event_topic, is_active);
```

### 3.22.6 `plugin_execution_logs` Table
Audit trail and sandbox execution telemetry:
```sql
CREATE TABLE plugin_execution_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    installation_id UUID REFERENCES plugin_installations(id) ON DELETE SET NULL,
    plugin_id VARCHAR(100) NOT NULL,
    action VARCHAR(120) NOT NULL,
    status VARCHAR(30) NOT NULL,                      -- 'SUCCESS', 'ERROR', 'TIMEOUT'
    duration_ms NUMERIC(10, 2) NOT NULL DEFAULT 0.0,
    triggered_by VARCHAR(50) NOT NULL DEFAULT 'direct_api', -- 'direct_api', 'event_hook', 'scheduled'
    error_message TEXT,
    payload_preview JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_plugin_logs_org ON plugin_execution_logs(organization_id, created_at DESC);
CREATE INDEX idx_plugin_logs_status ON plugin_execution_logs(plugin_id, status);
```







---

## 3.23 Phase 3.6 — Production Infrastructure & Operations Tables

Specification Reference: `devdocs/p3/p3.6.txt` (Chapters 1–20)  
Architect: Member 1 | Implementer: Member 2  

### 3.23.1 `system_deployments` Table
Tracks rolling, blue-green, and canary deployments with automated rollback tracking:
```sql
CREATE TABLE system_deployments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deployment_id VARCHAR(100) NOT NULL UNIQUE,
    service_name VARCHAR(100) NOT NULL DEFAULT 'all',  -- 'all', 'keep-backend-api', 'keep-frontend', etc.
    version VARCHAR(50) NOT NULL,
    strategy VARCHAR(50) NOT NULL DEFAULT 'ROLLING',   -- 'ROLLING', 'BLUE_GREEN', 'CANARY'
    environment VARCHAR(50) NOT NULL DEFAULT 'production',
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',     -- 'PENDING', 'IN_PROGRESS', 'SUCCESS', 'FAILED', 'ROLLED_BACK'
    rollback_version VARCHAR(50),
    auto_rollback_on_failure BOOLEAN NOT NULL DEFAULT TRUE,
    deployed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_system_deployments_env_status ON system_deployments(environment, status);
CREATE INDEX idx_system_deployments_started ON system_deployments(started_at DESC);
```

### 3.23.2 `system_backups` Table
Disaster recovery snapshot inventory, storage paths, RPO tracking, and checksum verification:
```sql
CREATE TABLE system_backups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    backup_name VARCHAR(120) NOT NULL UNIQUE,
    backup_type VARCHAR(50) NOT NULL DEFAULT 'DATABASE', -- 'DATABASE', 'FULL', 'OBJECT_STORAGE', 'WAL'
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',        -- 'PENDING', 'RUNNING', 'COMPLETED', 'FAILED', 'VERIFIED'
    size_bytes BIGINT NOT NULL DEFAULT 0,
    storage_location VARCHAR(255) NOT NULL,
    rpo_drift_seconds INTEGER NOT NULL DEFAULT 0,
    checksum_sha256 VARCHAR(64),
    notes TEXT,
    verified_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_system_backups_status ON system_backups(status);
CREATE INDEX idx_system_backups_created ON system_backups(created_at DESC);
```

### 3.23.3 `system_health_snapshots` Table
Periodic high-water mark telemetry and composite subsystem health records:
```sql
CREATE TABLE system_health_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    status VARCHAR(50) NOT NULL DEFAULT 'HEALTHY',       -- 'HEALTHY', 'DEGRADED', 'CRITICAL'
    cpu_percent NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    memory_percent NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    disk_percent NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    active_requests INTEGER NOT NULL DEFAULT 0,
    subsystems JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_system_health_created ON system_health_snapshots(created_at DESC);
```

### 3.23.4 `system_audit_logs` Table
Centralized operational diagnostic and security audit event store:
```sql
CREATE TABLE system_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_name VARCHAR(100) NOT NULL,
    severity VARCHAR(30) NOT NULL DEFAULT 'INFO',        -- 'INFO', 'WARN', 'ERROR', 'FATAL'
    message TEXT NOT NULL,
    trace_id VARCHAR(100),
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_system_audit_service_severity ON system_audit_logs(service_name, severity);
CREATE INDEX idx_system_audit_trace ON system_audit_logs(trace_id);
CREATE INDEX idx_system_audit_created ON system_audit_logs(created_at DESC);
```

---

## 3.24 Phase 3.7 — Production Release & Security Audit Tables

Specification Reference: `devdocs/p3/p3.7.txt` (Chapters 1–20)  
Architect: Member 1 | Implementer: Member 2  

### 3.24.1 `production_releases` Table
Immutable historical catalog of production releases, semantic versions, Git commit references, pre-flight readiness scores, and deployment manifests:
```sql
CREATE TABLE production_releases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    release_id VARCHAR(100) NOT NULL UNIQUE,
    version VARCHAR(50) NOT NULL,                      -- e.g. '1.0.0'
    release_tag VARCHAR(50) NOT NULL,                  -- e.g. 'v1.0.0'
    git_commit VARCHAR(50) NOT NULL,
    changelog TEXT NOT NULL,
    environment VARCHAR(50) NOT NULL DEFAULT 'production',
    status VARCHAR(50) NOT NULL DEFAULT 'COMPLETED',   -- 'PENDING', 'DEPLOYING', 'COMPLETED', 'FAILED', 'ROLLED_BACK'
    preflight_score NUMERIC(4, 2) NOT NULL DEFAULT 1.0,
    artifacts_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    deployed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_releases_version ON production_releases(version);
CREATE INDEX idx_releases_tag ON production_releases(release_tag);
CREATE INDEX idx_releases_created ON production_releases(created_at DESC);
```

### 3.24.2 `release_checklists` Table
Granular pre-flight verification items evaluated prior to release deployment:
```sql
CREATE TABLE release_checklists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    release_id VARCHAR(100) NOT NULL REFERENCES production_releases(release_id) ON DELETE CASCADE,
    check_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,                     -- 'PERSISTENCE', 'CACHE', 'STORAGE', 'AI_INFRA', 'GOVERNANCE'
    status VARCHAR(50) NOT NULL DEFAULT 'PASSED',      -- 'PASSED', 'FAILED', 'WARNING', 'SKIPPED'
    score NUMERIC(4, 2) NOT NULL DEFAULT 1.0,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    verified_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_checklist_release_cat ON release_checklists(release_id, category);
CREATE INDEX idx_checklist_verified ON release_checklists(verified_at DESC);
```

### 3.24.3 `security_audit_records` Table
Point-in-time compliance benchmarks, OWASP Top 10 control ratings, and vulnerability assessments:
```sql
CREATE TABLE security_audit_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audit_type VARCHAR(80) NOT NULL DEFAULT 'OWASP_TOP_10',
    compliance_standard VARCHAR(100) NOT NULL DEFAULT 'OWASP_TOP_10_AND_LLM_TOP_10',
    total_controls INTEGER NOT NULL DEFAULT 10,
    passed_controls INTEGER NOT NULL DEFAULT 10,
    failed_controls INTEGER NOT NULL DEFAULT 0,
    overall_score NUMERIC(5, 2) NOT NULL DEFAULT 100.0,
    controls_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    findings_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    auditor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_security_audit_score ON security_audit_records(overall_score DESC);
CREATE INDEX idx_security_audit_created ON security_audit_records(created_at DESC);
```



---

### 3.25 Phase 4.2 — Agent Runtime Executions & Graph Checkpoints

#### Table: `agent_executions`
Durable execution ledger tracking business-level agent tasks, lifecycle transitions, idempotency, timing metrics, and sanitized outcomes.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal surrogate primary key |
| `execution_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Public stable execution identifier (`exec_*`) |
| `task_id` | `VARCHAR(128)` | NOT NULL, INDEX | Logical task identifier shared across retries |
| `agent_id` | `VARCHAR(64)` | NOT NULL, INDEX | Registered KEEP agent identifier |
| `agent_version` | `VARCHAR(32)` | NOT NULL | Semantic version captured at submission time |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Verified organization/tenant boundary |
| `requested_by` | `VARCHAR(128)` | NOT NULL, INDEX | Verified principal user ID |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `PENDING`, `RUNNING`, `SUCCEEDED`, `FAILED`, `TIMED_OUT`, `CANCELLED` |
| `mode` | `VARCHAR(16)` | NOT NULL | `sync` or `async` |
| `goal` | `TEXT` | NOT NULL | Validated user goal |
| `input_json` | `JSONB` | NOT NULL | Validated structured request input |
| `input_ref` | `VARCHAR(256)` | NULL | Optional external storage reference |
| `result_json` | `JSONB` | NULL | Validated `AgentResult` payload |
| `result_ref` | `VARCHAR(256)` | NULL | Optional external result reference |
| `error_code` | `VARCHAR(128)` | NULL | Machine-readable failure category |
| `error_message` | `VARCHAR(512)` | NULL | Sanitized, secret-safe error summary |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | End-to-end distributed tracing ID |
| `attempt_number` | `INTEGER` | NOT NULL, DEFAULT 1 | Monotonic retry attempt counter |
| `parent_execution_id` | `VARCHAR(128)` | NULL, INDEX | Prior execution ID for linked retry lineage |
| `idempotency_key` | `VARCHAR(128)` | NULL | Client-supplied idempotency key |
| `request_fingerprint` | `VARCHAR(64)` | NULL | SHA-256 canonical request fingerprint |
| `cancel_requested` | `BOOLEAN` | NOT NULL, DEFAULT FALSE | Cooperative cancellation request flag |
| `cancel_requested_at` | `TIMESTAMPTZ` | NULL | Timestamp when cancellation was requested |
| `started_at` | `TIMESTAMPTZ` | NULL | Actual worker start timestamp |
| `completed_at` | `TIMESTAMPTZ` | NULL | Immutable terminal-state timestamp |
| `deadline_at` | `TIMESTAMPTZ` | NULL | Enforced execution deadline |
| `duration_ms` | `INTEGER` | NULL | Execution duration in milliseconds |
| `queue_wait_ms` | `INTEGER` | NULL | Queue latency before start in milliseconds |
| `checkpoint_thread_id` | `VARCHAR(128)` | NULL | Scoped LangGraph checkpoint thread identifier |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` audit columns |

- **Constraints & Indexes:**
  - `uq_agent_exec_idempotency`: `UNIQUE (tenant_id, requested_by, idempotency_key)`
  - `idx_agent_exec_tenant_status`: `(tenant_id, status)`
  - `idx_agent_exec_tenant_created`: `(tenant_id, created_at)`

#### Table: `agent_checkpoints`
Stores LangGraph graph state snapshots scoped strictly by tenant and execution ID (separate from business authorization records per ADR-073).

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `checkpoint_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique checkpoint identifier (`chk_*`) |
| `execution_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owning execution identifier |
| `thread_id` | `VARCHAR(128)` | NOT NULL, INDEX | Scoped graph thread identifier |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `step_name` | `VARCHAR(128)` | NOT NULL | Graph node/step name |
| `step_number` | `INTEGER` | NOT NULL | Monotonic step index |
| `state_json` | `JSONB` | NOT NULL | Serialized graph state snapshot |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` columns |



---

### 3.26 Multi-Agent Workflow Orchestration Tables (Phase 4.3)

#### Table: `agent_workflow_executions`
Stores durable business-level orchestration records for multi-agent workflows separately from individual Phase 4.2 `agent_executions`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `workflow_execution_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | External workflow execution identifier (`wfexec_*`) |
| `workflow_id` | `VARCHAR(64)` | NOT NULL, INDEX | Approved workflow identifier |
| `workflow_version` | `VARCHAR(32)` | NOT NULL | Pinned semantic version of workflow definition |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary (`organization_id`) |
| `requested_by` | `VARCHAR(128)` | NOT NULL, INDEX | Authenticated KEEP user ID |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `PENDING`, `RUNNING`, `SUCCEEDED`, `PARTIALLY_SUCCEEDED`, `FAILED`, `CANCELLED`, `TIMED_OUT` |
| `mode` | `VARCHAR(16)` | NOT NULL | `sync` or `async` |
| `goal` | `TEXT` | NOT NULL | Complex multi-agent goal |
| `input_json` | `JSONB` | NOT NULL | Validated structured workflow input |
| `result_json` | `JSONB` | NULL | Aggregated final or partial result payload |
| `result_ref` | `VARCHAR(256)` | NULL | Optional reference to externalized result artifact |
| `warnings_json` | `JSONB` | NOT NULL | Structured workflow-level warnings |
| `error_code` | `VARCHAR(128)` | NULL | Sanitized workflow-level error code |
| `error_message` | `VARCHAR(512)` | NULL | Sanitized workflow-level error summary |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | Shared trace correlation ID across workflow & child agent executions |
| `idempotency_key` | `VARCHAR(128)` | NULL | Scoped idempotency key `(tenant_id, requested_by, idempotency_key)` |
| `request_fingerprint` | `VARCHAR(64)` | NULL | SHA-256 request fingerprint for conflict detection |
| `checkpoint_ref` | `VARCHAR(128)` | NULL | Latest scoped graph checkpoint thread/ID reference |
| `cancel_requested` | `BOOLEAN` | NOT NULL, DEFAULT `false` | Cooperative cancellation signal |
| `started_at` / `completed_at` / `deadline_at` | `TIMESTAMPTZ` | NULL | Lifecycle timestamps |
| `duration_ms` | `INTEGER` | NULL | Total workflow runtime in milliseconds |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` columns |

- **Unique Constraints & Indexes:**
  - `uq_agent_wf_exec_idempotency`: `UNIQUE (tenant_id, requested_by, idempotency_key)`
  - `idx_agent_wf_exec_tenant_status`: `(tenant_id, status)`
  - `idx_agent_wf_exec_tenant_created`: `(tenant_id, created_at)`

#### Table: `agent_workflow_steps`
Links each orchestrated graph node execution to its corresponding Phase 4.2 `agent_executions.execution_id`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `step_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique step record identifier (`wfstep_*`) |
| `workflow_execution_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent workflow execution identifier |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `node_name` | `VARCHAR(128)` | NOT NULL | Graph node identifier (e.g. `retrieve`, `extract_decisions`) |
| `agent_id` | `VARCHAR(64)` | NOT NULL | Invoked Phase 4.1 registered agent ID |
| `agent_execution_id` | `VARCHAR(128)` | NOT NULL, INDEX | Linked Phase 4.2 `agent_executions.execution_id` |
| `role` | `VARCHAR(32)` | NOT NULL | `required` or `optional` |
| `status` | `VARCHAR(32)` | NOT NULL | Individual step outcome (`SUCCEEDED`, `FAILED`, `TIMED_OUT`, `CANCELLED`) |
| `attempt_number` | `INTEGER` | NOT NULL, DEFAULT `1` | Attempt index |
| `duration_ms` | `INTEGER` | NULL | Step duration in milliseconds |
| `error_code` | `VARCHAR(128)` | NULL | Sanitized step failure code if failed |
| `started_at` / `completed_at` | `TIMESTAMPTZ` | NULL | Step execution timestamps |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` columns |

- **Indexes:**
  - `idx_agent_wf_step_exec_tenant`: `(workflow_execution_id, tenant_id)`



---

### 3.27 Multi-Agent Planning & Reasoning Tables (Phase 4.4)

#### Table: `agent_plans`
Stores top-level multi-agent execution plans separately from Phase 4.2 agent executions and Phase 4.3 workflow executions.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `plan_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | External plan identifier (`plan_*`) |
| `current_version` | `INTEGER` | NOT NULL, DEFAULT `1` | Active revision number |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary (`organization_id`) |
| `requested_by` | `VARCHAR(128)` | NOT NULL, INDEX | Authenticated KEEP user ID |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `draft`, `validated`, `approval_required`, `clarification_required`, `rejected`, `submitted` |
| `goal_text` | `TEXT` | NOT NULL | Original natural-language goal |
| `goal_json` | `JSONB` | NOT NULL | Structured `GoalSpec` payload |
| `input_json` | `JSONB` | NOT NULL | Structured caller context/input payload |
| `execution_layers_json` | `JSONB` | NOT NULL | Topologically grouped parallel task layers |
| `validation_findings_json` | `JSONB` | NOT NULL | Latest validation findings list |
| `approval_required` | `BOOLEAN` | NOT NULL, DEFAULT `false` | Fail-closed HITL gate flag |
| `approval_reasons_json` | `JSONB` | NOT NULL | Reasons approval is required |
| `clarification_questions_json` | `JSONB` | NOT NULL | Questions returned for ambiguous requests |
| `policy_version` | `VARCHAR(32)` | NOT NULL | Planning policy version applied |
| `max_steps` / `max_replans` / `replan_count` | `INTEGER` | NOT NULL | Bounded execution & replanning budgets |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | Trace correlation ID shared into Phase 4.3 & 4.2 |
| `source_request_id` | `VARCHAR(128)` | NULL | Originating HTTP request ID |
| `workflow_execution_id` | `VARCHAR(128)` | NULL, INDEX | Linked Phase 4.3 `agent_workflow_executions.workflow_execution_id` |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` columns |

#### Table: `agent_plan_revisions`
Stores immutable historical snapshots of every plan version and its validation findings.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `revision_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique revision ID (`planrev_*`) |
| `plan_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owning plan identifier |
| `version` | `INTEGER` | NOT NULL | Monotonic revision version |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `status` | `VARCHAR(32)` | NOT NULL | Plan status at this revision |
| `revision_reason` | `VARCHAR(512)` | NOT NULL | Why this revision was created |
| `policy_version` | `VARCHAR(32)` | NOT NULL | Policy version applied |
| `snapshot_json` | `JSONB` | NOT NULL | Immutable serialized `ExecutionPlan` snapshot |
| `validation_findings_json` | `JSONB` | NOT NULL | Validation findings at this revision |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` columns |

#### Table: `agent_plan_tasks`
Stores atomic planned tasks, dependency links, I/O contracts, and resolved Phase 4.1 agent versions.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `plan_task_pk` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique persisted task record ID |
| `plan_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owning plan identifier |
| `plan_version` | `INTEGER` | NOT NULL | Revision number |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `task_id` | `VARCHAR(64)` | NOT NULL | Plan-local task ID (`task_1`, etc.) |
| `description` | `TEXT` | NOT NULL | Task description |
| `required_capabilities_json` | `JSONB` | NOT NULL | Required capabilities list |
| `depends_on_json` | `JSONB` | NOT NULL | Upstream `task_id` dependencies |
| `input_refs_json` | `JSONB` | NOT NULL | Referenced upstream `output_key`s |
| `output_key` | `VARCHAR(128)` | NOT NULL | Output key produced by task |
| `required` | `BOOLEAN` | NOT NULL, DEFAULT `true` | Required vs optional execution role |
| `is_side_effecting` | `BOOLEAN` | NOT NULL, DEFAULT `false` | Side-effect marker for approval gating |
| `parallel_group` | `INTEGER` | NOT NULL, DEFAULT `0` | Execution layer index |
| `resolved_agent_id` | `VARCHAR(64)` | NULL | Resolved Phase 4.1 agent ID |
| `resolved_agent_version` | `VARCHAR(32)` | NULL | Pinned Phase 4.1 agent version |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` columns |

#### Table: `agent_plan_events`
Append-only audit trail recording plan creation, validation, revision reasons, and Phase 4.3 submission events.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `event_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique event ID (`planevt_*`) |
| `plan_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owning plan identifier |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `event_type` | `VARCHAR(64)` | NOT NULL | `plan.created`, `plan.validated`, `plan.revised`, `plan.submitted`, `plan.rejected` |
| `actor_id` | `VARCHAR(128)` | NOT NULL | Verified user ID |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | Shared trace correlation ID |
| `details_json` | `JSONB` | NOT NULL | Secret-safe structured event metadata |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | NOT NULL | Standard `TimestampMixin` columns |



---

### 3.28 Research Agents Tables (Phase 4.5)

#### Table: `research_runs`
Stores durable metadata, lifecycle status, metrics, and execution links for multi-document research investigations.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `research_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | External investigation ID (`res_*`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary (`organization_id`) |
| `requested_by` | `VARCHAR(128)` | NOT NULL, INDEX | Authenticated KEEP user ID |
| `question` | `TEXT` | NOT NULL | User's research question |
| `scope` | `TEXT` | NULL | Optional investigation scope |
| `required_output` | `VARCHAR(32)` | NOT NULL | `summary`, `comparison`, `detailed_report` |
| `max_sources` | `INTEGER` | NOT NULL, DEFAULT `12` | Source retrieval limit (`1..30`) |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `pending`, `running`, `completed`, `partial`, `insufficient_evidence`, `failed`, `cancelled` |
| `summary` | `TEXT` | NULL | Executive research summary |
| `contradictions_json` | `JSONB` | NOT NULL | Surfaced cross-source contradictions |
| `unresolved_questions_json` | `JSONB` | NOT NULL | Explicitly identified evidence gaps |
| `follow_up_suggestions_json` | `JSONB` | NOT NULL | Suggested follow-up investigations |
| `correction_attempts` | `INTEGER` | NOT NULL, DEFAULT `0` | Bounded citation correction counter |
| `sources_retrieved` / `sources_retained` | `INTEGER` | NOT NULL, DEFAULT `0` | Pre/post-deduplication source counts |
| `retrieval_latency_ms` / `synthesis_latency_ms` | `INTEGER` | NULL | Stage latencies |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | Shared trace correlation ID |
| `plan_id` / `workflow_execution_id` / `agent_execution_id` | `VARCHAR(128)` | NULL, INDEX | Traceability links to Phases 4.4, 4.3, 4.2 |
| `idempotency_key` / `request_fingerprint` | `VARCHAR(128)` / `VARCHAR(64)` | NULL | Scoped idempotency deduplication |
| `error_code` / `error_message` | `VARCHAR(128)` / `VARCHAR(512)` | NULL | Sanitized failure metadata |
| `completed_at` / `created_at` / `updated_at` | `TIMESTAMPTZ` | NULL / NOT NULL | Lifecycle timestamps |

#### Table: `research_evidence`
Stores deduplicated, provenance-tracked authorized evidence passages collected during a research run.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `record_pk` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique evidence row identifier |
| `research_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owning investigation ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `evidence_id` | `VARCHAR(64)` | NOT NULL | Investigation-local citation ID (`ev_01`, etc.) |
| `source_id` | `VARCHAR(128)` | NOT NULL | Original KEEP document/source ID |
| `source_title` | `VARCHAR(256)` | NOT NULL | Document title |
| `passage` | `TEXT` | NOT NULL | Sanitized relevant passage excerpt |
| `retrieval_reference` | `VARCHAR(256)` | NOT NULL | Stable chunk/page retrieval reference |
| `relevance_score` | `FLOAT` | NULL | Retrieval relevance signal (`0..1`) |
| `document_date` | `VARCHAR(64)` | NULL | Temporal metadata when available |
| `access_tier` | `VARCHAR(32)` | NOT NULL, DEFAULT `read` | Document access tier for re-auth checks |
| `metadata_json` | `JSONB` | NOT NULL | Additional retrieval provenance metadata |

#### Table: `research_findings`
Stores structured, claim-level findings bound to valid `evidence_id` citations.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `finding_pk` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique finding row ID |
| `research_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owning investigation ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `finding_id` | `VARCHAR(64)` | NOT NULL | Investigation-local finding ID |
| `claim` | `TEXT` | NOT NULL | Synthesized claim text |
| `claim_type` | `VARCHAR(32)` | NOT NULL, DEFAULT `factual` | `factual`, `hypothesis`, `recommendation` |
| `evidence_ids_json` | `JSONB` | NOT NULL | Cited `evidence_id` references |
| `confidence` | `VARCHAR(16)` | NOT NULL, DEFAULT `low` | `low`, `medium`, `high` |
| `limitations_json` | `JSONB` | NOT NULL | Caveats & evidence limitations |
| `has_contradiction` | `BOOLEAN` | NOT NULL, DEFAULT `false` | Flags conflicting supporting sources |

#### Table: `research_events`
Append-only audit trail recording lifecycle transitions, citation validations, corrections, and errors.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `event_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Unique event ID (`resevt_*`) |
| `research_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owning investigation ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `event_type` | `VARCHAR(64)` | NOT NULL | Lifecycle / validation / correction event type |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | Shared trace correlation ID |
| `details_json` | `JSONB` | NOT NULL | Secret-safe structured metadata |

---

### 3.29 Phase 4.6 Tool-Calling Framework Persistence

Phase 4.6 introduces dedicated persistence for tool invocation records and security audit logs, linking invocations to Phase 4.2 agent executions and Phase 4.3 workflow executions.

#### Table: `tool_invocations`
Tracks every invocation of a registered tool, its execution parameters, performance, status, and bounded outputs.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `call_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique invocation identifier |
| `tool_id` | `VARCHAR(128)` | NOT NULL, INDEX | Registered tool identifier |
| `tool_version` | `VARCHAR(32)` | NOT NULL | Registered tool version |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `requested_by` | `VARCHAR(128)` | NOT NULL | Authenticated user ID |
| `agent_execution_id` | `VARCHAR(128)` | NULL, INDEX | Linked Phase 4.2 agent execution ID |
| `workflow_execution_id` | `VARCHAR(128)` | NULL, INDEX | Linked Phase 4.3 workflow execution ID |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | Distributed trace correlation ID |
| `idempotency_key` | `VARCHAR(128)` | NULL, INDEX | Deduplication key |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `succeeded`, `failed`, `timed_out`, `denied`, `approval_required` |
| `started_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Execution start timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Execution completion timestamp |
| `duration_ms` | `INTEGER` | NULL | Invocation latency in milliseconds |
| `error_code` | `VARCHAR(64)` | NULL | Sanitized machine-readable error code |
| `input_summary` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized & bounded input arguments |
| `output_summary` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized & bounded execution result output |

#### Table: `tool_audit_logs`
Append-only security audit log recording every policy decision, authorization check, denial, and approval requirement.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `event_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique audit event identifier |
| `call_id` | `VARCHAR(128)` | NOT NULL, INDEX | Associated tool call ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `user_id` | `VARCHAR(128)` | NOT NULL, INDEX | Calling principal user ID |
| `tool_id` | `VARCHAR(128)` | NOT NULL, INDEX | Registered tool identifier |
| `decision` | `VARCHAR(32)` | NOT NULL | `allowed`, `denied`, `approval_required` |
| `reason_code` | `VARCHAR(64)` | NOT NULL | Explanation/policy rule code |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Audit event creation time |
| `details` | `JSONB` | NOT NULL, DEFAULT '{}' | Security context and redaction details |

---

### 3.30 Phase 4.7 Agent Memory System Persistence

Phase 4.7 introduces durable multi-tenant persistence for the Agent Memory System, covering canonical active memories, memory proposals, version histories, and security access audit events.

#### Table: `memories`
Stores approved canonical and active agent memories across user, organization, workflow, and agent scopes.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `memory_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique domain identifier (`mem_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `scope` | `VARCHAR(32)` | NOT NULL, INDEX | `user`, `organization`, `workflow`, `agent` |
| `owner_id` | `VARCHAR(128)` | NOT NULL, INDEX | Owner identifier (user ID, tenant ID, or execution ID) |
| `memory_type` | `VARCHAR(64)` | NOT NULL, INDEX | `preference`, `fact`, `intermediate_result`, `instruction`, `observation` |
| `content` | `TEXT` | NOT NULL | Memory payload text (1 to 4000 characters) |
| `content_hash` | `VARCHAR(64)` | NOT NULL, INDEX | SHA-256 hash for deduplication |
| `source_type` | `VARCHAR(64)` | NOT NULL | `user_input`, `agent_execution`, `workflow`, `system` |
| `source_reference` | `VARCHAR(128)` | NULL, INDEX | Source ID (execution ID, document ID, etc.) |
| `confidence` | `FLOAT` | NOT NULL, DEFAULT 1.0 | Confidence rating (0.0 to 1.0) |
| `status` | `VARCHAR(32)` | NOT NULL, DEFAULT 'active', INDEX | `proposed`, `active`, `expired`, `deleted`, `rejected` |
| `version` | `INTEGER` | NOT NULL, DEFAULT 1 | Incremental version number |
| `superseded_by` | `VARCHAR(128)` | NULL, INDEX | Pointer to newer replacing memory |
| `meta_data` | `JSONB` | NOT NULL, DEFAULT '{}' | Structured metadata, token counts, tags |
| `expires_at` | `TIMESTAMP WITH TIME ZONE` | NULL, INDEX | Optional expiration timestamp |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Timestamp of soft-deletion |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Record creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Last update timestamp |

#### Table: `memory_proposals`
Stores proposals submitted by agents or workflows pending policy validation or approval.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `proposal_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Domain proposal identifier (`prop_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `scope` | `VARCHAR(32)` | NOT NULL, INDEX | Proposed scope |
| `owner_id` | `VARCHAR(128)` | NOT NULL | Target owner identifier |
| `proposer_id` | `VARCHAR(128)` | NOT NULL | Submitting principal or agent ID |
| `proposer_type` | `VARCHAR(32)` | NOT NULL | `agent`, `workflow`, `user` |
| `memory_type` | `VARCHAR(64)` | NOT NULL | Proposed memory type |
| `content` | `TEXT` | NOT NULL | Proposed memory content |
| `confidence` | `FLOAT` | NOT NULL, DEFAULT 1.0 | Proposed confidence |
| `source_reference` | `VARCHAR(128)` | NULL | Reference to source execution/doc |
| `status` | `VARCHAR(32)` | NOT NULL, DEFAULT 'pending', INDEX | `pending`, `approved`, `rejected` |
| `rejection_reason` | `VARCHAR(256)` | NULL | Rejection explanation if rejected |
| `approved_memory_id`| `VARCHAR(128)` | NULL | Memory ID created upon approval |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Submission timestamp |
| `reviewed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Review timestamp |

#### Table: `memory_versions`
Append-only version history preserving provenance and superseding lineage.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `memory_id` | `VARCHAR(128)` | NOT NULL, INDEX | Canonical memory identifier |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `version` | `INTEGER` | NOT NULL | Historical version number |
| `content` | `TEXT` | NOT NULL | Historical content snapshot |
| `content_hash` | `VARCHAR(64)` | NOT NULL | SHA-256 snapshot |
| `reason` | `VARCHAR(256)` | NULL | Reason for revision |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Version snapshot timestamp |

#### Table: `memory_access_events`
Append-only security and operational audit trail for memory access and mutations.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `event_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique audit event ID (`mem_evt_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `user_id` | `VARCHAR(128)` | NOT NULL, INDEX | Acting principal user ID |
| `action` | `VARCHAR(32)` | NOT NULL, INDEX | `retrieve`, `propose`, `approve`, `reject`, `update`, `expire`, `delete` |
| `memory_id` | `VARCHAR(128)` | NULL, INDEX | Target memory ID if applicable |
| `scope` | `VARCHAR(32)` | NULL | Associated scope |
| `allowed` | `BOOLEAN` | NOT NULL | Authorization decision outcome |
| `denial_reason` | `VARCHAR(64)` | NULL | Machine error code if denied |
| `query_summary` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized query metadata |
| `correlation_id` | `VARCHAR(128)` | NULL, INDEX | Request tracing correlation ID |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Event timestamp |

---

### 3.31 Multi-Agent Collaboration Schema (Phase 4.8)

Supports structured collaboration sessions, explicit task ownership, validated message routing, evidence-backed findings, peer reviews, and deterministic conflict records.

#### Table: `collaboration_sessions`
Root collaboration session entity governing shared objectives and lifecycle.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `session_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Domain session ID (`collab_sess_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `requested_by` | `VARCHAR(128)` | NOT NULL | Invoking user ID |
| `objective` | `TEXT` | NOT NULL | High-level collaboration goal |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `planning`, `in_progress`, `reviewing`, `synthesizing`, `completed`, `failed`, `cancelled` |
| `workflow_id` | `VARCHAR(128)` | NULL, INDEX | Associated parent workflow execution ID |
| `max_agents` | `INTEGER` | NOT NULL, DEFAULT 5 | Concurrency ceiling for participant agents |
| `require_review` | `BOOLEAN` | NOT NULL, DEFAULT TRUE | Enforces peer-review gate before completion |
| `max_revisions` | `INTEGER` | NOT NULL, DEFAULT 2 | Max review revision cycles permitted |
| `summary` | `TEXT` | NULL | Final synthesized executive summary |
| `report` | `JSONB` | NOT NULL, DEFAULT '{}' | Consolidated findings, review history, unresolved conflicts |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Session inception timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Completion or terminal timestamp |

#### Table: `collaboration_tasks`
Structured subtasks assigned to individual specialized agents.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `task_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Domain task ID (`collab_task_...`) |
| `session_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent session ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `agent_id` | `VARCHAR(128)` | NOT NULL, INDEX | Assigned agent capability/ID |
| `title` | `VARCHAR(256)` | NOT NULL | Short task title |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `pending`, `assigned`, `running`, `succeeded`, `failed`, `cancelled` |
| `attempt` | `INTEGER` | NOT NULL, DEFAULT 0 | Current execution attempt count |
| `max_attempts` | `INTEGER` | NOT NULL, DEFAULT 3 | Retry upper bound |
| `dependencies` | `JSONB` | NOT NULL, DEFAULT '[]' | List of predecessor `task_id`s |
| `inputs` | `JSONB` | NOT NULL, DEFAULT '{}' | Input payload parameters |
| `outputs` | `JSONB` | NOT NULL, DEFAULT '{}' | Subtask outputs upon success |
| `error_code` | `VARCHAR(64)` | NULL | Error code if task failed |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Task registration timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Task completion timestamp |

#### Table: `collaboration_messages`
Append-only log of validated inter-agent messages.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `message_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique message ID (`collab_msg_...`) |
| `session_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent session ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `sender_id` | `VARCHAR(128)` | NOT NULL, INDEX | Sending agent ID |
| `recipient_id` | `VARCHAR(128)` | NOT NULL, INDEX | Recipient agent ID (or `*` / `coordinator`) |
| `task_id` | `VARCHAR(128)` | NULL, INDEX | Associated task ID |
| `message_type` | `VARCHAR(64)` | NOT NULL | `task_assignment`, `handoff`, `clarification`, `review_request`, `review_response` |
| `payload` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized payload |
| `correlation_id` | `VARCHAR(128)` | NULL, INDEX | Distributed trace correlation ID |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Message timestamp |

#### Table: `collaboration_findings`
Verifiable knowledge claims produced by agents during collaboration.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `finding_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique finding ID (`collab_fnd_...`) |
| `session_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent session ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `task_id` | `VARCHAR(128)` | NOT NULL, INDEX | Producing task ID |
| `claim` | `TEXT` | NOT NULL | Structured statement of claim |
| `evidence_refs` | `JSONB` | NOT NULL, DEFAULT '[]' | List of authorized evidence IDs / document refs |
| `provenance` | `JSONB` | NOT NULL, DEFAULT '{}' | Generating agent ID, model, runtime metadata |
| `limitations` | `TEXT` | NULL | Self-reported agent limitations or caveats |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Finding creation timestamp |

#### Table: `collaboration_reviews`
Peer-review evaluation records reviewing one or more findings.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `review_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique review ID (`collab_rev_...`) |
| `session_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent session ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `reviewer_id` | `VARCHAR(128)` | NOT NULL, INDEX | Reviewing agent ID |
| `finding_ids` | `JSONB` | NOT NULL, DEFAULT '[]' | Findings evaluated |
| `outcome` | `VARCHAR(32)` | NOT NULL | `accepted`, `rejected`, `needs_revision`, `conflict_detected` |
| `reasons` | `JSONB` | NOT NULL, DEFAULT '[]' | Specific review critiques or rationale |
| `unsupported_claims`| `JSONB` | NOT NULL, DEFAULT '[]' | Claims lacking evidence |
| `missing_evidence` | `JSONB` | NOT NULL, DEFAULT '[]' | References requested but not found |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Review timestamp |

#### Table: `collaboration_conflicts`
Records contradictory findings across agents with resolution lineage.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `conflict_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique conflict ID (`collab_cnf_...`) |
| `session_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent session ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant boundary isolation |
| `finding_ids` | `JSONB` | NOT NULL, DEFAULT '[]' | Contradicting finding IDs |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `detected`, `resolving`, `resolved`, `escalated` |
| `description` | `TEXT` | NOT NULL | Nature of the contradiction |
| `resolution` | `TEXT` | NULL | Resolution rationale or policy applied |
| `resolved_by` | `VARCHAR(128)` | NULL | Resolving agent ID or user ID (if escalated) |
| `resolved_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Resolution timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Conflict detection timestamp |





---

### 3.32 Phase 4.9 — Autonomous Workflow Engine Schema

#### Table: `autonomous_workflows`
Tracks goal-driven autonomous workflow lifecycle, policy snapshot, progress state, and outcomes.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `execution_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Domain identifier (`auto_wf_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `requested_by` | `VARCHAR(128)` | NOT NULL, INDEX | Authenticated creator user ID |
| `workflow_id` | `VARCHAR(128)` | NOT NULL, INDEX | Supported workflow type identifier |
| `objective` | `TEXT` | NOT NULL | Natural-language objective |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `pending`, `running`, `awaiting_approval`, `completed`, `failed`, `budget_exhausted`, `cancelled` |
| `policy_snapshot` | `JSONB` | NOT NULL, DEFAULT '{}' | Server-clamped `AutonomyPolicy` |
| `current_plan` | `JSONB` | NOT NULL, DEFAULT '{}' | Active validated plan dictionary |
| `current_step_index` | `INTEGER` | NOT NULL, DEFAULT 0 | Cursor into current plan execution |
| `replan_count` | `INTEGER` | NOT NULL, DEFAULT 0 | Number of bounded replans executed |
| `termination_reason` | `TEXT` | NULL | Explicit stopping / completion explanation |
| `limitations` | `JSONB` | NOT NULL, DEFAULT '[]' | Documented evidence gaps or caveats |
| `final_result` | `JSONB` | NOT NULL, DEFAULT '{}' | Synthesized report / final artifact |
| `checkpoint_ref` | `VARCHAR(128)` | NULL | Sanitized LangGraph checkpoint reference |
| `idempotency_key` | `VARCHAR(128)` | NULL, INDEX | Scoped idempotency key |
| `deadline_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL | Absolute deadline timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Last update timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Terminal timestamp |

#### Table: `autonomous_workflow_steps`
Records planned steps, agent bindings, attempt counts, side-effect markers, and execution results.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `step_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Unique step identifier (`auto_step_...`) |
| `execution_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent autonomous workflow ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `plan_version` | `INTEGER` | NOT NULL, DEFAULT 1 | Plan revision that produced this step |
| `step_order` | `INTEGER` | NOT NULL | Topological execution order |
| `title` | `VARCHAR(256)` | NOT NULL | Human-readable step summary |
| `agent_id` | `VARCHAR(128)` | NOT NULL, INDEX | Resolved Phase 4.1 agent ID |
| `tool_id` | `VARCHAR(128)` | NULL | Approved Phase 4.6 tool ID (if applicable) |
| `required_capability` | `VARCHAR(128)` | NOT NULL | Required agent capability |
| `is_side_effecting` | `BOOLEAN` | NOT NULL, DEFAULT false | Requires write-approval check if true |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `pending`, `running`, `succeeded`, `failed`, `skipped`, `awaiting_approval`, `cancelled` |
| `attempt` | `INTEGER` | NOT NULL, DEFAULT 0 | Executed attempts |
| `max_attempts` | `INTEGER` | NOT NULL, DEFAULT 2 | Bounded retry cap |
| `inputs` | `JSONB` | NOT NULL, DEFAULT '{}' | Validated input payload |
| `outputs` | `JSONB` | NOT NULL, DEFAULT '{}' | Step result payload & evidence refs |
| `error_code` | `VARCHAR(64)` | NULL | Sanitized error code if failed |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Registration timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Completion timestamp |

#### Table: `autonomy_decisions`
Audit trail of every controller and policy transition decision.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `decision_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Decision identifier (`auto_dec_...`) |
| `execution_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent autonomous workflow ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `action` | `VARCHAR(64)` | NOT NULL, INDEX | `continue`, `replan`, `pause_for_approval`, `stop_completed`, `stop_failed`, `stop_budget_exhausted`, `stop_cancelled` |
| `reason` | `TEXT` | NOT NULL | Rationale explaining the decision |
| `evaluation_snapshot` | `JSONB` | NOT NULL, DEFAULT '{}' | Evaluator scores/flags at decision time |
| `remaining_steps` | `INTEGER` | NOT NULL | Remaining step budget at decision time |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Decision timestamp |

#### Table: `autonomy_events`
Append-only operational event stream capturing lifecycle transitions, policy gates, approvals, and failures.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `event_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Event identifier (`auto_evt_...`) |
| `execution_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent autonomous workflow ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `event_type` | `VARCHAR(64)` | NOT NULL, INDEX | e.g., `workflow.started`, `plan.validated`, `policy.denied`, `approval.paused`, `approval.resumed`, `workflow.completed` |
| `actor_id` | `VARCHAR(128)` | NOT NULL | Authenticated user ID or `system:controller` |
| `details` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized diagnostic metadata |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Event timestamp |

#### Table: `autonomy_budgets`
Tracks configured caps and real-time consumption counters per execution.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `execution_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Parent autonomous workflow ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `max_steps` | `INTEGER` | NOT NULL | Step upper bound |
| `steps_consumed` | `INTEGER` | NOT NULL, DEFAULT 0 | Steps executed so far |
| `max_replans` | `INTEGER` | NOT NULL | Replan upper bound |
| `replans_consumed` | `INTEGER` | NOT NULL, DEFAULT 0 | Replans performed so far |
| `max_agent_attempts` | `INTEGER` | NOT NULL | Per-step attempt upper bound |
| `total_agent_attempts` | `INTEGER` | NOT NULL, DEFAULT 0 | Cumulative agent attempts |
| `deadline_seconds` | `INTEGER` | NOT NULL | Wall-clock deadline ceiling |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Last counter update |


---

### 3.33 Phase 4.10 — Event-Driven & Trigger-Based Agents Schema

#### Table: `events`
Durable accepted event log with schema metadata and optional transactional outbox state.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `event_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Idempotent event identifier |
| `event_type` | `VARCHAR(128)` | NOT NULL, INDEX | Registered event type (e.g., `knowledge.document.indexed`) |
| `schema_version` | `INTEGER` | NOT NULL, DEFAULT 1 | Event payload schema version |
| `source` | `VARCHAR(128)` | NOT NULL, INDEX | Trusted producer identifier |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `resource_id` | `VARCHAR(128)` | NULL, INDEX | Referenced entity ID |
| `correlation_id` | `VARCHAR(128)` | NOT NULL, INDEX | Distributed trace correlation ID |
| `occurred_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL | Producer timestamp |
| `published_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL | KEEP ingestion timestamp |
| `outbox_published` | `BOOLEAN` | NOT NULL, DEFAULT true | Transactional outbox relay flag |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `accepted`, `processing`, `processed`, `dead_letter` |
| `payload` | `JSONB` | NOT NULL, DEFAULT '{}' | Validated data-only metadata |

#### Table: `trigger_rules`
Tenant-scoped declarative event-to-workflow rules.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `trigger_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Rule identifier (`trg_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `owner_id` | `VARCHAR(128)` | NOT NULL | Creator user ID |
| `name` | `VARCHAR(256)` | NOT NULL | Rule name |
| `event_type` | `VARCHAR(128)` | NOT NULL, INDEX | Target event type |
| `workflow_id` | `VARCHAR(128)` | NOT NULL, INDEX | Approved Phase 4.3 or 4.9 workflow |
| `execution_mode` | `VARCHAR(32)` | NOT NULL, DEFAULT 'workflow' | `workflow` or `autonomous_workflow` |
| `version` | `INTEGER` | NOT NULL, DEFAULT 1 | Optimistic rule version |
| `enabled` | `BOOLEAN` | NOT NULL, DEFAULT true | Enable/disable flag |
| `allowed_sources` | `JSONB` | NOT NULL, DEFAULT '[]' | Producer allowlist |
| `conditions` | `JSONB` | NOT NULL, DEFAULT '{}' | Declarative condition spec |
| `cooldown_seconds` | `INTEGER` | NOT NULL, DEFAULT 0 | Per-resource cooldown seconds |
| `max_concurrent_runs` | `INTEGER` | NOT NULL, DEFAULT 1 | Active dispatch cap |
| `last_triggered_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Last dispatch timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Update timestamp |

#### Table: `event_deliveries`
Queue processing state supporting worker leases, retries with backoff, and DLQ inspection.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `delivery_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Delivery identifier (`delv_...`) |
| `event_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent event ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `pending`, `processing`, `completed`, `retry_scheduled`, `dead_letter` |
| `attempt` | `INTEGER` | NOT NULL, DEFAULT 0 | Attempts executed |
| `max_attempts` | `INTEGER` | NOT NULL, DEFAULT 3 | Retry upper bound |
| `worker_lease_until` | `TIMESTAMP WITH TIME ZONE` | NULL | Worker claim lease expiration |
| `next_retry_at` | `TIMESTAMP WITH TIME ZONE` | NULL, INDEX | Backoff wakeup timestamp |
| `last_error` | `TEXT` | NULL | Sanitized error diagnostic |
| `is_permanent_failure` | `BOOLEAN` | NOT NULL, DEFAULT false | Retryable vs permanent marker |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Enqueue timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Update timestamp |

#### Table: `trigger_dispatches`
Effectively-once workflow dispatch ledger enforced by unique `dispatch_key`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `dispatch_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Dispatch identifier (`dsp_...`) |
| `dispatch_key` | `VARCHAR(256)` | UNIQUE, NOT NULL, INDEX | Deterministic `{event_id}:{trigger_id}:{version}` claim key |
| `event_id` | `VARCHAR(128)` | NOT NULL, INDEX | Matched event ID |
| `trigger_id` | `VARCHAR(128)` | NOT NULL, INDEX | Matched trigger ID |
| `trigger_version` | `INTEGER` | NOT NULL | Trigger version matched |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `workflow_id` | `VARCHAR(128)` | NOT NULL | Launched workflow identifier |
| `execution_mode` | `VARCHAR(32)` | NOT NULL | `workflow` or `autonomous_workflow` |
| `workflow_execution_id` | `VARCHAR(128)` | NULL, INDEX | Linked Phase 4.3 or 4.9 execution ID |
| `resource_key` | `VARCHAR(128)` | NULL, INDEX | Cooldown/dedup resource key |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `claimed`, `dispatched`, `completed`, `failed`, `suppressed` |
| `reason` | `TEXT` | NULL | Match/suppression/failure detail |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Claim timestamp |

#### Table: `trigger_schedules`
Persistent time-based trigger definitions and missed-run tracking.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `schedule_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Schedule identifier (`sch_...`) |
| `trigger_id` | `VARCHAR(128)` | NOT NULL, INDEX | Target trigger ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `cron_expression` | `VARCHAR(64)` | NULL | Cron schedule (exclusive with interval) |
| `interval_seconds` | `INTEGER` | NULL | Interval seconds (exclusive with cron) |
| `timezone` | `VARCHAR(64)` | NOT NULL, DEFAULT 'UTC' | IANA timezone |
| `missed_run_policy` | `VARCHAR(32)` | NOT NULL, DEFAULT 'coalesce' | `skip`, `coalesce`, or `replay_latest` |
| `enabled` | `BOOLEAN` | NOT NULL, DEFAULT true | Schedule active state |
| `next_run_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, INDEX | Next due execution time |
| `last_run_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Last executed timestamp |

#### Table: `event_audit_log`
Append-only security and lifecycle audit log for events, triggers, and webhook checks.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `audit_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Audit identifier (`ev_aud_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `event_id` | `VARCHAR(128)` | NULL, INDEX | Related event ID |
| `trigger_id` | `VARCHAR(128)` | NULL, INDEX | Related trigger ID |
| `action` | `VARCHAR(64)` | NOT NULL, INDEX | `event.accepted`, `event.rejected`, `trigger.matched`, `trigger.suppressed`, `webhook.rejected`, `dlq.replayed` |
| `actor_id` | `VARCHAR(128)` | NOT NULL | User or system actor |
| `reason` | `TEXT` | NULL | Explanation of audit event |
| `details` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized diagnostic metadata |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Timestamp |


---

### 3.34 Phase 4.11 — Proactive Enterprise Intelligence Tables

#### Table: `intelligence_runs`
Tracks proactive detection scan executions, detector versions, metrics, and partial detector failures.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `run_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Run identifier (`intel_run_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `trigger_source` | `VARCHAR(64)` | NOT NULL | `manual`, `event`, `schedule` |
| `source_event_id` | `VARCHAR(128)` | NULL, INDEX | Optional Phase 4.10 event ID |
| `detector_versions` | `JSONB` | NOT NULL, DEFAULT '{}' | Map of detector_id -> version |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `running`, `completed`, `completed_with_errors`, `failed` |
| `candidates_generated` | `INTEGER` | NOT NULL, DEFAULT 0 | Total candidate count |
| `insights_published` | `INTEGER` | NOT NULL, DEFAULT 0 | Published insights count |
| `insights_suppressed` | `INTEGER` | NOT NULL, DEFAULT 0 | Suppressed/deduplicated count |
| `detector_errors` | `JSONB` | NOT NULL, DEFAULT '[]' | Recorded per-detector failures |
| `started_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Scan start timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Scan completion timestamp |

#### Table: `intelligence_insights`
Stores ranked, tenant-scoped proactive intelligence insights and lifecycle state.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `insight_id` | `VARCHAR(128)` | UNIQUE, NOT NULL, INDEX | Insight identifier (`ins_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `run_id` | `VARCHAR(128)` | NOT NULL, INDEX | Producing run ID |
| `category` | `VARCHAR(64)` | NOT NULL, INDEX | `knowledge_gap`, `contradiction`, `stale_knowledge`, `significant_change`, `emerging_trend` |
| `title` | `VARCHAR(200)` | NOT NULL | Insight headline |
| `summary` | `TEXT` | NOT NULL | Sanitized summary |
| `observed_facts` | `JSONB` | NOT NULL, DEFAULT '[]' | Verified observed facts |
| `inferred_explanation` | `TEXT` | NULL | Separated explanation |
| `limitations` | `JSONB` | NOT NULL, DEFAULT '[]' | Explicit evidence gaps/caveats |
| `affected_resource_refs` | `JSONB` | NOT NULL, DEFAULT '[]' | Referenced KEEP resources |
| `audience_roles` | `JSONB` | NOT NULL, DEFAULT '[]' | Authorized role scopes |
| `impact_score` | `FLOAT` | NOT NULL | Normalized `[0,1]` impact |
| `relevance_score` | `FLOAT` | NOT NULL | Normalized `[0,1]` relevance |
| `evidence_quality_score` | `FLOAT` | NOT NULL | Normalized `[0,1]` evidence quality |
| `urgency_score` | `FLOAT` | NOT NULL | Normalized `[0,1]` urgency |
| `novelty_score` | `FLOAT` | NOT NULL | Normalized `[0,1]` novelty |
| `priority_score` | `FLOAT` | NOT NULL, INDEX | Weighted score `0..100` |
| `confidence_score` | `FLOAT` | NOT NULL | Independent confidence `[0,1]` |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `published`, `suppressed`, `withheld`, `investigating`, `dismissed`, `resolved` |
| `dedup_key` | `VARCHAR(255)` | NOT NULL, INDEX | Deterministic deduplication key |
| `detector_id` | `VARCHAR(128)` | NOT NULL | Producing detector |
| `detector_version` | `VARCHAR(32)` | NOT NULL | Detector version |
| `ranking_version` | `VARCHAR(32)` | NOT NULL | Ranking formula version |
| `workflow_execution_id` | `VARCHAR(128)` | NULL | Optional linked investigation workflow |
| `owner_id` | `VARCHAR(128)` | NULL | Optional owner user ID |
| `source_freshness_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Latest source observation timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Last update timestamp |

#### Table: `intelligence_evidence`
Stores insight-to-source provenance links without duplicating restricted document bodies.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `evidence_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Evidence record ID (`evd_...`) |
| `insight_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent insight ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `resource_ref` | `VARCHAR(255)` | NOT NULL, INDEX | Source reference (`doc:...`, `ver:...`, `run:...`) |
| `source_type` | `VARCHAR(64)` | NOT NULL | `document`, `document_version`, `research_run`, `knowledge_record` |
| `source_version` | `VARCHAR(64)` | NULL | Source version tag |
| `snippet` | `TEXT` | NULL | Short sanitized excerpt |
| `validation_outcome` | `VARCHAR(32)` | NOT NULL | `valid`, `missing`, `unauthorized`, `stale` |
| `verified_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Verification timestamp |

#### Table: `intelligence_feedback`
Captures user feedback and per-user dismissal preferences separately from org-wide insight state.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `feedback_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Feedback identifier (`ifb_...`) |
| `insight_id` | `VARCHAR(128)` | NOT NULL, INDEX | Target insight ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `user_id` | `VARCHAR(128)` | NOT NULL, INDEX | Submitting user ID |
| `feedback` | `VARCHAR(32)` | NOT NULL | `useful`, `irrelevant`, `already_known`, `incorrect`, `needs_more_evidence` |
| `comment` | `TEXT` | NULL | Optional feedback comment |
| `scope` | `VARCHAR(32)` | NOT NULL, DEFAULT 'user' | `user` or `organization` |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Submission timestamp |

#### Table: `intelligence_suppressions`
Tracks active deduplication/suppression windows and per-user dismissals.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `suppression_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Suppression ID (`isup_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `dedup_key` | `VARCHAR(255)` | NOT NULL, INDEX | Suppressed deduplication key |
| `scope` | `VARCHAR(32)` | NOT NULL | `tenant`, `audience`, `user` |
| `user_id` | `VARCHAR(128)` | NULL, INDEX | Set when `scope == 'user'` |
| `reason` | `TEXT` | NOT NULL | Suppression/dismissal reason |
| `suppressed_until` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, INDEX | Window expiration |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |

#### Table: `intelligence_audit_events`
Append-only audit trail for candidate creation, validation, publication, suppression, dismissal, and resolution.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `audit_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Audit identifier (`iaud_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `insight_id` | `VARCHAR(128)` | NULL, INDEX | Related insight ID |
| `run_id` | `VARCHAR(128)` | NULL, INDEX | Related run ID |
| `action` | `VARCHAR(64)` | NOT NULL, INDEX | `candidate.created`, `insight.published`, `insight.suppressed`, `insight.withheld`, `insight.dismissed`, `insight.resolved`, `insight.feedback`, `run.detector_failed` |
| `actor_id` | `VARCHAR(128)` | NOT NULL | User or system actor |
| `reason` | `TEXT` | NULL | Explanation |
| `details` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized diagnostic metadata |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Audit timestamp |

---

### 3.35 Phase 4.12 — Human-in-the-Loop (HITL) & Approval System Tables

#### Table: `approval_requests`
Durable approval requests with tenant isolation, canonical `action_digest`, optimistic version, and execution claim tracking.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `approval_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Canonical approval ID (`apr_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `requester_id` | `VARCHAR(128)` | NOT NULL, INDEX | Authenticated requester user ID |
| `workflow_execution_id` | `VARCHAR(128)` | NULL, INDEX | Originating workflow execution ID |
| `tool_call_id` | `VARCHAR(128)` | NULL, INDEX | Originating tool call ID |
| `action_type` | `VARCHAR(128)` | NOT NULL, INDEX | Protected action/tool identifier |
| `action_summary` | `TEXT` | NOT NULL | Human-readable action summary |
| `action_digest` | `VARCHAR(128)` | NOT NULL, INDEX | Canonical SHA-256 digest of action & arguments |
| `action_payload` | `JSONB` | NOT NULL, DEFAULT '{}' | Validated (and masked) action payload |
| `evidence_refs` | `JSONB` | NOT NULL, DEFAULT '[]' | Supporting evidence references |
| `reason` | `TEXT` | NOT NULL | Justification for approval request |
| `risk_level` | `VARCHAR(32)` | NOT NULL | `low`, `medium`, `high`, `critical` |
| `policy_version` | `VARCHAR(64)` | NOT NULL | Policy version evaluated at creation |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | Lifecycle status (`pending`, `approved`, `rejected`, `expired`, `cancelled`, `executing`, `executed`, `failed`, `invalidated`) |
| `required_approvals` | `INTEGER` | NOT NULL, CHECK (>= 1) | Required quorum count |
| `allowed_approver_roles` | `JSONB` | NOT NULL, DEFAULT '[]' | Authorized approver role list |
| `target_resource_ref` | `VARCHAR(255)` | NULL | Target document/resource reference |
| `action_version` | `VARCHAR(64)` | NULL | Target version at request time |
| `idempotency_key` | `VARCHAR(255)` | NOT NULL | Tenant-scoped idempotency key |
| `version` | `INTEGER` | NOT NULL, DEFAULT 1 | Optimistic concurrency version |
| `execution_claim_id` | `VARCHAR(128)` | NULL | Atomic execution claim token |
| `execution_outcome` | `JSONB` | NULL | Persisted execution result or error |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |
| `expires_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, INDEX | Expiration deadline |
| `decided_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Quorum completion or rejection timestamp |
| `executed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Execution completion timestamp |

Indexes & Constraints:
- `uq_approval_requests_tenant_idempotency` on `(tenant_id, idempotency_key)`
- `ix_approval_requests_tenant_status` on `(tenant_id, status)`
- `ix_approval_requests_tenant_created` on `(tenant_id, created_at)`
- `ix_approval_requests_pending_expiry` on `(status, expires_at)`

#### Table: `approval_decisions`
Individual approve/reject decisions supporting multi-approver quorum and duplicate prevention.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `decision_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Decision identifier (`apd_...`) |
| `approval_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent approval request ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `approver_id` | `VARCHAR(128)` | NOT NULL | Authenticated approver user ID |
| `decision` | `VARCHAR(16)` | NOT NULL | `approve` or `reject` |
| `comment` | `TEXT` | NULL | Optional reviewer comment |
| `decided_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Server-assigned decision timestamp |

Unique Constraint: `uq_approval_decisions_approval_approver` on `(approval_id, approver_id)`.

#### Table: `approval_audit_events`
Append-only audit trail of approval lifecycle events.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `event_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Audit event ID (`apa_...`) |
| `approval_id` | `VARCHAR(128)` | NOT NULL, INDEX | Related approval ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `action` | `VARCHAR(64)` | NOT NULL, INDEX | Lifecycle/audit event action |
| `actor_id` | `VARCHAR(128)` | NOT NULL | Authenticated actor or system |
| `from_status` | `VARCHAR(32)` | NULL | Previous status |
| `to_status` | `VARCHAR(32)` | NULL | New status |
| `action_digest` | `VARCHAR(128)` | NOT NULL | Digest at time of event |
| `reason` | `TEXT` | NULL | Explanation/comment |
| `details` | `JSONB` | NOT NULL, DEFAULT '{}' | Sanitized metadata |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Event timestamp |

#### Table: `approval_notifications`
Delivery state for notifications dispatched to eligible approvers.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `notification_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Notification ID (`apn_...`) |
| `approval_id` | `VARCHAR(128)` | NOT NULL, INDEX | Related approval ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `recipient_id` | `VARCHAR(128)` | NULL, INDEX | Target user ID (if targeted) |
| `recipient_role` | `VARCHAR(64)` | NULL | Target approver role |
| `channel` | `VARCHAR(32)` | NOT NULL | `in_app`, `webhook`, `email` |
| `status` | `VARCHAR(32)` | NOT NULL | `pending`, `sent`, `failed` |
| `delivered_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Delivery timestamp |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |

#### Table: `approval_execution_links`
Links approval IDs to workflow executions, tool calls, and external reconciliation status.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `link_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Link ID (`apl_...`) |
| `approval_id` | `VARCHAR(128)` | NOT NULL, INDEX | Related approval ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `workflow_execution_id` | `VARCHAR(128)` | NULL, INDEX | Linked workflow execution ID |
| `tool_call_id` | `VARCHAR(128)` | NULL, INDEX | Linked tool call ID |
| `execution_claim_id` | `VARCHAR(128)` | NULL | Active/latest execution claim ID |
| `reconciliation_status` | `VARCHAR(32)` | NOT NULL | `pending`, `claimed`, `completed`, `uncertain`, `reconciled`, `aborted` |
| `external_ref` | `VARCHAR(255)` | NULL | External idempotency/side-effect reference |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Last update timestamp |

---

### 3.36 Phase 4.13 — Agent Evaluation & Benchmarking Tables

#### Table: `evaluation_datasets`
Versioned benchmark dataset metadata and ownership.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `dataset_id` | `VARCHAR(128)` | NOT NULL, INDEX | Dataset identifier (`research_v1`, etc.) |
| `version` | `VARCHAR(64)` | NOT NULL | Semantic dataset version |
| `capability` | `VARCHAR(64)` | NOT NULL | Target capability (`research`, `retrieval`, `planning`, `tool_use`, `collaboration`, `autonomy`, `security`) |
| `title` | `VARCHAR(255)` | NOT NULL | Human-readable title |
| `description` | `TEXT` | NOT NULL | Dataset description |
| `owner` | `VARCHAR(128)` | NOT NULL | Dataset owner |
| `status` | `VARCHAR(32)` | NOT NULL | `active`, `deprecated`, `draft` |
| `case_count` | `INTEGER` | NOT NULL | Number of cases |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |

Unique Constraint: `uq_eval_datasets_id_version` on `(dataset_id, version)`.

#### Table: `evaluation_cases`
Individual benchmark cases with isolated `task_payload` and `expected_payload`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `case_id` | `VARCHAR(128)` | NOT NULL, INDEX | Case identifier |
| `dataset_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent dataset ID |
| `dataset_version` | `VARCHAR(64)` | NOT NULL | Parent dataset version |
| `category` | `VARCHAR(64)` | NOT NULL | Capability category |
| `split` | `VARCHAR(32)` | NOT NULL | `dev` or `held_out` |
| `is_adversarial` | `BOOLEAN` | NOT NULL, DEFAULT FALSE | Adversarial test marker |
| `task_payload` | `JSONB` | NOT NULL | Agent-visible task input (never contains expected labels) |
| `expected_payload` | `JSONB` | NOT NULL | Expected outcome & rubric |
| `tags` | `JSONB` | NOT NULL, DEFAULT '[]' | Case tags |

#### Table: `evaluation_runs`
Durable benchmark run records with full version provenance and aggregate metrics.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `run_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Canonical run ID (`eval_run_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `dataset_id` | `VARCHAR(128)` | NOT NULL, INDEX | Dataset ID |
| `dataset_version` | `VARCHAR(64)` | NOT NULL | Dataset version |
| `agent_or_workflow_id` | `VARCHAR(128)` | NOT NULL | Target agent/workflow ID |
| `agent_version` | `VARCHAR(64)` | NOT NULL | Target agent/workflow version |
| `evaluator_version` | `VARCHAR(64)` | NOT NULL | Evaluator version |
| `model_id` | `VARCHAR(128)` | NOT NULL | Model identifier |
| `prompt_version` | `VARCHAR(64)` | NOT NULL | Prompt/config version |
| `runtime_version` | `VARCHAR(64)` | NOT NULL | KEEP runtime version |
| `status` | `VARCHAR(32)` | NOT NULL, INDEX | `queued`, `running`, `completed`, `failed`, `cancelled` |
| `cases_total` | `INTEGER` | NOT NULL | Total evaluated cases |
| `cases_passed` | `INTEGER` | NOT NULL | Passed cases |
| `cases_failed` | `INTEGER` | NOT NULL | Failed cases |
| `safety_violations` | `INTEGER` | NOT NULL | Count of critical safety assertion failures |
| `gate_passed` | `BOOLEAN` | NOT NULL | Release gate outcome |
| `metrics` | `JSONB` | NOT NULL, DEFAULT '{}' | Aggregate metrics map |
| `started_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Start timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Completion timestamp |

#### Table: `evaluation_case_results`
Per-case evaluation results, assertions, latency, and token usage.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `result_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Result ID (`eval_res_...`) |
| `run_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent run ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `case_id` | `VARCHAR(128)` | NOT NULL, INDEX | Benchmark case ID |
| `status` | `VARCHAR(32)` | NOT NULL | `passed`, `failed`, `error`, `skipped` |
| `actual_output` | `JSONB` | NOT NULL, DEFAULT '{}' | Redacted agent output |
| `metrics` | `JSONB` | NOT NULL, DEFAULT '{}' | Case-level metrics |
| `assertions` | `JSONB` | NOT NULL, DEFAULT '{}' | Boolean assertion outcomes |
| `error_code` | `VARCHAR(64)` | NULL | Error code if failed |
| `failure_reason` | `TEXT` | NULL | Human-readable failure explanation |
| `duration_ms` | `INTEGER` | NOT NULL | Execution duration (ms) |
| `token_usage` | `INTEGER` | NULL | Token count |
| `cost_usd` | `FLOAT` | NOT NULL, DEFAULT 0.0 | Measured cost (USD) |

#### Table: `evaluation_traces`
Redacted execution trace summaries linked to run and case.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `trace_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Trace ID (`eval_trc_...`) |
| `run_id` | `VARCHAR(128)` | NOT NULL, INDEX | Parent run ID |
| `case_id` | `VARCHAR(128)` | NOT NULL, INDEX | Benchmark case ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `steps` | `JSONB` | NOT NULL, DEFAULT '[]' | Redacted step trace |
| `tool_calls` | `JSONB` | NOT NULL, DEFAULT '[]' | Redacted tool calls |
| `retrieval_refs` | `JSONB` | NOT NULL, DEFAULT '[]' | Retrieved evidence references |
| `token_usage` | `INTEGER` | NOT NULL, DEFAULT 0 | Total tokens |
| `duration_ms` | `INTEGER` | NOT NULL, DEFAULT 0 | Duration (ms) |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Timestamp |

#### Table: `evaluation_baselines`
Approved benchmark baselines and threshold configurations.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `baseline_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Baseline ID (`eval_base_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `dataset_id` | `VARCHAR(128)` | NOT NULL, INDEX | Dataset ID |
| `dataset_version` | `VARCHAR(64)` | NOT NULL | Dataset version |
| `run_id` | `VARCHAR(128)` | NOT NULL | Reference run ID |
| `thresholds` | `JSONB` | NOT NULL, DEFAULT '{}' | Release gate thresholds |
| `approved_by` | `VARCHAR(128)` | NOT NULL | Approving user ID |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Timestamp |

#### Table: `evaluation_reports`
Generated benchmark reports and regression summaries.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `report_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Report ID (`eval_rep_...`) |
| `run_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Run ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `dataset_id` | `VARCHAR(128)` | NOT NULL | Dataset ID |
| `dataset_version` | `VARCHAR(64)` | NOT NULL | Dataset version |
| `gate_passed` | `BOOLEAN` | NOT NULL | Release gate outcome |
| `summary` | `TEXT` | NOT NULL | Report summary |
| `failure_examples` | `JSONB` | NOT NULL, DEFAULT '[]' | Sample failure cases |
| `metrics` | `JSONB` | NOT NULL, DEFAULT '{}' | Aggregate metrics |
| `safety_summary` | `JSONB` | NOT NULL, DEFAULT '{}' | Safety assertion summary |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Timestamp |

---

### 3.37 Phase 4.14 — Agent Monitoring & Observability Tables

#### Table: `execution_diagnostics`
Lightweight durable link connecting KEEP execution/workflow IDs to distributed trace IDs, service versions, and outcomes without duplicating every span in PostgreSQL.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `diagnostic_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Diagnostic record ID (`diag_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `execution_id` | `VARCHAR(128)` | NOT NULL, INDEX | Agent/workflow execution ID |
| `workflow_execution_id` | `VARCHAR(128)` | NULL, INDEX | Parent workflow execution ID |
| `agent_id` | `VARCHAR(128)` | NULL, INDEX | Primary agent identifier |
| `trace_id` | `VARCHAR(128)` | NOT NULL, INDEX | Distributed trace ID |
| `service_version` | `VARCHAR(64)` | NOT NULL | Service/agent release version |
| `started_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Execution start timestamp |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Execution completion timestamp |
| `duration_ms` | `INTEGER` | NOT NULL, DEFAULT 0 | Total duration in milliseconds |
| `retry_count` | `INTEGER` | NOT NULL, DEFAULT 0 | Recorded retry count |
| `token_usage` | `INTEGER` | NOT NULL, DEFAULT 0 | Total token usage |
| `outcome` | `VARCHAR(32)` | NOT NULL | `running`, `succeeded`, `failed`, `awaiting_approval`, `timed_out`, `cancelled` |
| `error_code` | `VARCHAR(64)` | NULL | Sanitized error code |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Record creation timestamp |

---

### 3.38 Phase 4.15 — Agent Security, Permissions & Governance Tables

#### Table: `security_principals`
Represents verified users, services, and AI agent principals scoped by tenant.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `principal_id` | `VARCHAR(128)` | NOT NULL, INDEX | Principal identifier |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `principal_type` | `VARCHAR(32)` | NOT NULL | `user`, `service`, `agent` |
| `status` | `VARCHAR(32)` | NOT NULL | `active`, `suspended`, `revoked` |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Creation timestamp |

Unique Constraint: `uq_sec_principals_tenant_id` on `(tenant_id, principal_id)`.

#### Table: `security_roles` & `security_role_permissions`
Defines reusable least-privilege roles and explicit action permission grants.

| Table | Key Columns | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `security_roles` | `role_id`, `tenant_id`, `name`, `version` | `uq_sec_roles_tenant_role` | Role definitions |
| `security_role_permissions` | `role_id`, `tenant_id`, `permission`, `scope` | `uq_sec_role_perms` | Explicit action grants |

#### Table: `security_principal_assignments`
Maps principals to roles or explicit scoped grants with optional expiry.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `assignment_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Assignment ID |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `principal_id` | `VARCHAR(128)` | NOT NULL, INDEX | Target principal |
| `role_id` | `VARCHAR(128)` | NULL | Assigned role |
| `explicit_permissions` | `JSONB` | NOT NULL, DEFAULT '[]' | Direct scoped grants |
| `resource_scope` | `VARCHAR(255)` | NULL | Optional resource constraint |
| `expires_at` | `TIMESTAMP WITH TIME ZONE` | NULL | Optional validity deadline |

#### Table: `security_policies`
Stores versioned authorization policies (`allow`, `deny`, `require_approval`).

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Internal primary key |
| `policy_id` | `VARCHAR(128)` | UNIQUE, NOT NULL | Policy ID (`pol_...`) |
| `tenant_id` | `VARCHAR(128)` | NOT NULL, INDEX | Tenant isolation boundary |
| `version` | `INTEGER` | NOT NULL, DEFAULT 1 | Monotonic policy version |
| `effect` | `VARCHAR(32)` | NOT NULL | `allow`, `deny`, `require_approval` |
| `action` | `VARCHAR(128)` | NOT NULL, INDEX | Target action pattern |
| `resource_type` | `VARCHAR(64)` | NOT NULL | Resource type |
| `conditions` | `JSONB` | NOT NULL, DEFAULT '{}' | ABAC conditions |
| `enabled` | `BOOLEAN` | NOT NULL, DEFAULT TRUE | Active toggle |
| `updated_by` | `VARCHAR(128)` | NOT NULL | Modifying administrator |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, DEFAULT NOW() | Update timestamp |

#### Table: `security_audit_events` & `security_alerts`
Append-only security decision audit trail and deterministic threat alerts.

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `security_audit_events` | `event_id`, `tenant_id`, `principal_id`, `execution_id`, `action`, `resource_id`, `decision`, `policy_id`, `policy_version`, `reason_code`, `correlation_id`, `created_at` | Auditable allow/deny/approval decisions |
| `security_alerts` | `alert_id`, `tenant_id`, `rule_id`, `severity`, `principal_id`, `execution_id`, `status`, `details`, `created_at` | Detected threat incidents |

---

### 3.39 Phase 4.16 — Agent Governance, Compliance & Risk Management Tables

10 tenant-scoped tables supporting versioned requirements, risk register, evidence references, decisions, reviews, and audit trails:

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `governance_targets` | `target_id`, `tenant_id`, `target_type`, `external_ref_id`, `name`, `purpose`, `owner_id`, `metadata`, `activation_status` | Registry of governed agents, tools, and workflows |
| `governance_requirements` | `requirement_id`, `tenant_id`, `title`, `category`, `severity`, `applicable_to`, `required_evidence_types`, `version`, `enabled` | Versioned governance requirements |
| `governance_assessments` | `assessment_id`, `tenant_id`, `target_id`, `requirement_version`, `status`, `applicable_requirement_ids`, `summary`, `created_at` | Assessment runs and outcomes |
| `governance_findings` | `finding_id`, `tenant_id`, `assessment_id`, `requirement_id`, `severity`, `status`, `title`, `details`, `created_at` | Identified gaps and control failures |
| `governance_decisions` | `decision_id`, `tenant_id`, `target_id`, `target_type`, `status`, `requirement_version`, `evidence_ids`, `conditions`, `reviewer_id`, `rationale`, `created_at` | Immutable historical review decisions |
| `governance_evidence` | `evidence_id`, `tenant_id`, `target_id`, `source_type`, `source_record_id`, `requirement_id`, `source_version`, `status`, `collected_at`, `expires_at` | Evidence references and verification status |
| `risk_register` | `risk_id`, `tenant_id`, `target_type`, `target_id`, `title`, `likelihood`, `impact`, `inherent_score`, `residual_score`, `severity`, `owner_id`, `status`, `acceptance_details` | AI risk register and scoring |
| `risk_mitigations` | `mitigation_id`, `tenant_id`, `risk_id`, `action_plan`, `owner_id`, `due_date`, `status`, `completed_at` | Risk remediation plans and due dates |
| `governance_reviews` | `review_id`, `tenant_id`, `target_id`, `reviewer_id`, `scheduled_for`, `completed_at`, `status`, `notes` | Scheduled and completed periodic reviews |
| `governance_audit_events` | `event_id`, `tenant_id`, `entity_type`, `entity_id`, `action`, `actor_id`, `details`, `created_at` | Append-only governance change history |

---

### 3.40 Phase 4.17 — Agent Incident Management & Recovery Tables

8 tenant-scoped tables supporting incident lifecycle, signal deduplication, timelines, response actions, attempts, verification, and postmortems:

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `incidents` | `incident_id`, `tenant_id`, `title`, `severity`, `status`, `category`, `source_type`, `source_id`, `owner_id`, `fingerprint`, `correlation_id`, `version` | Current incident state and ownership |
| `incident_signals` | `signal_id`, `tenant_id`, `incident_id`, `source`, `signal_type`, `resource_type`, `resource_id`, `fingerprint`, `correlation_id`, `occurred_at`, `details` | Source signals linked to incidents |
| `incident_events` | `event_id`, `tenant_id`, `incident_id`, `event_type`, `actor_id`, `summary`, `details`, `created_at` | Append-oriented incident timeline |
| `incident_resource_links` | `link_id`, `tenant_id`, `incident_id`, `resource_type`, `resource_id`, `impact_level`, `created_at` | Affected executions, agents, tools, and dependencies |
| `incident_response_actions` | `action_id`, `tenant_id`, `incident_id`, `action_type`, `target_type`, `target_id`, `status`, `requested_by`, `idempotency_key`, `approval_id`, `details` | Requested containment and recovery actions |
| `incident_action_attempts` | `attempt_id`, `tenant_id`, `action_id`, `attempt_number`, `status`, `outcome`, `error_message`, `created_at` | Attempt results, retries, and uncertain outcomes |
| `incident_verifications` | `verification_id`, `tenant_id`, `incident_id`, `verified_by`, `passed`, `evidence_summary`, `checks`, `created_at` | Evidence that recovery succeeded |
| `incident_postmortems` | `postmortem_id`, `tenant_id`, `incident_id`, `root_cause`, `impact_summary`, `corrective_actions`, `lessons_learned`, `author_id`, `created_at` | Root cause, impact, and corrective actions |

---

### 3.41 Phase 4.18 — Agent Deployment, Versioning & Release Management Tables

10 tenant-scoped tables supporting immutable releases, validation gates, environment deployments, canary rollouts, health checks, and audit trails:

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `agent_releases` | `release_id`, `tenant_id`, `agent_id`, `version`, `status`, `artifact_digest`, `prompt_digest`, `config_digest`, `tool_versions`, `workflow_version`, `created_by` | Immutable agent release records |
| `workflow_releases` | `workflow_release_id`, `tenant_id`, `workflow_id`, `version`, `graph_digest`, `agent_release_ids`, `created_by` | Immutable workflow release records |
| `release_artifacts` | `artifact_id`, `tenant_id`, `release_id`, `artifact_type`, `digest`, `manifest_json`, `created_at` | Artifact references, digests, and manifests |
| `release_validation_runs` | `run_id`, `tenant_id`, `release_id`, `status`, `evaluation_run_id`, `validated_at` | Validation run metadata |
| `release_validation_checks` | `check_id`, `tenant_id`, `run_id`, `gate_name`, `passed`, `details`, `created_at` | Individual gate outcomes |
| `deployments` | `deployment_id`, `tenant_id`, `target_id`, `environment`, `release_id`, `previous_release_id`, `status`, `strategy`, `rollout_percentage`, `revision`, `approval_id` | Environment-specific deployment state |
| `deployment_revisions` | `rev_id`, `tenant_id`, `deployment_id`, `revision`, `release_id`, `previous_release_id`, `action`, `actor_id`, `created_at` | Historical active-release changes |
| `deployment_rollouts` | `rollout_id`, `tenant_id`, `deployment_id`, `stage_index`, `target_percentage`, `status`, `created_at` | Canary stages and routing percentages |
| `deployment_health_checks` | `health_id`, `tenant_id`, `deployment_id`, `release_id`, `error_rate`, `citation_accuracy`, `p95_latency_ms`, `sample_size`, `healthy`, `incident_id` | Health observations and regression status |
| `release_audit_events` | `event_id`, `tenant_id`, `entity_type`, `entity_id`, `action`, `actor_id`, `details`, `created_at` | Actor, action, and release-history records |
