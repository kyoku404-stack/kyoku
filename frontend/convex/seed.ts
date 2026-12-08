import { mutation } from './_generated/server';

export const seedDemoData = mutation({
  args: {},
  handler: async (ctx) => {
    const existingOrg = await ctx.db.query('organizations').first();
    if (existingOrg) {
      return { seeded: false, message: 'Database already contains organization data.' };
    }

    const now = new Date().toISOString();
    const orgId = 'org-acme-enterprise-01';

    await ctx.db.insert('organizations', {
      externalId: orgId,
      name: 'Acme Enterprise Corp',
      slug: 'acme-enterprise',
      plan: 'enterprise',
      description: 'Global enterprise knowledge, AI engineering, and cloud operations.',
      storageQuotaBytes: 10737418240,
      storageUsedBytes: 3842910208,
      createdAt: now,
    });

    const departments = [
      {
        externalId: 'dept-eng',
        organizationId: orgId,
        name: 'Platform & AI Engineering',
        description: 'Core RAG retrieval, vector indexing, knowledge graphs, and autonomous agent pipelines.',
        managerId: 'user-alex-rivera-01',
        createdAt: now,
      },
      {
        externalId: 'dept-sec',
        organizationId: orgId,
        name: 'Security & Compliance',
        description: 'Zero-trust RBAC governance, SOC2 audit trails, PII redaction, and policy enforcement.',
        managerId: 'user-sarah-02',
        createdAt: now,
      },
      {
        externalId: 'dept-ops',
        organizationId: orgId,
        name: 'Cloud Operations & SRE',
        description: 'Multi-region database clusters, observability telemetry, and incident response.',
        managerId: 'user-marcus-03',
        createdAt: now,
      },
    ];
    for (const d of departments) await ctx.db.insert('departments', d);

    const teams = [
      { externalId: 'team-rag', organizationId: orgId, departmentId: 'dept-eng', name: 'Hybrid RAG & Search', description: 'Dense vector similarity, BM25 fusion, and citation provenance.', leadUserId: 'user-alex-rivera-01', createdAt: now },
      { externalId: 'team-agents', organizationId: orgId, departmentId: 'dept-eng', name: 'Autonomous Agents & KG', description: 'Deep research agents, LangGraph orchestration, and entity extraction.', leadUserId: 'user-elena-04', createdAt: now },
      { externalId: 'team-rbac', organizationId: orgId, departmentId: 'dept-sec', name: 'Zero-Trust & Governance', description: 'Multi-tenant isolation, approval workflows, and compliance auditing.', leadUserId: 'user-sarah-02', createdAt: now },
      { externalId: 'team-sre', organizationId: orgId, departmentId: 'dept-ops', name: 'Infrastructure & SRE', description: 'Kubernetes high availability, Prometheus metrics, and disaster recovery.', leadUserId: 'user-marcus-03', createdAt: now },
    ];
    for (const t of teams) await ctx.db.insert('teams', t);

    const members = [
      { externalId: 'user-alex-rivera-01', organizationId: orgId, email: 'alex.rivera@acme-enterprise.com', fullName: 'Alex Rivera', role: 'OrgAdmin', departmentId: 'dept-eng', teamId: 'team-rag', isActive: true, createdAt: now },
      { externalId: 'user-sarah-02', organizationId: orgId, email: 'sarah.chen@acme-enterprise.com', fullName: 'Sarah Chen', role: 'Manager', departmentId: 'dept-sec', teamId: 'team-rbac', isActive: true, createdAt: now },
      { externalId: 'user-marcus-03', organizationId: orgId, email: 'marcus.vance@acme-enterprise.com', fullName: 'Marcus Vance', role: 'Manager', departmentId: 'dept-ops', teamId: 'team-sre', isActive: true, createdAt: now },
      { externalId: 'user-elena-04', organizationId: orgId, email: 'elena.rostova@acme-enterprise.com', fullName: 'Elena Rostova', role: 'Member', departmentId: 'dept-eng', teamId: 'team-agents', isActive: true, createdAt: now },
      { externalId: 'user-priya-05', organizationId: orgId, email: 'priya.nair@acme-enterprise.com', fullName: 'Priya Nair', role: 'Member', departmentId: 'dept-eng', teamId: 'team-rag', isActive: true, createdAt: now },
      { externalId: 'user-david-06', organizationId: orgId, email: 'david.kim@acme-enterprise.com', fullName: 'David Kim', role: 'Guest', departmentId: 'dept-sec', teamId: 'team-rbac', isActive: true, createdAt: now },
    ];
    for (const m of members) await ctx.db.insert('members', m);

    const projects = [
      { externalId: 'proj-1111-2222-3333', organizationId: orgId, teamId: 'team-rag', ownerId: 'user-alex-rivera-01', name: 'Knowledge Engine Core Scaling', description: 'Upgrading hybrid RAG vector similarity search and multi-tenant persistence layer.', status: 'ACTIVE', priority: 'CRITICAL', timeline: 'Q4 2026', progressPercent: 82, documentCount: 24, meetingCount: 5, taskCount: 12, createdAt: now, updatedAt: now },
      { externalId: 'proj-4444-5555-6666', organizationId: orgId, teamId: 'team-rbac', ownerId: 'user-sarah-02', name: 'Enterprise Security & Audit Compliance', description: 'Zero-trust RBAC permissions enforcement and automated audit event logging.', status: 'ACTIVE', priority: 'HIGH', timeline: 'Q4 2026', progressPercent: 94, documentCount: 14, meetingCount: 3, taskCount: 8, createdAt: now, updatedAt: now },
      { externalId: 'proj-7777-8888-9999', organizationId: orgId, teamId: 'team-agents', ownerId: 'user-elena-04', name: 'Autonomous Research & Agent Governance', description: 'Human-in-the-loop approval workflows, benchmark evaluations, and incident containment.', status: 'ACTIVE', priority: 'HIGH', timeline: 'Q1 2027', progressPercent: 68, documentCount: 19, meetingCount: 4, taskCount: 15, createdAt: now, updatedAt: now },
      { externalId: 'proj-2222-3333-4444', organizationId: orgId, teamId: 'team-sre', ownerId: 'user-marcus-03', name: 'Multi-Region PostgreSQL & pgvector Migration', description: 'Zero-downtime migration to PostgreSQL 16 with HNSW vector indexing and automated backups.', status: 'COMPLETED', priority: 'HIGH', timeline: 'Q3 2026', progressPercent: 100, documentCount: 18, meetingCount: 6, taskCount: 14, createdAt: now, updatedAt: now },
      { externalId: 'proj-5555-6666-7777', organizationId: orgId, teamId: 'team-rag', ownerId: 'user-alex-rivera-01', name: 'Legacy Document Archive Consolidation', description: 'Decommissioned legacy sharepoint ingestion scripts after migrating to enterprise connectors.', status: 'ARCHIVED', priority: 'LOW', timeline: 'Q2 2026', progressPercent: 100, documentCount: 9, meetingCount: 2, taskCount: 5, createdAt: now, updatedAt: now },
    ];
    for (const p of projects) await ctx.db.insert('projects', p);

    const docs = [
      { externalId: 'doc-arch-001', organizationId: orgId, projectId: 'proj-1111-2222-3333', title: 'Enterprise RAG & Hybrid Search Architecture v2.4.pdf', filename: 'Enterprise_RAG_Architecture_v2.4.pdf', fileType: 'application/pdf', fileSize: 2458624, category: 'TECHNICAL_DOCUMENTATION', versionNumber: 4, status: 'PROCESSED', aiReady: true, chunkCount: 148, checksumSha256: '9f86d081884c7d659a2feaa0c55ad015', tags: ['architecture', 'rag', 'pgvector'], uploaderId: 'user-alex-rivera-01', uploaderName: 'Alex Rivera', description: 'Details dense + BM25 hybrid retrieval, Reciprocal Rank Fusion, and pgvector HNSW indexing under 45ms p95.', createdAt: now, updatedAt: now },
      { externalId: 'doc-sec-002', organizationId: orgId, projectId: 'proj-4444-5555-6666', title: 'Zero-Trust RBAC & SOC2 Compliance Policy.docx', filename: 'Zero_Trust_RBAC_Policy.docx', fileType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', fileSize: 1184320, category: 'POLICIES', versionNumber: 2, status: 'PROCESSED', aiReady: true, chunkCount: 92, checksumSha256: '4b227777d4dd1fc61c6f884f48641d02', tags: ['security', 'rbac', 'soc2'], uploaderId: 'user-sarah-02', uploaderName: 'Sarah Chen', description: 'Defines multi-tenant organization isolation, JWT rotation, MFA enforcement, and immutable audit trails.', createdAt: now, updatedAt: now },
      { externalId: 'doc-ops-003', organizationId: orgId, projectId: 'proj-1111-2222-3333', title: 'Q4 Cloud Infrastructure & Failover Runbook.md', filename: 'Q4_Cloud_Failover_Runbook.md', fileType: 'text/markdown', fileSize: 482100, category: 'REPORTS', versionNumber: 3, status: 'PROCESSED', aiReady: true, chunkCount: 64, checksumSha256: 'ef2d127de37b942baad06145e54b0c61', tags: ['runbook', 'ops', 'kubernetes'], uploaderId: 'user-marcus-03', uploaderName: 'Marcus Vance', description: 'Step-by-step disaster recovery procedures for PostgreSQL primary failover, Redis sentinel, and ingress routing.', createdAt: now, updatedAt: now },
      { externalId: 'doc-prod-004', organizationId: orgId, projectId: 'proj-7777-8888-9999', title: '2026 Enterprise AI Product Roadmap.pptx', filename: '2026_AI_Product_Roadmap.pptx', fileType: 'application/vnd.openxmlformats-officedocument.presentationml.presentation', fileSize: 5340120, category: 'PRESENTATIONS', versionNumber: 1, status: 'PROCESSING', aiReady: false, chunkCount: 42, checksumSha256: '7902699be42c8a8e46fbbb4501726517', tags: ['roadmap', 'executive', 'ai'], uploaderId: 'user-alex-rivera-01', uploaderName: 'Alex Rivera', description: 'Executive overview of autonomous research agents, proactive intelligence feeds, and enterprise connectors.', createdAt: now, updatedAt: now },
      { externalId: 'doc-res-005', organizationId: orgId, projectId: 'proj-7777-8888-9999', title: 'Hybrid Reranking & Citation Grounding Benchmark.pdf', filename: 'Hybrid_Reranking_Benchmark.pdf', fileType: 'application/pdf', fileSize: 1920400, category: 'RESEARCH', versionNumber: 1, status: 'PROCESSED', aiReady: true, chunkCount: 78, checksumSha256: '88a12bc91a2c3d4e5f67890123456789', tags: ['research', 'evaluation', 'rag'], uploaderId: 'user-elena-04', uploaderName: 'Elena Rostova', description: 'Empirical study comparing RRF k-values and cross-encoder reranking recall across 50k enterprise chunks.', createdAt: now, updatedAt: now },
      { externalId: 'doc-leg-006', organizationId: orgId, projectId: 'proj-4444-5555-6666', title: 'Enterprise Data Processing Addendum (GDPR).pdf', filename: 'Enterprise_DPA_GDPR.pdf', fileType: 'application/pdf', fileSize: 890120, category: 'LEGAL', versionNumber: 2, status: 'PROCESSED', aiReady: true, chunkCount: 54, checksumSha256: '12c34de56f7890123456789abcdef012', tags: ['legal', 'gdpr', 'compliance'], uploaderId: 'user-sarah-02', uploaderName: 'Sarah Chen', description: 'Standard contractual clauses, retention windows, and right-to-erasure workflows for EU tenant data.', createdAt: now, updatedAt: now },
    ];
    for (const doc of docs) await ctx.db.insert('documents', doc);

    const notifications = [
      { externalId: 'notif-1', organizationId: orgId, type: 'success', title: 'Ingestion Complete', body: 'Enterprise RAG Architecture v2.4.pdf indexed (148 chunks).', actionUrl: '/documents', isRead: false, createdAt: now },
      { externalId: 'notif-2', organizationId: orgId, type: 'warning', title: 'Approval Requested', body: 'SharePoint Legal Archive full sync awaiting OrgAdmin review.', actionUrl: '/agents/approvals', isRead: false, createdAt: now },
    ];
    for (const n of notifications) await ctx.db.insert('notifications', n);

    return { seeded: true, message: 'Demo enterprise data seeded into Convex.' };
  },
});
