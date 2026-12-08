import { query, mutation } from './_generated/server';
import { v } from 'convex/values';

export const getCurrentOrganization = query({
  args: {},
  handler: async (ctx) => {
    const org = await ctx.db.query('organizations').first();
    if (!org) return null;
    return {
      id: org.externalId,
      name: org.name,
      slug: org.slug,
      plan: org.plan,
      description: org.description,
      storage_quota_bytes: org.storageQuotaBytes,
      storage_used_bytes: org.storageUsedBytes,
      created_at: org.createdAt,
    };
  },
});

export const listDepartments = query({
  args: {},
  handler: async (ctx) => {
    const depts = await ctx.db.query('departments').collect();
    const teams = await ctx.db.query('teams').collect();
    const members = await ctx.db.query('members').collect();
    return depts.map((d) => ({
      id: d.externalId,
      organization_id: d.organizationId,
      name: d.name,
      description: d.description ?? '',
      manager_id: d.managerId ?? null,
      team_count: teams.filter((t) => t.departmentId === d.externalId).length,
      member_count: members.filter((m) => m.departmentId === d.externalId).length,
      created_at: d.createdAt,
    }));
  },
});

export const listTeams = query({
  args: { departmentId: v.optional(v.string()) },
  handler: async (ctx, args) => {
    const teams = args.departmentId
      ? await ctx.db
          .query('teams')
          .withIndex('by_department', (q) => q.eq('departmentId', args.departmentId))
          .collect()
      : await ctx.db.query('teams').collect();
    const members = await ctx.db.query('members').collect();
    return teams.map((t) => {
      const count = members.filter((m) => m.teamId === t.externalId).length;
      return {
        id: t.externalId,
        organization_id: t.organizationId,
        department_id: t.departmentId ?? null,
        name: t.name,
        description: t.description ?? '',
        lead_user_id: t.leadUserId ?? null,
        member_count: count,
        members_count: count,
        created_at: t.createdAt,
      };
    });
  },
});

export const listMembers = query({
  args: {
    departmentId: v.optional(v.string()),
    teamId: v.optional(v.string()),
    role: v.optional(v.string()),
    search: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    let members = await ctx.db.query('members').collect();
    if (args.departmentId) members = members.filter((m) => m.departmentId === args.departmentId);
    if (args.teamId) members = members.filter((m) => m.teamId === args.teamId);
    if (args.role) members = members.filter((m) => m.role === args.role);
    if (args.search) {
      const q = args.search.toLowerCase();
      members = members.filter(
        (m) => m.fullName.toLowerCase().includes(q) || m.email.toLowerCase().includes(q),
      );
    }
    return members.map((m) => ({
      id: m.externalId,
      organization_id: m.organizationId,
      email: m.email,
      full_name: m.fullName,
      role: m.role,
      department_id: m.departmentId ?? null,
      team_id: m.teamId ?? null,
      is_active: m.isActive,
      created_at: m.createdAt,
    }));
  },
});

export const listProjects = query({
  args: {
    status: v.optional(v.string()),
    priority: v.optional(v.string()),
    teamId: v.optional(v.string()),
    search: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    let projects = await ctx.db.query('projects').collect();
    if (args.status) projects = projects.filter((p) => p.status === args.status);
    if (args.priority) projects = projects.filter((p) => p.priority === args.priority);
    if (args.teamId) projects = projects.filter((p) => p.teamId === args.teamId);
    if (args.search) {
      const q = args.search.toLowerCase();
      projects = projects.filter(
        (p) =>
          p.name.toLowerCase().includes(q) ||
          (p.description ?? '').toLowerCase().includes(q),
      );
    }
    return projects.map((p) => ({
      id: p.externalId,
      organization_id: p.organizationId,
      team_id: p.teamId ?? null,
      owner_id: p.ownerId ?? null,
      name: p.name,
      description: p.description ?? '',
      status: p.status,
      priority: p.priority,
      timeline: p.timeline ?? null,
      progress_percent: p.progressPercent,
      document_count: p.documentCount,
      meeting_count: p.meetingCount,
      task_count: p.taskCount,
      created_at: p.createdAt,
      updated_at: p.updatedAt,
    }));
  },
});

export const listDocuments = query({
  args: {
    category: v.optional(v.string()),
    status: v.optional(v.string()),
    projectId: v.optional(v.string()),
    search: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    let docs = await ctx.db.query('documents').collect();
    if (args.category) docs = docs.filter((d) => d.category === args.category);
    if (args.status) docs = docs.filter((d) => d.status === args.status);
    if (args.projectId) docs = docs.filter((d) => d.projectId === args.projectId);
    if (args.search) {
      const q = args.search.toLowerCase();
      docs = docs.filter(
        (d) =>
          d.title.toLowerCase().includes(q) ||
          d.filename.toLowerCase().includes(q) ||
          d.tags.some((t) => t.toLowerCase().includes(q)),
      );
    }
    return docs.map((d) => ({
      id: d.externalId,
      organization_id: d.organizationId,
      project_id: d.projectId ?? null,
      title: d.title,
      filename: d.filename,
      original_filename: d.filename,
      file_type: d.fileType,
      file_size: d.fileSize,
      category: d.category,
      version_number: d.versionNumber,
      current_version_number: d.versionNumber,
      status: d.status,
      ai_ready: d.aiReady,
      chunk_count: d.chunkCount,
      checksum_sha256: d.checksumSha256,
      tags: d.tags,
      uploader_id: d.uploaderId ?? null,
      uploader_name: d.uploaderName ?? null,
      description: d.description ?? null,
      metadata_json: {},
      versions: [],
      created_at: d.createdAt,
      updated_at: d.updatedAt,
    }));
  },
});

export const listNotifications = query({
  args: { unreadOnly: v.optional(v.boolean()) },
  handler: async (ctx, args) => {
    let items = await ctx.db.query('notifications').collect();
    if (args.unreadOnly) items = items.filter((n) => !n.isRead);
    return items.map((n) => ({
      id: n.externalId,
      type: n.type,
      category: n.type,
      title: n.title,
      body: n.body,
      message: n.body,
      action_url: n.actionUrl ?? null,
      is_read: n.isRead,
      created_at: n.createdAt,
    }));
  },
});

export const markNotificationRead = mutation({
  args: { externalId: v.string() },
  handler: async (ctx, args) => {
    const items = await ctx.db.query('notifications').collect();
    const target = items.find((n) => n.externalId === args.externalId);
    if (target) {
      await ctx.db.patch(target._id, { isRead: true });
    }
    return { success: true };
  },
});

export const markAllNotificationsRead = mutation({
  args: {},
  handler: async (ctx) => {
    const items = await ctx.db.query('notifications').collect();
    let updatedCount = 0;
    for (const item of items) {
      if (!item.isRead) {
        await ctx.db.patch(item._id, { isRead: true });
        updatedCount += 1;
      }
    }
    return { success: true, updated_count: updatedCount, marked_count: updatedCount };
  },
});
