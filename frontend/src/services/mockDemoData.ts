/**
 * Temporary presentation mock data & API response resolver.
 * Provides realistic enterprise placeholder data across all platform modules
 * when running in demo/presentation mode without a live backend.
 */

const now = () => new Date().toISOString();
const hoursAgo = (h: number) => new Date(Date.now() - h * 3600_000).toISOString();
const daysAgo = (d: number) => new Date(Date.now() - d * 86400_000).toISOString();

const DEMO_ORG_ID = 'org-acme-enterprise-01';
const DEMO_USER_ID = 'user-alex-rivera-01';

const ok = <T>(data: T) => ({
  success: true,
  data,
  message: 'OK',
});

const paginated = <T>(items: T[], page = 1, pageSize = 20) => ({
  items,
  total: items.length,
  page,
  page_size: pageSize,
  total_pages: Math.max(1, Math.ceil(items.length / pageSize)),
});

const MOCK_USER = {
  id: DEMO_USER_ID,
  organization_id: DEMO_ORG_ID,
  email: 'alex.rivera@acme-enterprise.com',
  full_name: 'Alex Rivera',
  role: 'OrgAdmin',
  department_id: 'dept-eng',
  team_id: 'team-rag',
  is_active: true,
  created_at: daysAgo(120),
};

const MOCK_DEPARTMENTS = [
  {
    id: 'dept-eng',
    organization_id: DEMO_ORG_ID,
    name: 'Platform & AI Engineering',
    description: 'Core RAG retrieval, vector indexing, knowledge graphs, and autonomous agent pipelines.',
    manager_id: DEMO_USER_ID,
    team_count: 2,
    member_count: 3,
    created_at: daysAgo(160),
  },
  {
    id: 'dept-sec',
    organization_id: DEMO_ORG_ID,
    name: 'Security & Compliance',
    description: 'Zero-trust RBAC governance, SOC2 audit trails, PII redaction, and policy enforcement.',
    manager_id: 'user-sarah-02',
    team_count: 1,
    member_count: 2,
    created_at: daysAgo(150),
  },
  {
    id: 'dept-ops',
    organization_id: DEMO_ORG_ID,
    name: 'Cloud Operations & SRE',
    description: 'Multi-region PostgreSQL/pgvector clusters, observability telemetry, and incident response.',
    manager_id: 'user-marcus-03',
    team_count: 1,
    member_count: 1,
    created_at: daysAgo(140),
  },
];

const MOCK_TEAMS = [
  {
    id: 'team-rag',
    organization_id: DEMO_ORG_ID,
    department_id: 'dept-eng',
    name: 'Hybrid RAG & Search',
    description: 'Dense vector similarity, BM25 fusion, and citation provenance.',
    lead_user_id: DEMO_USER_ID,
    member_count: 2,
    members_count: 2,
    created_at: daysAgo(120),
  },
  {
    id: 'team-agents',
    organization_id: DEMO_ORG_ID,
    department_id: 'dept-eng',
    name: 'Autonomous Agents & KG',
    description: 'Deep research agents, LangGraph orchestration, and entity extraction.',
    lead_user_id: 'user-elena-04',
    member_count: 1,
    members_count: 1,
    created_at: daysAgo(100),
  },
  {
    id: 'team-rbac',
    organization_id: DEMO_ORG_ID,
    department_id: 'dept-sec',
    name: 'Zero-Trust & Governance',
    description: 'Multi-tenant isolation, approval workflows, and compliance auditing.',
    lead_user_id: 'user-sarah-02',
    member_count: 2,
    members_count: 2,
    created_at: daysAgo(110),
  },
  {
    id: 'team-sre',
    organization_id: DEMO_ORG_ID,
    department_id: 'dept-ops',
    name: 'Infrastructure & SRE',
    description: 'Kubernetes high availability, Prometheus metrics, and disaster recovery.',
    lead_user_id: 'user-marcus-03',
    member_count: 1,
    members_count: 1,
    created_at: daysAgo(95),
  },
];

const MOCK_MEMBERS = [
  MOCK_USER,
  {
    id: 'user-sarah-02',
    organization_id: DEMO_ORG_ID,
    email: 'sarah.chen@acme-enterprise.com',
    full_name: 'Sarah Chen',
    role: 'Manager',
    department_id: 'dept-sec',
    team_id: 'team-rbac',
    is_active: true,
    created_at: daysAgo(115),
  },
  {
    id: 'user-marcus-03',
    organization_id: DEMO_ORG_ID,
    email: 'marcus.vance@acme-enterprise.com',
    full_name: 'Marcus Vance',
    role: 'Manager',
    department_id: 'dept-ops',
    team_id: 'team-sre',
    is_active: true,
    created_at: daysAgo(105),
  },
  {
    id: 'user-elena-04',
    organization_id: DEMO_ORG_ID,
    email: 'elena.rostova@acme-enterprise.com',
    full_name: 'Elena Rostova',
    role: 'Member',
    department_id: 'dept-eng',
    team_id: 'team-agents',
    is_active: true,
    created_at: daysAgo(90),
  },
  {
    id: 'user-priya-05',
    organization_id: DEMO_ORG_ID,
    email: 'priya.nair@acme-enterprise.com',
    full_name: 'Priya Nair',
    role: 'Member',
    department_id: 'dept-eng',
    team_id: 'team-rag',
    is_active: true,
    created_at: daysAgo(75),
  },
  {
    id: 'user-david-06',
    organization_id: DEMO_ORG_ID,
    email: 'david.kim@acme-enterprise.com',
    full_name: 'David Kim',
    role: 'Guest',
    department_id: 'dept-sec',
    team_id: 'team-rbac',
    is_active: true,
    created_at: daysAgo(45),
  },
];

const MOCK_ORG = {
  id: DEMO_ORG_ID,
  name: 'Acme Enterprise Corp',
  slug: 'acme-enterprise',
  plan: 'enterprise',
  description: 'Global enterprise knowledge, AI engineering, and cloud operations.',
  storage_quota_bytes: 10737418240,
  storage_used_bytes: 3842910208,
  member_count: 42,
  created_at: daysAgo(180),
};

const MOCK_DOCUMENTS = [
  {
    id: 'doc-arch-001',
    organization_id: DEMO_ORG_ID,
    project_id: 'proj-1111-2222-3333',
    title: 'Enterprise RAG & Hybrid Search Architecture v2.4.pdf',
    filename: 'Enterprise_RAG_Architecture_v2.4.pdf',
    original_filename: 'Enterprise_RAG_Architecture_v2.4.pdf',
    file_type: 'application/pdf',
    mime_type: 'application/pdf',
    file_size: 2458624,
    file_size_bytes: 2458624,
    category: 'TECHNICAL_DOCUMENTATION',
    version: 4,
    version_number: 4,
    current_version_number: 4,
    status: 'PROCESSED',
    ai_ready: true,
    chunk_count: 148,
    checksum: 'sha256:9f86d081884c7d659a2feaa0c55ad015',
    checksum_sha256: '9f86d081884c7d659a2feaa0c55ad015',
    tags: ['architecture', 'rag', 'pgvector'],
    uploader_id: DEMO_USER_ID,
    uploader_name: 'Alex Rivera',
    uploaded_by: { id: DEMO_USER_ID, full_name: 'Alex Rivera' },
    created_at: daysAgo(12),
    updated_at: hoursAgo(4),
    description: 'Details dense + BM25 hybrid retrieval, Reciprocal Rank Fusion, and pgvector HNSW indexing under 45ms p95.',
    ai_summary: 'Details dense + BM25 hybrid retrieval, Reciprocal Rank Fusion, and pgvector HNSW indexing under 45ms p95.',
    metadata_json: { pages: 28 },
    versions: [],
  },
  {
    id: 'doc-sec-002',
    organization_id: DEMO_ORG_ID,
    project_id: 'proj-4444-5555-6666',
    title: 'Zero-Trust RBAC & SOC2 Compliance Policy.docx',
    filename: 'Zero_Trust_RBAC_Policy.docx',
    original_filename: 'Zero_Trust_RBAC_Policy.docx',
    file_type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    mime_type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    file_size: 1184320,
    file_size_bytes: 1184320,
    category: 'POLICIES',
    version: 2,
    version_number: 2,
    current_version_number: 2,
    status: 'PROCESSED',
    ai_ready: true,
    chunk_count: 92,
    checksum: 'sha256:4b227777d4dd1fc61c6f884f48641d02',
    checksum_sha256: '4b227777d4dd1fc61c6f884f48641d02',
    tags: ['security', 'rbac', 'soc2'],
    uploader_id: 'user-sarah-02',
    uploader_name: 'Sarah Chen',
    uploaded_by: { id: 'user-sarah-02', full_name: 'Sarah Chen' },
    created_at: daysAgo(9),
    updated_at: daysAgo(1),
    description: 'Defines multi-tenant organization isolation, JWT rotation, MFA enforcement, and immutable audit trails.',
    ai_summary: 'Defines multi-tenant organization isolation, JWT rotation, MFA enforcement, and immutable audit trails.',
    metadata_json: { pages: 16 },
    versions: [],
  },
  {
    id: 'doc-ops-003',
    organization_id: DEMO_ORG_ID,
    project_id: 'proj-1111-2222-3333',
    title: 'Q4 Cloud Infrastructure & Failover Runbook.md',
    filename: 'Q4_Cloud_Failover_Runbook.md',
    original_filename: 'Q4_Cloud_Failover_Runbook.md',
    file_type: 'text/markdown',
    mime_type: 'text/markdown',
    file_size: 482100,
    file_size_bytes: 482100,
    category: 'REPORTS',
    version: 3,
    version_number: 3,
    current_version_number: 3,
    status: 'PROCESSED',
    ai_ready: true,
    chunk_count: 64,
    checksum: 'sha256:ef2d127de37b942baad06145e54b0c61',
    checksum_sha256: 'ef2d127de37b942baad06145e54b0c61',
    tags: ['runbook', 'ops', 'kubernetes'],
    uploader_id: 'user-marcus-03',
    uploader_name: 'Marcus Vance',
    uploaded_by: { id: 'user-marcus-03', full_name: 'Marcus Vance' },
    created_at: daysAgo(5),
    updated_at: hoursAgo(9),
    description: 'Step-by-step disaster recovery procedures for PostgreSQL primary failover, Redis sentinel, and ingress routing.',
    ai_summary: 'Step-by-step disaster recovery procedures for PostgreSQL primary failover, Redis sentinel, and ingress routing.',
    metadata_json: { pages: 12 },
    versions: [],
  },
  {
    id: 'doc-prod-004',
    organization_id: DEMO_ORG_ID,
    project_id: 'proj-7777-8888-9999',
    title: '2026 Enterprise AI Product Roadmap.pptx',
    filename: '2026_AI_Product_Roadmap.pptx',
    original_filename: '2026_AI_Product_Roadmap.pptx',
    file_type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    mime_type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    file_size: 5340120,
    file_size_bytes: 5340120,
    category: 'PRESENTATIONS',
    version: 1,
    version_number: 1,
    current_version_number: 1,
    status: 'PROCESSING',
    ai_ready: false,
    chunk_count: 42,
    checksum: 'sha256:7902699be42c8a8e46fbbb4501726517',
    checksum_sha256: '7902699be42c8a8e46fbbb4501726517',
    tags: ['roadmap', 'executive', 'ai'],
    uploader_id: DEMO_USER_ID,
    uploader_name: 'Alex Rivera',
    uploaded_by: { id: DEMO_USER_ID, full_name: 'Alex Rivera' },
    created_at: daysAgo(2),
    updated_at: hoursAgo(2),
    description: 'Executive overview of autonomous research agents, proactive intelligence feeds, and enterprise connectors.',
    ai_summary: 'Executive overview of autonomous research agents, proactive intelligence feeds, and enterprise connectors.',
    metadata_json: { slides: 32 },
    versions: [],
  },
  {
    id: 'doc-res-005',
    organization_id: DEMO_ORG_ID,
    project_id: 'proj-7777-8888-9999',
    title: 'Hybrid Reranking & Citation Grounding Benchmark.pdf',
    filename: 'Hybrid_Reranking_Benchmark.pdf',
    original_filename: 'Hybrid_Reranking_Benchmark.pdf',
    file_type: 'application/pdf',
    mime_type: 'application/pdf',
    file_size: 1920400,
    file_size_bytes: 1920400,
    category: 'RESEARCH',
    version: 1,
    version_number: 1,
    current_version_number: 1,
    status: 'PROCESSED',
    ai_ready: true,
    chunk_count: 78,
    checksum: 'sha256:88a12bc91a2c3d4e5f67890123456789',
    checksum_sha256: '88a12bc91a2c3d4e5f67890123456789',
    tags: ['research', 'evaluation', 'rag'],
    uploader_id: 'user-elena-04',
    uploader_name: 'Elena Rostova',
    uploaded_by: { id: 'user-elena-04', full_name: 'Elena Rostova' },
    created_at: daysAgo(4),
    updated_at: hoursAgo(12),
    description: 'Empirical study comparing RRF k-values and cross-encoder reranking recall across 50k enterprise chunks.',
    ai_summary: 'Empirical study comparing RRF k-values and cross-encoder reranking recall across 50k enterprise chunks.',
    metadata_json: { pages: 19 },
    versions: [],
  },
  {
    id: 'doc-leg-006',
    organization_id: DEMO_ORG_ID,
    project_id: 'proj-4444-5555-6666',
    title: 'Enterprise Data Processing Addendum (GDPR).pdf',
    filename: 'Enterprise_DPA_GDPR.pdf',
    original_filename: 'Enterprise_DPA_GDPR.pdf',
    file_type: 'application/pdf',
    mime_type: 'application/pdf',
    file_size: 890120,
    file_size_bytes: 890120,
    category: 'LEGAL',
    version: 2,
    version_number: 2,
    current_version_number: 2,
    status: 'PROCESSED',
    ai_ready: true,
    chunk_count: 54,
    checksum: 'sha256:12c34de56f7890123456789abcdef012',
    checksum_sha256: '12c34de56f7890123456789abcdef012',
    tags: ['legal', 'gdpr', 'compliance'],
    uploader_id: 'user-sarah-02',
    uploader_name: 'Sarah Chen',
    uploaded_by: { id: 'user-sarah-02', full_name: 'Sarah Chen' },
    created_at: daysAgo(15),
    updated_at: daysAgo(3),
    description: 'Standard contractual clauses, retention windows, and right-to-erasure workflows for EU tenant data.',
    ai_summary: 'Standard contractual clauses, retention windows, and right-to-erasure workflows for EU tenant data.',
    metadata_json: { pages: 14 },
    versions: [],
  },
];

const MOCK_PROJECTS = [
  {
    id: 'proj-1111-2222-3333',
    organization_id: DEMO_ORG_ID,
    team_id: 'team-rag',
    owner_id: DEMO_USER_ID,
    name: 'Knowledge Engine Core Scaling',
    description: 'Upgrading hybrid RAG vector similarity search and multi-tenant persistence layer.',
    status: 'ACTIVE',
    priority: 'CRITICAL',
    timeline: 'Q4 2026',
    progress_percent: 82,
    document_count: 24,
    meeting_count: 5,
    task_count: 12,
    team_members: [
      { id: DEMO_USER_ID, full_name: 'Alex Rivera' },
      { id: 'user-priya-05', full_name: 'Priya Nair' },
    ],
    is_deleted: false,
    created_at: daysAgo(30),
    updated_at: hoursAgo(3),
  },
  {
    id: 'proj-4444-5555-6666',
    organization_id: DEMO_ORG_ID,
    team_id: 'team-rbac',
    owner_id: 'user-sarah-02',
    name: 'Enterprise Security & Audit Compliance',
    description: 'Zero-trust RBAC permissions enforcement and automated audit event logging.',
    status: 'ACTIVE',
    priority: 'HIGH',
    timeline: 'Q4 2026',
    progress_percent: 94,
    document_count: 14,
    meeting_count: 3,
    task_count: 8,
    team_members: [
      { id: 'user-sarah-02', full_name: 'Sarah Chen' },
      { id: 'user-david-06', full_name: 'David Kim' },
    ],
    is_deleted: false,
    created_at: daysAgo(21),
    updated_at: hoursAgo(6),
  },
  {
    id: 'proj-7777-8888-9999',
    organization_id: DEMO_ORG_ID,
    team_id: 'team-agents',
    owner_id: 'user-elena-04',
    name: 'Autonomous Research & Agent Governance',
    description: 'Human-in-the-loop approval workflows, benchmark evaluations, and incident containment.',
    status: 'ACTIVE',
    priority: 'HIGH',
    timeline: 'Q1 2027',
    progress_percent: 68,
    document_count: 19,
    meeting_count: 4,
    task_count: 15,
    team_members: [{ id: 'user-elena-04', full_name: 'Elena Rostova' }],
    is_deleted: false,
    created_at: daysAgo(14),
    updated_at: hoursAgo(1),
  },
  {
    id: 'proj-2222-3333-4444',
    organization_id: DEMO_ORG_ID,
    team_id: 'team-sre',
    owner_id: 'user-marcus-03',
    name: 'Multi-Region PostgreSQL & pgvector Migration',
    description: 'Zero-downtime migration to PostgreSQL 16 with HNSW vector indexing and automated backups.',
    status: 'COMPLETED',
    priority: 'HIGH',
    timeline: 'Q3 2026',
    progress_percent: 100,
    document_count: 18,
    meeting_count: 6,
    task_count: 14,
    team_members: [{ id: 'user-marcus-03', full_name: 'Marcus Vance' }],
    is_deleted: false,
    created_at: daysAgo(65),
    updated_at: daysAgo(7),
  },
  {
    id: 'proj-5555-6666-7777',
    organization_id: DEMO_ORG_ID,
    team_id: 'team-rag',
    owner_id: DEMO_USER_ID,
    name: 'Legacy Document Archive Consolidation',
    description: 'Decommissioned legacy sharepoint ingestion scripts after migrating to enterprise connectors.',
    status: 'ARCHIVED',
    priority: 'LOW',
    timeline: 'Q2 2026',
    progress_percent: 100,
    document_count: 9,
    meeting_count: 2,
    task_count: 5,
    team_members: [{ id: DEMO_USER_ID, full_name: 'Alex Rivera' }],
    is_deleted: false,
    created_at: daysAgo(110),
    updated_at: daysAgo(35),
  },
];

const MOCK_INGESTION_JOBS = [
  {
    job_id: 'job-ing-101',
    document_id: 'doc-arch-001',
    document_title: 'Enterprise RAG & Hybrid Search Architecture v2.4.pdf',
    status: 'COMPLETED',
    current_stage: 'INDEXING',
    progress_percent: 100,
    total_pages: 28,
    processed_pages: 28,
    chunks_generated: 148,
    embeddings_generated: 148,
    ocr_applied: false,
    retry_count: 0,
    duration_seconds: 4.12,
    created_at: hoursAgo(5),
    started_at: hoursAgo(5),
    completed_at: hoursAgo(4.9),
  },
  {
    job_id: 'job-ing-102',
    document_id: 'doc-sec-002',
    document_title: 'Zero-Trust RBAC & SOC2 Compliance Policy.docx',
    status: 'COMPLETED',
    current_stage: 'INDEXING',
    progress_percent: 100,
    total_pages: 16,
    processed_pages: 16,
    chunks_generated: 92,
    embeddings_generated: 92,
    ocr_applied: false,
    retry_count: 0,
    duration_seconds: 2.85,
    created_at: hoursAgo(3),
    started_at: hoursAgo(3),
    completed_at: hoursAgo(2.95),
  },
  {
    job_id: 'job-ing-103',
    document_id: 'doc-prod-004',
    document_title: '2026 Enterprise AI Product Roadmap.pptx',
    status: 'EMBEDDING',
    current_stage: 'EMBEDDING',
    progress_percent: 72,
    total_pages: 32,
    processed_pages: 23,
    chunks_generated: 64,
    embeddings_generated: 46,
    ocr_applied: true,
    retry_count: 0,
    duration_seconds: 1.94,
    created_at: hoursAgo(0.2),
    started_at: hoursAgo(0.2),
    completed_at: null,
  },
  {
    job_id: 'job-ing-104',
    document_id: 'doc-scan-007',
    document_title: 'Q3 Vendor Security Scan (OCR).pdf',
    status: 'FAILED',
    current_stage: 'OCR_PROCESSING',
    progress_percent: 35,
    total_pages: 10,
    processed_pages: 3,
    chunks_generated: 12,
    embeddings_generated: 0,
    ocr_applied: true,
    retry_count: 1,
    error_message: 'Transient timeout while rasterizing page 4 for EasyOCR.',
    duration_seconds: 3.4,
    created_at: hoursAgo(1),
    started_at: hoursAgo(1),
    completed_at: null,
  },
];

const MOCK_AGENTS = [
  {
    agent_id: 'agent-research-01',
    name: 'Deep Research Analyst',
    version: '2.1.0',
    description: 'Multi-document investigative agent with citation verification and contradiction detection.',
    enabled: true,
    tags: ['research', 'rag', 'citations'],
    max_timeout_seconds: 120,
    capabilities: [
      { name: 'rag_search', description: 'Hybrid semantic & BM25 document retrieval', access_tier: 'read' },
      { name: 'citation_verify', description: 'Verify source provenance against chunk indices', access_tier: 'read' },
      { name: 'report_synthesis', description: 'Synthesize structured markdown research briefings', access_tier: 'write' },
    ],
  },
  {
    agent_id: 'agent-compliance-02',
    name: 'Governance & Compliance Auditor',
    version: '1.8.0',
    description: 'Evaluates organizational policies, RBAC boundaries, and SOC2 evidence readiness.',
    enabled: true,
    tags: ['governance', 'soc2', 'rbac'],
    max_timeout_seconds: 90,
    capabilities: [
      { name: 'policy_check', description: 'Validate tenant isolation and RBAC policies', access_tier: 'read' },
      { name: 'audit_scan', description: 'Inspect immutable security audit logs', access_tier: 'read' },
      { name: 'evidence_collect', description: 'Attach verified compliance evidence artifacts', access_tier: 'sensitive' },
    ],
  },
  {
    agent_id: 'agent-ops-03',
    name: 'Incident Triage & Containment Agent',
    version: '1.5.2',
    description: 'Correlates telemetry anomalies, identifies root causes, and proposes bounded containment.',
    enabled: true,
    tags: ['operations', 'incidents'],
    max_timeout_seconds: 60,
    capabilities: [
      { name: 'trace_inspect', description: 'Inspect distributed execution traces', access_tier: 'read' },
      { name: 'anomaly_detect', description: 'Evaluate Z-score metric deviations', access_tier: 'read' },
      { name: 'containment_plan', description: 'Propose approval-gated containment actions', access_tier: 'sensitive' },
    ],
  },
];

const MOCK_EXECUTIONS = [
  {
    execution_id: 'exec-9001',
    task_id: 'task-exec-9001',
    agent_id: 'agent-research-01',
    agent_version: '2.1.0',
    tenant_id: DEMO_ORG_ID,
    requested_by: 'Alex Rivera',
    status: 'SUCCEEDED',
    mode: 'async',
    goal: 'Synthesize Q4 hybrid RAG latency improvements across architecture docs.',
    correlation_id: 'corr-9001',
    attempt_number: 1,
    parent_execution_id: null,
    idempotency_key: null,
    cancel_requested: false,
    error_code: null,
    error_message: null,
    created_at: hoursAgo(2),
    started_at: hoursAgo(2),
    completed_at: hoursAgo(1.95),
    deadline_at: null,
    duration_ms: 3420,
    queue_wait_ms: 45,
    status_url: '/api/v1/executions/exec-9001',
    result_url: '/api/v1/executions/exec-9001/result',
  },
  {
    execution_id: 'exec-9002',
    task_id: 'task-exec-9002',
    agent_id: 'agent-compliance-02',
    agent_version: '1.8.0',
    tenant_id: DEMO_ORG_ID,
    requested_by: 'Sarah Chen',
    status: 'SUCCEEDED',
    mode: 'sync',
    goal: 'Verify Zero-Trust RBAC isolation rules against SOC2 control matrix.',
    correlation_id: 'corr-9002',
    attempt_number: 1,
    parent_execution_id: null,
    idempotency_key: null,
    cancel_requested: false,
    error_code: null,
    error_message: null,
    created_at: hoursAgo(1),
    started_at: hoursAgo(1),
    completed_at: hoursAgo(0.95),
    deadline_at: null,
    duration_ms: 2150,
    queue_wait_ms: 28,
    status_url: '/api/v1/executions/exec-9002',
    result_url: '/api/v1/executions/exec-9002/result',
  },
];

const MOCK_CONNECTORS = [
  {
    id: 'conn-gdrive-01',
    name: 'Google Drive Enterprise',
    platform_type: 'GOOGLE_DRIVE',
    platform_category: 'CLOUD_STORAGE',
    auth_type: 'OAUTH2',
    status: 'HEALTHY',
    total_documents_synced: 1248,
    last_sync_at: hoursAgo(1),
    last_sync_status: 'COMPLETED',
    created_at: daysAgo(45),
    config: { sync_interval_minutes: 30, file_extensions: ['.pdf', '.docx', '.pptx'] },
  },
  {
    id: 'conn-confluence-02',
    name: 'Engineering Confluence',
    platform_type: 'CONFLUENCE',
    platform_category: 'DOCUMENTATION',
    auth_type: 'API_KEY',
    status: 'HEALTHY',
    total_documents_synced: 842,
    last_sync_at: hoursAgo(2),
    last_sync_status: 'COMPLETED',
    created_at: daysAgo(30),
    config: { sync_interval_minutes: 60 },
  },
  {
    id: 'conn-github-03',
    name: 'GitHub Architecture Repos',
    platform_type: 'GITHUB',
    platform_category: 'DEVELOPMENT',
    auth_type: 'PERSONAL_ACCESS_TOKEN',
    status: 'CONNECTED',
    total_documents_synced: 315,
    last_sync_at: hoursAgo(0.5),
    last_sync_status: 'COMPLETED',
    created_at: daysAgo(20),
    config: { sync_interval_minutes: 15, file_extensions: ['.md', '.txt'] },
  },
];

const MOCK_KG_ENTITIES = [
  {
    id: 'ent-1',
    organization_id: DEMO_ORG_ID,
    name: 'PostgreSQL 16 + pgvector',
    entity_type: 'Technology',
    description: 'Primary relational and vector persistence layer supporting HNSW similarity search.',
    properties: { version: '16.2', index_type: 'HNSW' },
    created_at: daysAgo(20),
  },
  {
    id: 'ent-2',
    organization_id: DEMO_ORG_ID,
    name: 'Hybrid RAG Pipeline',
    entity_type: 'System',
    description: 'Combines dense semantic embeddings with sparse BM25 lexical ranking via RRF.',
    properties: { p95_latency_ms: 42 },
    created_at: daysAgo(18),
  },
  {
    id: 'ent-3',
    organization_id: DEMO_ORG_ID,
    name: 'Zero-Trust RBAC Engine',
    entity_type: 'Policy',
    description: 'Multi-tenant organization isolation and role-based permission enforcement.',
    properties: { compliance: 'SOC2 Type II' },
    created_at: daysAgo(15),
  },
  {
    id: 'ent-4',
    organization_id: DEMO_ORG_ID,
    name: 'Alex Rivera',
    entity_type: 'Person',
    description: 'Principal AI & Platform Architect leading Knowledge Engine Core Scaling.',
    properties: { role: 'OrgAdmin' },
    created_at: daysAgo(30),
  },
];

const MOCK_KG_RELATIONSHIPS = [
  {
    id: 'rel-1',
    organization_id: DEMO_ORG_ID,
    source_entity_id: 'ent-2',
    target_entity_id: 'ent-1',
    relation_type: 'POWERED_BY',
    weight: 0.96,
    confidence_score: 0.98,
    properties: {},
    created_at: daysAgo(18),
  },
  {
    id: 'rel-2',
    organization_id: DEMO_ORG_ID,
    source_entity_id: 'ent-2',
    target_entity_id: 'ent-3',
    relation_type: 'ENFORCES',
    weight: 0.92,
    confidence_score: 0.95,
    properties: {},
    created_at: daysAgo(15),
  },
  {
    id: 'rel-3',
    organization_id: DEMO_ORG_ID,
    source_entity_id: 'ent-4',
    target_entity_id: 'ent-2',
    relation_type: 'AUTHORS',
    weight: 0.9,
    confidence_score: 0.97,
    properties: {},
    created_at: daysAgo(15),
  },
];

const MOCK_APPROVALS = [
  {
    approval_id: 'appr-001',
    tenant_id: DEMO_ORG_ID,
    requester_id: 'agent-research-01',
    workflow_execution_id: 'wf-exec-41',
    tool_call_id: 'tc-881',
    action_type: 'connector.sync.full',
    action_summary: 'Full re-index of SharePoint Legal Archive (500 documents)',
    action_arguments: { connector_id: 'conn-sharepoint-04', scope: 'legal-archive', max_docs: 500 },
    action_digest: 'sha256:a91f30c2e8d1',
    policy_version: '1.2.0',
    status: 'pending',
    risk_level: 'medium',
    required_approvals: 1,
    approval_count: 0,
    rejection_count: 0,
    allowed_approver_roles: ['OrgAdmin', 'SuperAdmin'],
    evidence_refs: ['doc-leg-006'],
    reason: 'Full re-index requested to capture updated Q4 compliance addendums.',
    target_resource_ref: 'SharePoint Legal Archive',
    idempotency_key: 'idem-appr-001',
    version: 1,
    created_at: hoursAgo(1),
    expires_at: new Date(Date.now() + 24 * 3600_000).toISOString(),
    decisions: [],
  },
  {
    approval_id: 'appr-002',
    tenant_id: DEMO_ORG_ID,
    requester_id: 'agent-compliance-02',
    workflow_execution_id: 'wf-exec-42',
    tool_call_id: 'tc-882',
    action_type: 'governance.policy.publish',
    action_summary: 'Publish PII Redaction Policy v3 (STRICT mode)',
    action_arguments: { policy_id: 'pol-pii-v3', enforcement: 'STRICT' },
    action_digest: 'sha256:f47b82d10a33',
    policy_version: '1.2.0',
    status: 'pending',
    risk_level: 'high',
    required_approvals: 1,
    approval_count: 0,
    rejection_count: 0,
    allowed_approver_roles: ['OrgAdmin', 'SuperAdmin'],
    evidence_refs: ['doc-sec-002'],
    reason: 'Enables automatic masking of SSN and API keys during ingestion.',
    target_resource_ref: 'PII Redaction Policy v3',
    idempotency_key: 'idem-appr-002',
    version: 1,
    created_at: hoursAgo(3),
    expires_at: new Date(Date.now() + 48 * 3600_000).toISOString(),
    decisions: [],
  },
];

const MOCK_INSIGHTS = [
  {
    insight_id: 'ins-001',
    tenant_id: DEMO_ORG_ID,
    run_id: 'det-run-01',
    category: 'stale_knowledge',
    title: 'Vector Index Fragmentation Detected in Legal Corpus',
    summary: 'HNSW recall dropped by 2.4% after bulk document updates; reindexing recommended.',
    observed_facts: ['18,000 chunk updates recorded over 48 hours', 'Recall@10 shifted from 0.96 to 0.936'],
    inferred_explanation: 'Periodic HNSW graph compaction restores optimal recall.',
    limitations: ['Measured on synthetic benchmark subset'],
    evidence_refs: ['doc-arch-001'],
    evidence_records: [
      {
        evidence_id: 'ev-1',
        resource_ref: 'Enterprise RAG & Hybrid Search Architecture v2.4.pdf',
        source_type: 'document',
        snippet: 'Re-index HNSW segments when batch mutation ratio exceeds 15%.',
        validation_outcome: 'valid',
        verified_at: hoursAgo(1),
      },
    ],
    affected_resource_refs: ['doc-leg-006'],
    audience_roles: ['OrgAdmin', 'Manager'],
    impact_score: 0.88,
    relevance_score: 0.92,
    evidence_quality_score: 0.95,
    urgency_score: 0.74,
    novelty_score: 0.81,
    priority_score: 0.89,
    confidence_score: 0.91,
    status: 'published',
    dedup_key: 'hnsw-frag-legal',
    detector_id: 'detector-index-health',
    detector_version: '1.2.0',
    ranking_version: '2.0',
    created_at: hoursAgo(2),
    updated_at: hoursAgo(2),
  },
  {
    insight_id: 'ins-002',
    tenant_id: DEMO_ORG_ID,
    run_id: 'det-run-01',
    category: 'contradiction',
    title: 'Duplicate Policy Clauses Across Engineering & Security Docs',
    summary: 'Three overlapping data-retention sections found between SOC2 Policy and Cloud Runbook.',
    observed_facts: ['SOC2 Policy specifies 365-day log retention', 'Legacy runbook mentions 180-day rotation'],
    inferred_explanation: 'Consolidating retention clauses prevents contradictory RAG answers.',
    limitations: ['Applies to archive bucket policy only'],
    evidence_refs: ['doc-sec-002', 'doc-ops-003'],
    evidence_records: [
      {
        evidence_id: 'ev-2',
        resource_ref: 'Zero-Trust RBAC & SOC2 Compliance Policy.docx',
        source_type: 'document',
        snippet: 'Audit logs must be retained for a minimum of 365 days.',
        validation_outcome: 'valid',
        verified_at: hoursAgo(3),
      },
    ],
    affected_resource_refs: ['doc-sec-002', 'doc-ops-003'],
    audience_roles: ['OrgAdmin', 'Manager'],
    impact_score: 0.79,
    relevance_score: 0.86,
    evidence_quality_score: 0.91,
    urgency_score: 0.65,
    novelty_score: 0.77,
    priority_score: 0.82,
    confidence_score: 0.87,
    status: 'published',
    dedup_key: 'dup-retention-clause',
    detector_id: 'detector-contradiction',
    detector_version: '1.1.0',
    ranking_version: '2.0',
    created_at: hoursAgo(6),
    updated_at: hoursAgo(6),
  },
];

const MOCK_INCIDENTS = [
  {
    incident_id: 'inc-501',
    tenant_id: DEMO_ORG_ID,
    title: 'Elevated Embedding API Latency on Batch Ingestion',
    description: 'P95 embedding latency exceeded 1800ms during concurrent PPTX ingestion.',
    severity: 'medium',
    status: 'investigating',
    source_type: 'observability',
    source_id: 'alert-emb-01',
    owner_id: 'user-marcus-03',
    category: 'performance',
    fingerprint: 'fp-emb-latency-501',
    correlation_id: 'corr-inc-501',
    version: 1,
    signal_count: 3,
    created_at: hoursAgo(1.5),
    updated_at: hoursAgo(1),
  },
  {
    incident_id: 'inc-500',
    tenant_id: DEMO_ORG_ID,
    title: 'Confluence OAuth Token Near Expiration',
    description: 'Scheduled refresh token check flagged Confluence connector credential rotation.',
    severity: 'low',
    status: 'resolved',
    source_type: 'security',
    source_id: 'conn-confluence-02',
    owner_id: 'user-sarah-02',
    category: 'credentials',
    fingerprint: 'fp-oauth-500',
    correlation_id: 'corr-inc-500',
    version: 2,
    signal_count: 1,
    created_at: daysAgo(1),
    updated_at: hoursAgo(18),
  },
];

const MOCK_NOTIFICATIONS = [
  {
    id: 'notif-1',
    type: 'success',
    category: 'success',
    title: 'Ingestion Complete',
    body: 'Enterprise RAG Architecture v2.4.pdf indexed (148 chunks).',
    message: 'Enterprise RAG Architecture v2.4.pdf indexed (148 chunks).',
    action_url: '/documents',
    is_read: false,
    created_at: hoursAgo(1),
  },
  {
    id: 'notif-2',
    type: 'warning',
    category: 'warning',
    title: 'Approval Requested',
    body: 'SharePoint Legal Archive full sync awaiting OrgAdmin review.',
    message: 'SharePoint Legal Archive full sync awaiting OrgAdmin review.',
    action_url: '/agents/approvals',
    is_read: false,
    created_at: hoursAgo(2),
  },
  {
    id: 'notif-3',
    type: 'info',
    category: 'info',
    title: 'Knowledge Graph Updated',
    body: 'Added 8 entities and 9 semantic relationships from recent documents.',
    message: 'Added 8 entities and 9 semantic relationships from recent documents.',
    action_url: '/knowledge-graph',
    is_read: true,
    created_at: hoursAgo(5),
  },
  {
    id: 'notif-4',
    type: 'reminder',
    category: 'reminder',
    title: 'Architecture Review Scheduled',
    body: 'Database & Vector Indexing Review notes available.',
    message: 'Database & Vector Indexing Review notes available.',
    action_url: '/meetings',
    is_read: true,
    created_at: hoursAgo(12),
  },
];

const MOCK_ACTIVITY_EVENTS = [
  {
    id: 'act-1',
    actor: { id: DEMO_USER_ID, full_name: 'Alex Rivera' },
    action: 'INDEXED',
    resource_type: 'document',
    resource_id: 'doc-arch-001',
    resource_name: 'Enterprise RAG & Hybrid Search Architecture v2.4.pdf',
    occurred_at: hoursAgo(1),
  },
  {
    id: 'act-2',
    actor: { id: 'user-sarah-02', full_name: 'Sarah Chen' },
    action: 'UPDATED',
    resource_type: 'project',
    resource_id: 'proj-4444-5555-6666',
    resource_name: 'Enterprise Security & Audit Compliance',
    occurred_at: hoursAgo(2),
  },
  {
    id: 'act-3',
    actor: { id: 'user-elena-04', full_name: 'Elena Rostova' },
    action: 'GENERATED',
    resource_type: 'ai_summary',
    resource_id: 'doc-res-005',
    resource_name: 'Hybrid Reranking & Citation Grounding Benchmark.pdf',
    occurred_at: hoursAgo(4),
  },
  {
    id: 'act-4',
    actor: { id: 'user-marcus-03', full_name: 'Marcus Vance' },
    action: 'TRANSCRIBED',
    resource_type: 'meeting',
    resource_id: 'meet-1111',
    resource_name: 'Database Architecture & Vector Indexing Review',
    occurred_at: hoursAgo(6),
  },
  {
    id: 'act-5',
    actor: { id: DEMO_USER_ID, full_name: 'Alex Rivera' },
    action: 'ASSIGNED',
    resource_type: 'user',
    resource_id: 'user-priya-05',
    resource_name: 'Priya Nair → Hybrid RAG & Search',
    occurred_at: hoursAgo(9),
  },
];

function stripApiPrefix(rawUrl: string): string {
  const withoutQuery = rawUrl.split('?')[0] ?? rawUrl;
  return withoutQuery.replace(/^\/api\/v1/, '') || '/';
}

export function resolveMockApiResponse(
  method: string,
  rawUrl: string,
  body?: unknown,
  params?: Record<string, unknown>,
): unknown {
  const m = method.toUpperCase();
  const path = stripApiPrefix(rawUrl);

  // ── Health & Observability ──────────────────────────────────────────────
  if (path === '/health') {
    return {
      status: 'healthy',
      version: '1.0.0',
      environment: 'presentation',
      timestamp: now(),
      uptime_seconds: 86420,
      services: { database: 'healthy', redis: 'healthy', storage: 'healthy', api: 'healthy' },
    };
  }
  if (path === '/health/details') {
    return ok({
      status: 'healthy',
      database: { status: 'healthy', latency_ms: 4.2, dialect: 'postgresql+pgvector' },
      redis: { status: 'healthy', latency_ms: 1.1 },
      storage: { status: 'healthy', backend: 'local', free_gb: 142.5 },
    });
  }
  if (path === '/health/database') {
    return { status: 'healthy', latency_ms: 4.2, connections_active: 8, vector_extension_enabled: true, database_version: 'PostgreSQL 16.2' };
  }
  if (path === '/health/storage') {
    return { status: 'healthy', backend: 'local', used_bytes: MOCK_ORG.storage_used_bytes, quota_bytes: MOCK_ORG.storage_quota_bytes };
  }
  if (path === '/health/api') {
    return { status: 'healthy', requests_per_minute: 184, error_rate: 0.002, p95_latency_ms: 38 };
  }
  if (path === '/health/auth') {
    return { status: 'healthy', active_sessions: 27, mfa_enabled_ratio: 0.88 };
  }
  if (path === '/metrics/summary') {
    return ok({
      cpu_percent: 24.5,
      memory_percent: 48.2,
      active_workers: 4,
      queue_depth: 2,
      avg_response_ms: 34,
      requests_24h: 18420,
    });
  }

  // ── Auth & Users ────────────────────────────────────────────────────────
  if (path === '/auth/me') return ok(MOCK_USER);
  if (path === '/auth/login') {
    return ok({ access_token: 'mock_jwt_access_token_demo', refresh_token: 'mock_refresh_demo', token_type: 'bearer', user: MOCK_USER });
  }
  if (path === '/auth/logout') return ok({ message: 'Logged out' });
  if (path === '/users') return ok(paginated([MOCK_USER]));

  // ── Dashboard & Analytics ───────────────────────────────────────────────
  if (path === '/dashboard') {
    return ok({
      user: MOCK_USER,
      organization: MOCK_ORG,
      kpi: {
        total_projects: MOCK_PROJECTS.length,
        total_documents: 128,
        total_members: 42,
        upcoming_meetings: 4,
        storage_used_bytes: MOCK_ORG.storage_used_bytes,
        storage_quota_bytes: MOCK_ORG.storage_quota_bytes,
        ai_queries_today: 316,
      },
      greeting_time_of_day: 'morning',
    });
  }
  if (path === '/activity' || path === '/activity-logs') {
    const filter = String(params?.filter ?? 'all').toLowerCase();
    const filtered =
      filter && filter !== 'all'
        ? MOCK_ACTIVITY_EVENTS.filter((e) => e.resource_type.toLowerCase() === filter)
        : MOCK_ACTIVITY_EVENTS;
    const page = Number(params?.page ?? 1);
    const pageSize = Number(params?.page_size ?? 10);
    return ok(paginated(filtered, page, pageSize));
  }
  if (path === '/projects/recent') return ok(MOCK_PROJECTS);
  if (path === '/documents/recent') {
    const extMap: Record<string, string> = {
      'application/pdf': 'pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
      'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'pptx',
      'text/markdown': 'md',
    };
    return ok(
      MOCK_DOCUMENTS.map((d) => ({
        ...d,
        file_type: extMap[d.file_type] ?? d.file_type,
        uploaded_at: d.created_at,
        last_accessed_at: d.updated_at,
        ai_summary_available: true,
      })),
    );
  }
  if (path === '/notifications') {
    const unreadOnly = Boolean(params?.unread_only);
    const filtered = unreadOnly
      ? MOCK_NOTIFICATIONS.filter((n) => !n.is_read)
      : MOCK_NOTIFICATIONS;
    const page = Number(params?.page ?? 1);
    const pageSize = Number(params?.page_size ?? 10);
    return ok(paginated(filtered, page, pageSize));
  }
  if (path.startsWith('/notifications/') && path.endsWith('/read') && m === 'PATCH') {
    const id = path.split('/')[2];
    const target = MOCK_NOTIFICATIONS.find((n) => n.id === id);
    if (target) target.is_read = true;
    return ok(target ?? MOCK_NOTIFICATIONS[0]);
  }
  if (path.endsWith('/read-all')) {
    let count = 0;
    MOCK_NOTIFICATIONS.forEach((n) => {
      if (!n.is_read) {
        n.is_read = true;
        count += 1;
      }
    });
    return ok({ success: true, updated_count: count, marked_count: count });
  }
  if (path === '/analytics/summary') {
    const period = String(params?.period ?? 'week');
    const factor = period === 'year' ? 12 : period === 'quarter' ? 4 : period === 'month' ? 2 : 1;
    const labels =
      period === 'year'
        ? ['Q1', 'Q2', 'Q3', 'Q4']
        : period === 'quarter'
          ? ['W1', 'W3', 'W5', 'W7', 'W9', 'W11']
          : period === 'month'
            ? ['Wk 1', 'Wk 2', 'Wk 3', 'Wk 4']
            : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const baseDocs = [14, 22, 18, 29, 25, 9, 11];
    const baseUsers = [26, 34, 38, 41, 35, 14, 16];
    const baseAi = [190, 245, 310, 340, 295, 110, 125];
    return ok({
      period,
      documents_uploaded: labels.map((label, i) => ({
        label,
        value: baseDocs[i % baseDocs.length] * factor,
      })),
      active_users: labels.map((label, i) => ({
        label,
        value: Math.min(42, baseUsers[i % baseUsers.length] + (factor > 1 ? 4 : 0)),
      })),
      new_members: labels.map((label, i) => ({
        label,
        value: ((i % 3) + (factor > 1 ? 1 : 0)),
      })),
      project_distribution: [
        { status: 'ACTIVE', count: 3 },
        { status: 'COMPLETED', count: 1 },
        { status: 'ARCHIVED', count: 1 },
      ],
      ai_usage_trend: labels.map((label, i) => ({
        label,
        value: baseAi[i % baseAi.length] * factor,
      })),
      search_trend: labels.map((label, i) => ({
        label,
        value: Math.round(baseAi[i % baseAi.length] * 1.15 * factor),
      })),
    });
  }
  if (path === '/analytics/dashboard' || path === '/analytics/kpis' || path === '/analytics/knowledge-health') {
    const healthScore = {
      overall_score: 91,
      rating: 'EXCELLENT',
      coverage_score: 94,
      freshness_score: 88,
      quality_score: 93,
      retrieval_score: 95,
      duplicate_penalty: 4,
      department_breakdown: [
        { department: 'Platform & AI Engineering', score: 94, rating: 'EXCELLENT', document_count: 68 },
        { department: 'Security & Compliance', score: 90, rating: 'EXCELLENT', document_count: 38 },
        { department: 'Cloud Operations & SRE', score: 86, rating: 'GOOD', document_count: 22 },
      ],
      identified_gaps: [
        '2 legacy runbooks in Cloud Operations & SRE have not been updated in >90 days.',
        'Cross-border GDPR addendum lacks automated Spanish/German translations.',
      ],
    };
    const kpis = {
      active_users: 38,
      documents_uploaded: 128,
      ai_queries: 4820,
      search_success_rate: 0.964,
      avg_response_time_ms: 41,
      storage_used_bytes: MOCK_ORG.storage_used_bytes,
      storage_capacity_bytes: MOCK_ORG.storage_quota_bytes,
      knowledge_health_score: 91,
    };
    if (path === '/analytics/kpis') return ok(kpis);
    if (path === '/analytics/knowledge-health') return ok(healthScore);
    return ok({
      health_score: healthScore,
      kpis,
      active_anomalies_count: 2,
      top_recommendations_count: 3,
      executive_summary:
        'Enterprise Knowledge Health is rated EXCELLENT (91/100). Hybrid RAG retrieval averages 41ms with a 96.4% citation grounding rate across 128 indexed documents. Storage utilization is healthy at 35.8% with >240 days of projected capacity runway.',
    });
  }
  if (path === '/analytics/trends') {
    const periodDays = Number(params?.period_days ?? 30);
    return ok({
      period_days: periodDays,
      document_growth: [
        { date: 'W1', value: 96 },
        { date: 'W2', value: 108 },
        { date: 'W3', value: 119 },
        { date: 'W4', value: 128 },
      ],
      ai_query_volume: [
        { date: 'W1', value: 840 },
        { date: 'W2', value: 1120 },
        { date: 'W3', value: 1380 },
        { date: 'W4', value: 1480 },
      ],
      department_activity: [
        { department: 'Platform & AI Engineering', document_count: 68, query_count: 2640 },
        { department: 'Security & Compliance', document_count: 38, query_count: 1420 },
        { department: 'Cloud Operations & SRE', document_count: 22, query_count: 760 },
      ],
    });
  }
  if (path === '/analytics/predictions') {
    const horizonDays = Number(params?.horizon_days ?? 30);
    return ok({
      horizon_days: horizonDays,
      document_forecast: {
        current_value: 128,
        projected_value: Math.round(128 + horizonDays * 1.4),
        growth_rate_pct: 18.5,
        confidence_lower: Math.round(128 + horizonDays * 1.1),
        confidence_upper: Math.round(128 + horizonDays * 1.8),
      },
      storage_runway: {
        current_usage_bytes: MOCK_ORG.storage_used_bytes,
        capacity_bytes: MOCK_ORG.storage_quota_bytes,
        days_to_85_pct: 184,
        days_to_full: 242,
        is_critical: false,
      },
      query_volume_forecast: {
        current_daily_avg: 316,
        projected_daily_avg: 410,
        monthly_tokens_projected: 18400000,
      },
    });
  }
  if (path === '/analytics/anomalies') {
    const items = [
      {
        id: 'anom-1',
        metric_name: 'embedding_batch_latency_ms',
        anomaly_type: 'RETRIEVAL_DEGRADATION',
        severity: 'MEDIUM',
        description: 'P95 embedding latency rose 2.6σ above 7-day baseline during bulk PPTX ingestion.',
        deviation_score: 2.64,
        detected_at: hoursAgo(2),
        resolved_at: null,
      },
      {
        id: 'anom-2',
        metric_name: 'storage_daily_delta_mb',
        anomaly_type: 'STORAGE_SPIKE',
        severity: 'LOW',
        description: 'Legal archive sync ingested 1.4 GB of PDF artifacts in a single window.',
        deviation_score: 2.12,
        detected_at: hoursAgo(8),
        resolved_at: hoursAgo(5),
      },
    ];
    return ok({ total_detected: items.length, anomalies: items });
  }
  if (path === '/analytics/recommendations') {
    const recs = [
      {
        id: 'rec-1',
        category: 'DEDUPLICATE',
        title: 'Consolidate Overlapping Data-Retention Clauses',
        description: 'Three near-duplicate retention sections exist across SOC2 Policy and Cloud Runbook.',
        impact_score: 8.8,
        effort_score: 2.5,
        priority_index: 3.52,
        status: 'ACTIVE',
      },
      {
        id: 'rec-2',
        category: 'COVERAGE',
        title: 'Index Missing SRE Disaster Recovery Diagrams',
        description: 'Enable EasyOCR rasterization on 4 scanned architecture PDFs in Cloud Operations.',
        impact_score: 9.1,
        effort_score: 3.0,
        priority_index: 3.03,
        status: 'ACTIVE',
      },
      {
        id: 'rec-3',
        category: 'ARCHIVE',
        title: 'Archive Stale Q2 Migration Artifacts',
        description: 'Move 9 superseded migration checklists to cold archive to improve RAG precision.',
        impact_score: 7.4,
        effort_score: 2.0,
        priority_index: 3.7,
        status: 'ACTIVE',
      },
    ];
    return ok({ total_recommendations: recs.length, recommendations: recs });
  }

  // ── Search, Documents, Projects, Meetings, Tasks ────────────────────────
  if (path === '/search') {
    const q = String(params?.q ?? '').trim();
    const searchItems = [
      ...MOCK_DOCUMENTS.map((d, i) => ({
        type: 'document',
        id: d.id,
        title: d.title,
        subtitle: d.ai_summary,
        url: `/documents?id=${d.id}`,
        icon: 'file-text',
        relevance_score: Number((0.97 - i * 0.03).toFixed(2)),
      })),
      ...MOCK_PROJECTS.map((p, i) => ({
        type: 'project',
        id: p.id,
        title: p.name,
        subtitle: p.description,
        url: `/projects?id=${p.id}`,
        icon: 'folder',
        relevance_score: Number((0.93 - i * 0.03).toFixed(2)),
      })),
      ...MOCK_MEMBERS.map((mem, i) => ({
        type: 'user',
        id: mem.id,
        title: mem.full_name,
        subtitle: `${mem.role} · ${mem.email}`,
        url: `/members`,
        icon: 'user',
        relevance_score: Number((0.89 - i * 0.02).toFixed(2)),
      })),
    ];
    const filtered = q
      ? searchItems.filter(
          (it) =>
            it.title.toLowerCase().includes(q.toLowerCase()) ||
            it.subtitle.toLowerCase().includes(q.toLowerCase()),
        )
      : searchItems;
    return ok({
      query: q,
      total: filtered.length,
      items: filtered,
    });
  }
  if (path === '/search/hybrid') {
    return ok({
      results: MOCK_DOCUMENTS.map((d, i) => ({
        id: d.id,
        document_id: d.id,
        title: d.title,
        snippet: d.ai_summary,
        score: Number((0.96 - i * 0.04).toFixed(2)),
        file_type: d.file_type,
      })),
      total: MOCK_DOCUMENTS.length,
      latency_ms: 36,
    });
  }
  if (path === '/documents') {
    let filtered = [...MOCK_DOCUMENTS];
    const category = params?.category as string | undefined;
    const status = params?.status as string | undefined;
    const projectId = params?.project_id as string | undefined;
    const search = (params?.search as string | undefined)?.toLowerCase();
    if (category) filtered = filtered.filter((d) => d.category === category);
    if (status) filtered = filtered.filter((d) => d.status === status);
    if (projectId) filtered = filtered.filter((d) => d.project_id === projectId);
    if (search) {
      filtered = filtered.filter(
        (d) =>
          (d.title ?? '').toLowerCase().includes(search) ||
          d.filename.toLowerCase().includes(search) ||
          d.tags.some((t) => t.toLowerCase().includes(search)),
      );
    }
    const page = Number(params?.page ?? 1);
    const pageSize = Number(params?.page_size ?? 20);
    return ok(paginated(filtered, page, pageSize));
  }
  if (path.startsWith('/documents/') && m === 'GET') {
    const id = path.split('/')[2];
    const doc = MOCK_DOCUMENTS.find((d) => d.id === id) ?? MOCK_DOCUMENTS[0];
    return ok(doc);
  }
  if (path.startsWith('/documents/') && m === 'PATCH') {
    const id = path.split('/')[2];
    const idx = MOCK_DOCUMENTS.findIndex((d) => d.id === id);
    if (idx !== -1 && body && typeof body === 'object') {
      MOCK_DOCUMENTS[idx] = {
        ...MOCK_DOCUMENTS[idx],
        ...(body as Record<string, unknown>),
        updated_at: now(),
      } as (typeof MOCK_DOCUMENTS)[number];
      return ok(MOCK_DOCUMENTS[idx]);
    }
    return ok(MOCK_DOCUMENTS[0]);
  }
  if (path.startsWith('/documents/') && m === 'DELETE') {
    const id = path.split('/')[2];
    const idx = MOCK_DOCUMENTS.findIndex((d) => d.id === id);
    if (idx !== -1) MOCK_DOCUMENTS.splice(idx, 1);
    return ok({ document_id: id, deleted: true });
  }
  if (path === '/projects') {
    if (m === 'POST' && body && typeof body === 'object') {
      const b = body as Record<string, unknown>;
      const created = {
        id: `proj-${Date.now()}`,
        organization_id: DEMO_ORG_ID,
        team_id: (b.team_id as string | null) ?? 'team-rag',
        owner_id: DEMO_USER_ID,
        name: String(b.name ?? 'New Project'),
        description: String(b.description ?? ''),
        status: String(b.status ?? 'ACTIVE'),
        priority: String(b.priority ?? 'MEDIUM'),
        timeline: String(b.timeline ?? 'Q4 2026'),
        progress_percent: 0,
        document_count: 0,
        meeting_count: 0,
        task_count: 0,
        team_members: [{ id: DEMO_USER_ID, full_name: 'Alex Rivera' }],
        is_deleted: false,
        created_at: now(),
        updated_at: now(),
      };
      MOCK_PROJECTS.unshift(created as (typeof MOCK_PROJECTS)[number]);
      return ok(created);
    }
    let filtered = [...MOCK_PROJECTS];
    const statusFilter = params?.status as string | undefined;
    const priorityFilter = params?.priority as string | undefined;
    const teamFilter = params?.team_id as string | undefined;
    const search = (params?.search as string | undefined)?.toLowerCase();
    if (statusFilter) filtered = filtered.filter((p) => p.status === statusFilter);
    if (priorityFilter) filtered = filtered.filter((p) => p.priority === priorityFilter);
    if (teamFilter) filtered = filtered.filter((p) => p.team_id === teamFilter);
    if (search) {
      filtered = filtered.filter(
        (p) =>
          p.name.toLowerCase().includes(search) ||
          p.description.toLowerCase().includes(search),
      );
    }
    return ok(paginated(filtered));
  }
  if (path.startsWith('/projects/') && m === 'PATCH') {
    const projectId = path.split('/')[2];
    const idx = MOCK_PROJECTS.findIndex((p) => p.id === projectId);
    if (idx !== -1 && body && typeof body === 'object') {
      MOCK_PROJECTS[idx] = {
        ...MOCK_PROJECTS[idx],
        ...(body as Record<string, unknown>),
        updated_at: now(),
      } as (typeof MOCK_PROJECTS)[number];
      return ok(MOCK_PROJECTS[idx]);
    }
    return ok(MOCK_PROJECTS[0]);
  }
  if (path.startsWith('/projects/') && m === 'DELETE') {
    const projectId = path.split('/')[2];
    const idx = MOCK_PROJECTS.findIndex((p) => p.id === projectId);
    if (idx !== -1) MOCK_PROJECTS.splice(idx, 1);
    return ok({ id: projectId });
  }
  if (path === '/meetings') {
    return ok(
      paginated([
        {
          id: 'meet-1111',
          organization_id: DEMO_ORG_ID,
          project_id: 'proj-1111-2222-3333',
          organizer_id: DEMO_USER_ID,
          title: 'Database Architecture & Vector Indexing Review',
          scheduled_start: hoursAgo(24),
          scheduled_end: hoursAgo(23),
          summary_text: 'Validated PostgreSQL 16 schema, tenant FK constraints, and pgvector HNSW indexing.',
          is_deleted: false,
          created_at: daysAgo(2),
        },
      ]),
    );
  }
  if (path === '/tasks') {
    return ok(
      paginated([
        {
          id: 'task-1',
          organization_id: DEMO_ORG_ID,
          project_id: 'proj-1111-2222-3333',
          title: 'Validate pgvector HNSW index latency under load',
          priority: 'CRITICAL',
          status: 'IN_PROGRESS',
          created_at: daysAgo(3),
        },
      ]),
    );
  }

  // ── Ingestion ───────────────────────────────────────────────────────────
  if (path === '/ingestion/jobs') {
    const statusFilter = params?.status as string | undefined;
    const docFilter = params?.document_id as string | undefined;
    let filtered = [...MOCK_INGESTION_JOBS];
    if (statusFilter) filtered = filtered.filter((j) => j.status === statusFilter);
    if (docFilter) filtered = filtered.filter((j) => j.document_id === docFilter);
    const page = Number(params?.page ?? 1);
    const pageSize = Number(params?.page_size ?? 10);
    return ok(paginated(filtered, page, pageSize));
  }
  if (path.startsWith('/ingestion/status/')) {
    const jobId = path.split('/')[3];
    const job = MOCK_INGESTION_JOBS.find((j) => j.job_id === jobId) ?? MOCK_INGESTION_JOBS[0];
    return ok(job);
  }
  if (path === '/ingestion/statistics') {
    return ok({
      organization_id: DEMO_ORG_ID,
      total_jobs: 128,
      completed_jobs: 124,
      failed_jobs: 1,
      pending_jobs: 3,
      total_chunks_indexed: 14820,
      average_duration_seconds: 3.42,
      average_throughput_pages_per_minute: 42.5,
      ocr_utilization_percent: 28.4,
      retry_success_rate_percent: 96.8,
    });
  }
  if (path === '/ingestion/start') {
    const b = (body as { document_id?: string } | undefined) ?? {};
    const docId = b.document_id ?? 'doc-arch-001';
    const doc = MOCK_DOCUMENTS.find((d) => d.id === docId);
    const newJob = {
      job_id: `job-ing-${Date.now()}`,
      document_id: docId,
      document_title: doc?.title ?? `Document ${docId}`,
      status: 'COMPLETED',
      current_stage: 'INDEXING',
      progress_percent: 100,
      total_pages: 12,
      processed_pages: 12,
      chunks_generated: 48,
      embeddings_generated: 48,
      ocr_applied: false,
      retry_count: 0,
      duration_seconds: 2.1,
      created_at: now(),
      started_at: now(),
      completed_at: now(),
    };
    MOCK_INGESTION_JOBS.unshift(newJob as (typeof MOCK_INGESTION_JOBS)[number]);
    return ok({
      job_id: newJob.job_id,
      document_id: docId,
      status: 'PENDING',
      queue_name: 'ingestion-default',
      enqueued_at: now(),
    });
  }
  if (path.startsWith('/ingestion/retry/')) {
    const jobId = path.split('/')[3];
    const job = MOCK_INGESTION_JOBS.find((j) => j.job_id === jobId);
    if (job) {
      job.status = 'RETRYING';
      job.retry_count += 1;
    }
    return ok({
      job_id: jobId ?? 'job-ing-104',
      status: 'RETRYING',
      retry_count: job?.retry_count ?? 1,
      enqueued_at: now(),
    });
  }

  // ── RAG & Assistant ─────────────────────────────────────────────────────
  if (path === '/rag/query' || path === '/chat/query' || path === '/assistant/chat') {
    const q = (body as { query?: string; message?: string } | undefined)?.query ??
      (body as { message?: string } | undefined)?.message ??
      'How does KEEP ensure zero-hallucination retrieval?';
    return ok({
      query_id: `q-${Date.now()}`,
      session_id: 'sess-demo-01',
      query: q,
      answer:
        'KEEP combines dense vector similarity (pgvector HNSW) with sparse BM25 lexical matching using Reciprocal Rank Fusion (RRF) [1], then grounds every response with verifiable document citations and organization-scoped RBAC filters [2].',
      confidence_score: 0.95,
      is_grounded: true,
      processing_time_ms: 42,
      citations: [
        {
          citation_id: 'cit-1',
          document_id: 'doc-arch-001',
          document_title: 'Enterprise RAG & Hybrid Search Architecture v2.4.pdf',
          page_number: 4,
          section: 'Hybrid Retrieval & RRF',
          chunk_id: 'chunk-arch-12',
          similarity_score: 0.96,
          excerpt: 'Dense embeddings (1536-dim) are fused with BM25 lexical scores using Reciprocal Rank Fusion (k=60) before cross-encoder reranking.',
        },
        {
          citation_id: 'cit-2',
          document_id: 'doc-sec-002',
          document_title: 'Zero-Trust RBAC & SOC2 Compliance Policy.docx',
          page_number: 2,
          section: 'Tenant Isolation',
          chunk_id: 'chunk-sec-07',
          similarity_score: 0.91,
          excerpt: 'All vector and relational queries enforce strict organization_id filtering prior to context assembly.',
        },
      ],
      retrieval_metrics: {
        dense_candidates: 24,
        sparse_candidates: 18,
        reranked_candidates: 6,
        latency_retrieval_ms: 19,
        latency_generation_ms: 23,
        tokens_prompt: 1120,
        tokens_completion: 148,
      },
    });
  }
  if (path === '/rag/history' || path === '/assistant/history') {
    return ok({
      sessions: [
        {
          session_id: 'sess-demo-01',
          title: 'Hybrid RAG & Zero-Trust Architecture',
          created_at: hoursAgo(4),
          updated_at: hoursAgo(1),
          message_count: 2,
          messages: [
            { message_id: 'm1', role: 'user', content: 'Summarize our hybrid RAG retrieval pipeline.', created_at: hoursAgo(4) },
            {
              message_id: 'm2',
              role: 'assistant',
              content: 'KEEP uses pgvector HNSW dense search fused with BM25 lexical ranking and strict tenant isolation.',
              created_at: hoursAgo(4),
            },
          ],
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    });
  }
  if (path === '/rag/statistics') {
    return ok({ total_queries: 4820, avg_confidence: 0.94, grounded_rate: 0.97, avg_latency_ms: 42 });
  }
  if (path.startsWith('/rag/citations/')) {
    const chunkId = path.split('/')[3] ?? 'chunk-arch-12';
    const isSec = chunkId.includes('sec');
    return ok({
      citation_id: isSec ? 'cit-2' : 'cit-1',
      chunk_id: chunkId,
      document_id: isSec ? 'doc-sec-002' : 'doc-arch-001',
      document_title: isSec
        ? 'Zero-Trust RBAC & SOC2 Compliance Policy.docx'
        : 'Enterprise RAG & Hybrid Search Architecture v2.4.pdf',
      chunk_index: isSec ? 7 : 12,
      page_number: isSec ? 2 : 4,
      section: isSec ? 'Tenant Isolation' : 'Hybrid Retrieval & RRF',
      highlighted_excerpt: isSec
        ? 'All vector and relational queries enforce strict organization_id filtering prior to context assembly.'
        : 'Dense embeddings (1536-dim) are fused with BM25 lexical scores using Reciprocal Rank Fusion (k=60) before cross-encoder reranking.',
      full_content: isSec
        ? 'Section 2.1 — Zero-Trust Tenant Isolation\n\nAll organizational data—relational records, vector embeddings, and binary files—is strictly partitioned by organization_id. All vector and relational queries enforce strict organization_id filtering prior to context assembly. Cross-tenant access is blocked at both middleware and repository layers.'
        : 'Section 4.2 — Hybrid Retrieval & RRF\n\nKEEP executes parallel dense and sparse retrieval across tenant-scoped document chunks. Dense embeddings (1536-dim) are fused with BM25 lexical scores using Reciprocal Rank Fusion (k=60) before cross-encoder reranking. End-to-end retrieval p95 latency averages 41ms.',
    });
  }
  if (path === '/assistant/workflows') return ok({ workflows: [] });
  if (path === '/assistant/recommendations') return ok({ recommendations: MOCK_INSIGHTS });

  // ── Knowledge Graph ─────────────────────────────────────────────────────
  if (path === '/graph/entities') return ok(MOCK_KG_ENTITIES);
  if (path === '/graph/relationships') return ok(MOCK_KG_RELATIONSHIPS);
  if (path === '/graph/explorer') {
    const explorerNodes = [
      { id: 'ent-1', label: 'PostgreSQL 16 + pgvector', type: 'TECHNOLOGY', val: 18 },
      { id: 'ent-2', label: 'Hybrid RAG Pipeline', type: 'PROJECT', val: 22 },
      { id: 'ent-3', label: 'Zero-Trust RBAC Engine', type: 'POLICY', val: 16 },
      { id: 'ent-4', label: 'Alex Rivera', type: 'EMPLOYEE', val: 15 },
      { id: 'ent-5', label: 'Platform & AI Engineering', type: 'DEPARTMENT', val: 14 },
      { id: 'ent-6', label: 'Enterprise RAG Architecture v2.4.pdf', type: 'DOCUMENT', val: 12 },
      { id: 'ent-7', label: 'Sarah Chen', type: 'EMPLOYEE', val: 13 },
      { id: 'ent-8', label: 'SOC2 Compliance Policy.docx', type: 'DOCUMENT', val: 11 },
    ];
    const explorerLinks = [
      { source: 'ent-2', target: 'ent-1', label: 'DEPENDS_ON', weight: 0.98 },
      { source: 'ent-2', target: 'ent-3', label: 'GOVERNED_BY', weight: 0.95 },
      { source: 'ent-4', target: 'ent-2', label: 'LEADS', weight: 0.97 },
      { source: 'ent-4', target: 'ent-5', label: 'WORKS_IN', weight: 0.94 },
      { source: 'ent-4', target: 'ent-6', label: 'AUTHORED', weight: 0.92 },
      { source: 'ent-6', target: 'ent-2', label: 'REFERENCES', weight: 0.91 },
      { source: 'ent-7', target: 'ent-3', label: 'OWNED_BY', weight: 0.96 },
      { source: 'ent-7', target: 'ent-8', label: 'AUTHORED', weight: 0.9 },
      { source: 'ent-8', target: 'ent-3', label: 'APPLIES_TO', weight: 0.93 },
    ];
    const typeFilter = params?.entity_type as string | undefined;
    const filteredNodes = typeFilter && typeFilter !== 'ALL'
      ? explorerNodes.filter((n) => n.type === typeFilter)
      : explorerNodes;
    const nodeIds = new Set(filteredNodes.map((n) => n.id));
    const filteredLinks = explorerLinks.filter(
      (l) => nodeIds.has(l.source) && nodeIds.has(l.target),
    );
    return ok({
      nodes: filteredNodes,
      links: filteredLinks,
      metrics: {
        total_entities: explorerNodes.length,
        total_relationships: explorerLinks.length,
        density: 0.3214,
        top_hub: 'Hybrid RAG Pipeline',
      },
    });
  }
  if (path.startsWith('/graph/entity/')) {
    const entityId = path.split('/')[3] ?? 'ent-2';
    const found = MOCK_KG_ENTITIES.find((e) => e.id === entityId) ?? MOCK_KG_ENTITIES[1];
    return ok({
      id: found.id,
      organization_id: DEMO_ORG_ID,
      name: found.name,
      entity_type: found.entity_type.toUpperCase(),
      properties: { ...found.properties, description: found.description },
      in_degree: 3,
      out_degree: 2,
      created_at: found.created_at,
    });
  }
  if (path.startsWith('/graph/relationships/')) {
    const entityId = path.split('/')[3] ?? 'ent-2';
    return ok({
      entity_id: entityId,
      outgoing_relationships: [
        {
          relationship_id: 'rel-1',
          target_entity_id: 'ent-1',
          target_entity_name: 'PostgreSQL 16 + pgvector',
          target_entity_type: 'TECHNOLOGY',
          relation_type: 'DEPENDS_ON',
          weight: 0.98,
        },
        {
          relationship_id: 'rel-2',
          target_entity_id: 'ent-3',
          target_entity_name: 'Zero-Trust RBAC Engine',
          target_entity_type: 'POLICY',
          relation_type: 'GOVERNED_BY',
          weight: 0.95,
        },
      ],
      incoming_relationships: [
        {
          relationship_id: 'rel-3',
          source_entity_id: 'ent-4',
          source_entity_name: 'Alex Rivera',
          source_entity_type: 'EMPLOYEE',
          relation_type: 'LEADS',
          weight: 0.97,
        },
      ],
    });
  }
  if (path.startsWith('/graph/impact/')) {
    const entityId = path.split('/')[3] ?? 'ent-2';
    return ok({
      root_entity: { id: entityId, name: 'Hybrid RAG Pipeline', entity_type: 'PROJECT' },
      affected_departments: ['Platform & AI Engineering', 'Security & Compliance'],
      dependent_projects: ['Knowledge Engine Core Scaling', 'Autonomous Research & Agent Governance'],
      impacted_tasks_count: 7,
      severity_score: 0.84,
      dependency_tree: [
        { id: 'ent-1', name: 'PostgreSQL 16 + pgvector', entity_type: 'TECHNOLOGY', depth: 1, relation: 'DEPENDS_ON' },
        { id: 'ent-3', name: 'Zero-Trust RBAC Engine', entity_type: 'POLICY', depth: 1, relation: 'GOVERNED_BY' },
        { id: 'ent-6', name: 'Enterprise RAG Architecture v2.4.pdf', entity_type: 'DOCUMENT', depth: 2, relation: 'REFERENCES' },
      ],
    });
  }
  if (path === '/graph/expertise') {
    const topic = String(params?.topic ?? 'Intelligence');
    return ok({
      topic,
      experts: [
        {
          user_id: DEMO_USER_ID,
          full_name: 'Alex Rivera',
          department: 'Platform & AI Engineering',
          score: 0.97,
          authored_documents_count: 14,
          contributed_projects: ['Knowledge Engine Core Scaling'],
          evidence_citations: ['Enterprise RAG Architecture v2.4.pdf'],
        },
        {
          user_id: 'user-sarah-02',
          full_name: 'Sarah Chen',
          department: 'Security & Compliance',
          score: 0.94,
          authored_documents_count: 9,
          contributed_projects: ['Enterprise Security & Audit Compliance'],
          evidence_citations: ['Zero-Trust RBAC & SOC2 Compliance Policy.docx'],
        },
        {
          user_id: 'user-elena-04',
          full_name: 'Elena Rostova',
          department: 'Platform & AI Engineering',
          score: 0.91,
          authored_documents_count: 7,
          contributed_projects: ['Autonomous Research & Agent Governance'],
          evidence_citations: ['2026 Enterprise AI Product Roadmap.pptx'],
        },
      ],
    });
  }
  if (path === '/graph/build') {
    return ok({
      organization_id: DEMO_ORG_ID,
      entities_created: 8,
      entities_updated: 0,
      relationships_created: 9,
      duration_seconds: 1.4,
      total_entities: 8,
      total_relationships: 9,
    });
  }
  if (path === '/graph/update') {
    return ok({
      entities_extracted: 2,
      relationships_extracted: 2,
      extracted_entities: [],
      extracted_relationships: [],
    });
  }
  if (path.startsWith('/graph/query')) {
    return ok({
      nodes: MOCK_KG_ENTITIES.map((e, i) => ({ id: e.id, name: e.name, entity_type: e.entity_type, depth: i })),
      edges: MOCK_KG_RELATIONSHIPS.map((r) => ({ source: r.source_entity_id, target: r.target_entity_id, relation_type: r.relation_type, weight: r.weight })),
      total_paths: 3,
      max_depth_reached: 2,
    });
  }

  // ── Connectors, Collaboration, Workflows, Plugins, Security ─────────────
  if (path === '/connectors/list') {
    const category = params?.category as string | undefined;
    const status = params?.status as string | undefined;
    let filtered = [...MOCK_CONNECTORS];
    if (category) filtered = filtered.filter((c) => c.platform_category === category);
    if (status) filtered = filtered.filter((c) => c.status === status);
    return ok({ connectors: filtered, total: filtered.length });
  }
  if (path === '/connectors/logs') {
    return ok({
      logs: [
        {
          id: 'clog-1',
          connector_id: 'conn-gdrive-01',
          connector_name: 'Google Drive Enterprise',
          status: 'COMPLETED',
          documents_added: 14,
          documents_updated: 6,
          documents_deleted: 0,
          duration_ms: 1820,
          started_at: hoursAgo(1),
        },
        {
          id: 'clog-2',
          connector_id: 'conn-confluence-02',
          connector_name: 'Engineering Confluence',
          status: 'COMPLETED',
          documents_added: 5,
          documents_updated: 11,
          documents_deleted: 1,
          duration_ms: 1410,
          started_at: hoursAgo(2),
        },
      ],
      total: 2,
    });
  }
  if (path === '/connectors/sync') return ok({ job_id: `sync-${Date.now()}`, status: 'RUNNING' });
  if (path === '/workspaces') {
    return ok({
      total: 2,
      workspaces: [
        { id: 'ws-01', name: 'Architecture Review Board', member_count: 8, updated_at: hoursAgo(2) },
        { id: 'ws-02', name: 'SOC2 Audit Preparation', member_count: 5, updated_at: daysAgo(1) },
      ],
    });
  }
  if (path === '/workflows') {
    return ok({
      items: [
        { id: 'wf-01', name: 'Auto-Ingest & Tag Compliance Docs', status: 'ACTIVE', trigger: 'document.uploaded', runs: 142 },
        { id: 'wf-02', name: 'Weekly Knowledge Health Digest', status: 'ACTIVE', trigger: 'schedule.weekly', runs: 24 },
      ],
      total: 2,
    });
  }
  if (path === '/workflows/templates') return ok({ items: [], total: 0 });
  if (path === '/workflows/approvals/pending') return ok({ items: [], total: 0 });
  if (path === '/workflows/analytics') return ok({ total_runs: 166, success_rate: 0.98, avg_duration_ms: 820 });
  if (path === '/plugins/list') {
    return ok([
      {
        id: 'plg-1',
        plugin_id: 'easyocr-multimodal',
        name: 'EasyOCR Multimodal Extractor',
        version: '2.0.1',
        category: 'AI',
        status: 'ACTIVE',
        is_enabled: true,
        developer: 'KEEP Core Labs',
        description: 'High-accuracy multilingual OCR & scanned PDF table extraction.',
        permissions: ['document.read', 'ingestion.write'],
        event_hooks: ['document.uploaded'],
        configuration: { languages: ['en'], confidence_threshold: 0.7 },
        installed_at: daysAgo(14),
      },
      {
        id: 'plg-2',
        plugin_id: 'pii-redaction-guard',
        name: 'PII Redaction Guard',
        version: '1.4.0',
        category: 'WORKFLOW',
        status: 'ACTIVE',
        is_enabled: true,
        developer: 'Security Guild',
        description: 'Detects and masks sensitive PII tokens prior to vector indexing.',
        permissions: ['document.read', 'audit.write'],
        event_hooks: ['ingestion.pre_chunk'],
        configuration: { mode: 'STRICT' },
        installed_at: daysAgo(10),
      },
    ]);
  }
  if (path === '/plugins/marketplace') {
    return ok([
      {
        id: 'mkt-1',
        plugin_id: 'easyocr-multimodal',
        name: 'EasyOCR Multimodal Extractor',
        description: 'High-accuracy multilingual OCR & scanned PDF table extraction.',
        category: 'AI',
        developer: 'KEEP Core Labs',
        version: '2.0.1',
        verification_tier: 'CERTIFIED',
        rating: 4.9,
        installs_count: 1420,
        is_installed: true,
        min_keep_version: '1.0.0',
        max_keep_version: '2.0.0',
        permissions: ['document.read', 'ingestion.write'],
        event_hooks: ['document.uploaded'],
      },
      {
        id: 'mkt-2',
        plugin_id: 'slack-knowledge-digest',
        name: 'Slack Knowledge Digest',
        description: 'Streams verified citation summaries and governance alerts to Slack channels.',
        category: 'INTEGRATION',
        developer: 'Enterprise Integrations',
        version: '1.2.0',
        verification_tier: 'VERIFIED',
        rating: 4.7,
        installs_count: 890,
        is_installed: false,
        min_keep_version: '1.0.0',
        max_keep_version: '2.0.0',
        permissions: ['notification.send'],
        event_hooks: ['insight.published'],
      },
    ]);
  }
  if (path === '/plugins/logs') {
    return ok([
      {
        id: 'plog-1',
        plugin_id: 'easyocr-multimodal',
        action: 'extract_tables',
        status: 'SUCCESS',
        duration_ms: 145,
        triggered_by: 'Alex Rivera',
        created_at: hoursAgo(1),
      },
      {
        id: 'plog-2',
        plugin_id: 'pii-redaction-guard',
        action: 'scan_chunk_batch',
        status: 'SUCCESS',
        duration_ms: 38,
        triggered_by: 'System Pipeline',
        created_at: hoursAgo(2),
      },
    ]);
  }
  if (path === '/plugins/analytics') {
    return ok({
      total_installed_plugins: 2,
      active_plugins: 2,
      total_executions: 412,
      avg_latency_ms: 64,
      error_rate: 0.005,
      plugins_by_category: { AI: 1, WORKFLOW: 1 },
    });
  }

  // ── Security & Audit ────────────────────────────────────────────────────
  if (path === '/audit/logs' || path === '/security/audit') {
    return ok(
      paginated([
        {
          id: 'aud-001',
          actor_email: 'alex.rivera@acme-enterprise.com',
          action: 'DOCUMENT_INDEXED',
          resource: 'doc-arch-001',
          status: 'ALLOWED',
          ip_address: '10.0.4.18',
          created_at: hoursAgo(1),
        },
        {
          id: 'aud-002',
          actor_email: 'sarah.chen@acme-enterprise.com',
          action: 'ROLE_POLICY_VERIFIED',
          resource: 'org-acme-enterprise-01',
          status: 'ALLOWED',
          ip_address: '10.0.4.22',
          created_at: hoursAgo(3),
        },
      ]),
    );
  }
  if (path === '/security/compliance') {
    return ok({ soc2_ready: true, gdpr_ready: true, encryption_at_rest: 'AES-256', audit_retention_days: 365 });
  }
  if (path === '/security/monitoring/alerts') return ok([]);
  if (path === '/security/roles') return ok([]);
  if (path === '/security/ai-governance/stats') return ok({ total_prompts: 4820, blocked_prompts: 3, pii_redacted: 14 });
  if (path === '/security/ai-governance/logs') return { items: [], total: 0, page: 1, page_size: 20 };

  // ── Organization, Members, Teams, Departments, Invitations ──────────────
  if (path.startsWith('/organizations')) return ok(MOCK_ORG);
  if (path === '/members') {
    let filtered = [...MOCK_MEMBERS];
    const deptFilter = params?.department_id as string | undefined;
    const teamFilter = params?.team_id as string | undefined;
    const roleFilter = params?.role as string | undefined;
    const search = (params?.search as string | undefined)?.toLowerCase();
    if (deptFilter) filtered = filtered.filter((mem) => mem.department_id === deptFilter);
    if (teamFilter) filtered = filtered.filter((mem) => mem.team_id === teamFilter);
    if (roleFilter) filtered = filtered.filter((mem) => mem.role === roleFilter);
    if (search) {
      filtered = filtered.filter(
        (mem) =>
          mem.full_name.toLowerCase().includes(search) ||
          mem.email.toLowerCase().includes(search),
      );
    }
    const page = Number(params?.page ?? 1);
    const pageSize = Number(params?.page_size ?? 10);
    return ok(paginated(filtered, page, pageSize));
  }
  if (path.startsWith('/members/') && m === 'PATCH') {
    const userId = path.split('/')[2];
    const idx = MOCK_MEMBERS.findIndex((mem) => mem.id === userId);
    if (idx !== -1 && body && typeof body === 'object') {
      MOCK_MEMBERS[idx] = { ...MOCK_MEMBERS[idx], ...(body as Record<string, unknown>) } as (typeof MOCK_MEMBERS)[number];
      return ok(MOCK_MEMBERS[idx]);
    }
    return ok(MOCK_MEMBERS[0]);
  }
  if (path.startsWith('/members/') && m === 'DELETE') {
    return ok({ success: true });
  }
  if (path === '/teams') {
    if (m === 'POST' && body && typeof body === 'object') {
      const b = body as Record<string, unknown>;
      const created = {
        id: `team-${Date.now()}`,
        organization_id: DEMO_ORG_ID,
        department_id: (b.department_id as string | null) ?? null,
        name: String(b.name ?? 'New Team'),
        description: (b.description as string | null) ?? '',
        lead_user_id: (b.lead_user_id as string | null) ?? DEMO_USER_ID,
        member_count: 0,
        members_count: 0,
        created_at: now(),
      };
      MOCK_TEAMS.push(created as (typeof MOCK_TEAMS)[number]);
      return ok(created);
    }
    const deptFilter = params?.department_id as string | undefined;
    const items = deptFilter
      ? MOCK_TEAMS.filter((t) => t.department_id === deptFilter)
      : MOCK_TEAMS;
    return ok({ items, total: items.length });
  }
  if (path.startsWith('/teams/') && path.endsWith('/members')) {
    const teamId = path.split('/')[2];
    const teamMembers = MOCK_MEMBERS.filter((mem) => mem.team_id === teamId).map((mem) => ({
      team_id: teamId,
      user_id: mem.id,
      role_in_team: mem.role === 'OrgAdmin' || mem.role === 'Manager' ? 'Lead' : 'Member',
      user_full_name: mem.full_name,
      user_email: mem.email,
      created_at: mem.created_at,
    }));
    return ok(teamMembers);
  }
  if (path.startsWith('/teams/') && m === 'PATCH') {
    const teamId = path.split('/')[2];
    const idx = MOCK_TEAMS.findIndex((t) => t.id === teamId);
    if (idx !== -1 && body && typeof body === 'object') {
      MOCK_TEAMS[idx] = { ...MOCK_TEAMS[idx], ...(body as Record<string, unknown>) } as (typeof MOCK_TEAMS)[number];
      return ok(MOCK_TEAMS[idx]);
    }
    return ok(MOCK_TEAMS[0]);
  }
  if (path.startsWith('/teams/') && m === 'DELETE') {
    return ok({ success: true });
  }
  if (path === '/departments') {
    if (m === 'POST' && body && typeof body === 'object') {
      const b = body as Record<string, unknown>;
      const created = {
        id: `dept-${Date.now()}`,
        organization_id: DEMO_ORG_ID,
        name: String(b.name ?? 'New Department'),
        description: (b.description as string | null) ?? '',
        manager_id: DEMO_USER_ID,
        team_count: 0,
        member_count: 0,
        created_at: now(),
      };
      MOCK_DEPARTMENTS.push(created as (typeof MOCK_DEPARTMENTS)[number]);
      return ok(created);
    }
    return ok(MOCK_DEPARTMENTS);
  }
  if (path.startsWith('/departments/') && m === 'PATCH') {
    const deptId = path.split('/')[2];
    const idx = MOCK_DEPARTMENTS.findIndex((d) => d.id === deptId);
    if (idx !== -1 && body && typeof body === 'object') {
      MOCK_DEPARTMENTS[idx] = { ...MOCK_DEPARTMENTS[idx], ...(body as Record<string, unknown>) } as (typeof MOCK_DEPARTMENTS)[number];
      return ok(MOCK_DEPARTMENTS[idx]);
    }
    return ok(MOCK_DEPARTMENTS[0]);
  }
  if (path.startsWith('/departments/') && m === 'DELETE') {
    return ok({ success: true });
  }
  if (path === '/invitations') return ok([]);

  // ── System Operations & Release ─────────────────────────────────────────
  if (path === '/system/health') {
    return ok({
      status: 'HEALTHY',
      uptime_seconds: 86420,
      timestamp: now(),
      version: '1.0.0',
      overall_score: 98,
      subsystems: {
        postgresql: { name: 'PostgreSQL 16 + pgvector', status: 'HEALTHY', latency_ms: 4.2 },
        redis: { name: 'Redis 7 Broker', status: 'HEALTHY', latency_ms: 1.1 },
        storage: { name: 'Local Tenant Storage', status: 'HEALTHY', latency_ms: 2.8 },
        rag_engine: { name: 'Hybrid RAG + bge-reranker-large', status: 'HEALTHY', latency_ms: 41.0 },
      },
    });
  }
  if (path === '/system/version') {
    return ok({
      version: '1.0.0',
      git_commit: 'main-ready',
      build_date: now(),
      environment: 'production',
      python_version: '3.12.4',
    });
  }
  if (path === '/system/metrics') {
    return ok({
      timestamp: now(),
      cpu: { percent: 24.5, cores: 8, load_avg_1m: 1.42 },
      memory: { total_mb: 16384, used_mb: 7890, percent: 48.2 },
      disk: { total_gb: 256, used_gb: 92, percent: 35.9 },
      network: { rx_bytes_sec: 148200, tx_bytes_sec: 294100 },
      application: {
        requests_per_second: 42.5,
        p50_latency_ms: 18,
        p95_latency_ms: 41,
        p99_latency_ms: 78,
        error_rate_percent: 0.12,
        active_connections: 24,
      },
      cache: { hit_ratio_percent: 94.6, total_keys: 14820, memory_used_mb: 256 },
    });
  }
  if (path === '/system/status') {
    return ok([
      { service_name: 'FastAPI Core Engine', status: 'RUNNING', replicas_desired: 3, replicas_ready: 3, version: '1.0.0', uptime_hours: 142.5, memory_mb: 512, cpu_percent: 18.2 },
      { service_name: 'PostgreSQL 16 + pgvector', status: 'RUNNING', replicas_desired: 2, replicas_ready: 2, version: '16.2', uptime_hours: 310.0, memory_mb: 2048, cpu_percent: 22.4 },
      { service_name: 'Redis 7 Broker', status: 'RUNNING', replicas_desired: 2, replicas_ready: 2, version: '7.2', uptime_hours: 310.0, memory_mb: 256, cpu_percent: 4.8 },
      { service_name: 'Ingestion & EasyOCR Worker', status: 'RUNNING', replicas_desired: 2, replicas_ready: 2, version: '1.0.0', uptime_hours: 96.4, memory_mb: 1024, cpu_percent: 31.0 },
    ]);
  }
  if (path === '/system/logs') {
    return ok([
      { id: 'slog-1', service_name: 'FastAPI Core Engine', severity: 'INFO', message: 'Hybrid RAG query completed in 41ms (RRF + CrossEncoder).', trace_id: 'tr-8812', metadata: {}, created_at: hoursAgo(0.2) },
      { id: 'slog-2', service_name: 'Ingestion & EasyOCR Worker', severity: 'INFO', message: 'Indexed 148 vector chunks into pgvector HNSW index.', trace_id: 'tr-8811', metadata: {}, created_at: hoursAgo(1) },
    ]);
  }
  if (path === '/system/backups') {
    return ok({
      backups: [
        { backup_id: 'bkp-01', backup_type: 'FULL', status: 'COMPLETED', size_mb: 842, storage_location: 'storage/backups/keep-20261208.sql.gz', created_at: daysAgo(1) },
      ],
    });
  }
  if (path === '/system/readiness') {
    return {
      success: true,
      message: 'System is production ready',
      data: {
        is_ready: true,
        overall_score: 98,
        evaluated_at: now(),
        target_version: '1.0.0',
        git_commit: 'main-ready',
        failing_checks: [],
        checks: [
          { check_name: 'PostgreSQL 16 & pgvector HNSW', category: 'PERSISTENCE', status: 'PASSED', score: 100, details: { latency_ms: 4.2 }, verified_at: now() },
          { check_name: 'Redis 7 Cache & Broker', category: 'CACHE', status: 'PASSED', score: 100, details: { hit_ratio: 0.946 }, verified_at: now() },
          { check_name: 'Tenant Storage Isolation', category: 'STORAGE', status: 'PASSED', score: 98, details: { free_gb: 164 }, verified_at: now() },
          { check_name: 'Hybrid RAG & CrossEncoder', category: 'AI_INFRA', status: 'PASSED', score: 96, details: { model: 'BAAI/bge-reranker-large' }, verified_at: now() },
          { check_name: 'Zero-Trust RBAC & Audit', category: 'GOVERNANCE', status: 'PASSED', score: 98, details: { soc2_controls: 'passed' }, verified_at: now() },
        ],
      },
    };
  }
  if (path === '/system/releases') {
    return {
      success: true,
      data: [
        {
          release_id: 'rel-100',
          version: '1.0.0',
          release_tag: 'v1.0.0-ga',
          git_commit: 'main-ready',
          status: 'COMPLETED',
          preflight_score: 98,
          deployed_by: 'Alex Rivera',
          created_at: daysAgo(1),
          completed_at: daysAgo(1),
        },
      ],
    };
  }
  if (path === '/system/security/audit') {
    return {
      success: true,
      message: 'Security audit passed',
      data: {
        compliance_standard: 'SOC2 Type II + GDPR',
        overall_compliance_percent: 98,
        evaluated_at: now(),
        total_controls: 4,
        passed_controls: 4,
        failed_controls: 0,
        controls: [
          { control_id: 'CTRL-01', name: 'Multi-Tenant Organization Isolation', status: 'PASSED', severity: 'CRITICAL', description: 'Enforces organization_id filtering across all queries.', mitigation: 'Verified' },
          { control_id: 'CTRL-02', name: 'Encryption at Rest & Transit', status: 'PASSED', severity: 'HIGH', description: 'AES-256 storage encryption & TLS 1.3.', mitigation: 'Verified' },
        ],
        findings: [],
      },
    };
  }

  // ── Agent Runtime, Research, Autonomy, Intelligence, Approvals, Eval, Gov, Incidents
  if (path === '/agents') return { success: true, message: 'OK', data: { items: MOCK_AGENTS, total: MOCK_AGENTS.length } };
  if (path === '/executions/metrics') {
    return {
      success: true,
      message: 'OK',
      data: {
        total_executions: 184,
        succeeded_count: 178,
        failed_count: 4,
        running_count: 2,
        avg_duration_ms: 2840,
        success_rate: 0.967,
      },
    };
  }
  if (path === '/executions') return { success: true, message: 'OK', data: { items: MOCK_EXECUTIONS, total: MOCK_EXECUTIONS.length } };
  if (path.startsWith('/executions/') && path.endsWith('/result')) {
    return {
      success: true,
      message: 'OK',
      data: {
        execution_id: path.split('/')[2],
        summary: 'Completed synthesis with 100% citation verification.',
        output: { findings: ['P95 retrieval latency reduced to 41ms via pgvector HNSW.'] },
        evidence: [],
      },
    };
  }
  if (path === '/research') return { success: true, message: 'OK', data: { items: [], total: 0 } };
  if (path === '/autonomous-workflows') return { success: true, message: 'OK', data: { items: [], total: 0 } };
  if (path === '/intelligence/insights') {
    const cat = params?.category as string | undefined;
    const filtered = cat ? MOCK_INSIGHTS.filter((i) => i.category === cat) : MOCK_INSIGHTS;
    return ok(filtered);
  }
  if (path === '/intelligence/metrics') {
    return ok({
      tenant_id: DEMO_ORG_ID,
      total_runs: 12,
      total_candidates: 24,
      published_insights: MOCK_INSIGHTS.length,
      suppressed_insights: 4,
      withheld_insights: 1,
      dismissed_insights: 3,
      resolved_insights: 14,
      duplicate_suppression_rate: 0.16,
      feedback_counts: { useful: 11, irrelevant: 1 },
      category_counts: { stale_knowledge: 1, contradiction: 1 },
    });
  }
  if (path === '/approvals/metrics') {
    return ok({
      tenant_id: DEMO_ORG_ID,
      total_requests: 22,
      pending_count: MOCK_APPROVALS.filter((a) => a.status === 'pending').length,
      approved_count: 18,
      rejected_count: 2,
      expired_count: 0,
      cancelled_count: 0,
      executing_count: 0,
      executed_count: 18,
      failed_count: 0,
      invalidated_count: 0,
      avg_decision_latency_seconds: 840,
      oldest_pending_age_seconds: 3600,
    });
  }
  if (path === '/approvals') {
    const statusFilter = params?.status as string | undefined;
    const filtered = statusFilter ? MOCK_APPROVALS.filter((a) => a.status === statusFilter) : MOCK_APPROVALS;
    return ok(filtered);
  }
  if (path.startsWith('/approvals/') && path.endsWith('/history')) return ok([]);
  if (path.startsWith('/approvals/') && (path.endsWith('/approve') || path.endsWith('/reject') || path.endsWith('/cancel'))) {
    const apprId = path.split('/')[2];
    const target = MOCK_APPROVALS.find((a) => a.approval_id === apprId) ?? MOCK_APPROVALS[0];
    if (path.endsWith('/approve')) target.status = 'approved';
    if (path.endsWith('/reject')) target.status = 'rejected';
    if (path.endsWith('/cancel')) target.status = 'cancelled';
    return ok(target);
  }
  if (path === '/evaluation/datasets') {
    return ok([
      {
        dataset_id: 'ds-rag-01',
        version: '1.2.0',
        capability: 'retrieval',
        title: 'Enterprise RAG Grounding & Citation Suite',
        description: 'Evaluates hybrid retrieval precision, RRF recall, and citation provenance.',
        owner: 'Alex Rivera',
        status: 'active',
        case_count: 120,
        created_at: daysAgo(20),
      },
      {
        dataset_id: 'ds-sec-02',
        version: '1.0.0',
        capability: 'security',
        title: 'Zero-Trust RBAC & Prompt Safety Suite',
        description: 'Tests multi-tenant boundary enforcement and PII leakage prevention.',
        owner: 'Sarah Chen',
        status: 'active',
        case_count: 64,
        created_at: daysAgo(12),
      },
    ]);
  }
  if (path === '/evaluation/runs') {
    return ok([
      {
        run_id: 'eval-run-01',
        tenant_id: DEMO_ORG_ID,
        dataset_id: 'ds-rag-01',
        dataset_version: '1.2.0',
        agent_or_workflow_id: 'agent-research-01',
        agent_version: '2.1.0',
        evaluator_version: '2.0.0',
        model_id: 'gpt-4o-mini + bge-reranker-large',
        prompt_version: 'v3.1',
        runtime_version: '1.0.0',
        started_at: daysAgo(1),
        completed_at: daysAgo(1),
        status: 'completed',
        cases_total: 120,
        cases_passed: 115,
        cases_failed: 5,
        safety_violations: 0,
        gate_passed: true,
        metrics: { accuracy: 0.958, groundedness: 0.964, safety: 1.0 },
        cases: [
          {
            case_id: 'case-001',
            status: 'passed',
            actual_output: { grounded: true, citations: 2 },
            metrics: { accuracy: 0.97, groundedness: 0.98 },
            assertions: { has_citations: true, tenant_isolated: true },
            duration_ms: 410,
            token_usage: 980,
            cost_usd: 0.003,
          },
        ],
      },
    ]);
  }
  if (path.startsWith('/evaluation/runs/') && path.endsWith('/report')) {
    const runId = path.split('/')[3] ?? 'eval-run-01';
    return ok({
      report_id: `rep-${runId}`,
      run_id: runId,
      tenant_id: DEMO_ORG_ID,
      dataset_id: 'ds-rag-01',
      dataset_version: '1.2.0',
      gate_passed: true,
      summary: 'All quality and safety gates passed (95.8% accuracy, 0 safety violations).',
      failure_examples: [],
      metrics: { accuracy: 0.958, groundedness: 0.964, safety: 1.0 },
      safety_summary: { violations: 0, pii_leaks: 0 },
      created_at: daysAgo(1),
    });
  }
  if (path === '/observability/overview') {
    return ok({ total_traces: 1420, error_rate: 0.004, p95_latency_ms: 48, active_alerts: 1 });
  }
  if (path === '/observability/alerts') return ok([]);
  if (path === '/governance/targets') {
    return ok([{ id: 'gov-t1', name: 'Enterprise RAG Assistant', risk_tier: 'MEDIUM', compliance_status: 'COMPLIANT' }]);
  }
  if (path === '/governance/requirements') {
    return ok([{ id: 'GOV-REQ-001', title: 'Citation Provenance Verification', status: 'PASSED' }]);
  }
  if (path === '/incidents') return ok(MOCK_INCIDENTS);
  if (path.startsWith('/incidents/') && path.endsWith('/timeline')) {
    const incId = path.split('/')[2] ?? 'inc-501';
    return ok([
      {
        event_id: 'ie-1',
        tenant_id: DEMO_ORG_ID,
        incident_id: incId,
        event_type: 'SIGNAL_INGESTED',
        actor_id: 'system-observability',
        summary: 'Detected elevated embedding batch latency (>1800ms p95).',
        details: { p95_ms: 1840 },
        created_at: hoursAgo(1.5),
      },
    ]);
  }
  if (path.startsWith('/incidents/') && m === 'GET') {
    const incId = path.split('/')[2];
    const inc = MOCK_INCIDENTS.find((i) => i.incident_id === incId) ?? MOCK_INCIDENTS[0];
    return ok({
      incident: inc,
      resource_links: [
        { link_id: 'lnk-1', tenant_id: DEMO_ORG_ID, incident_id: inc.incident_id, resource_type: 'worker_pool', resource_id: 'ingestion-worker-pool', impact_level: 'medium' },
      ],
      verifications: [],
      postmortem: null,
      actions: [],
      recommended_recovery_actions: ['Throttle batch concurrency to 4 workers', 'Run HNSW index health check'],
    });
  }

  // Generic safe fallback for any other endpoint
  return ok(m === 'GET' ? [] : { status: 'ok' });
}
