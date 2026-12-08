import { defineSchema, defineTable } from 'convex/server';
import { v } from 'convex/values';

export default defineSchema({
  organizations: defineTable({
    externalId: v.string(),
    name: v.string(),
    slug: v.string(),
    plan: v.string(),
    description: v.string(),
    storageQuotaBytes: v.number(),
    storageUsedBytes: v.number(),
    createdAt: v.string(),
  }).index('by_external_id', ['externalId']),

  departments: defineTable({
    externalId: v.string(),
    organizationId: v.string(),
    name: v.string(),
    description: v.optional(v.string()),
    managerId: v.optional(v.string()),
    createdAt: v.string(),
  }).index('by_org', ['organizationId']),

  teams: defineTable({
    externalId: v.string(),
    organizationId: v.string(),
    departmentId: v.optional(v.string()),
    name: v.string(),
    description: v.optional(v.string()),
    leadUserId: v.optional(v.string()),
    createdAt: v.string(),
  })
    .index('by_org', ['organizationId'])
    .index('by_department', ['departmentId']),

  members: defineTable({
    externalId: v.string(),
    organizationId: v.string(),
    email: v.string(),
    fullName: v.string(),
    role: v.string(),
    departmentId: v.optional(v.string()),
    teamId: v.optional(v.string()),
    isActive: v.boolean(),
    createdAt: v.string(),
  })
    .index('by_org', ['organizationId'])
    .index('by_department', ['departmentId'])
    .index('by_team', ['teamId']),

  projects: defineTable({
    externalId: v.string(),
    organizationId: v.string(),
    teamId: v.optional(v.string()),
    ownerId: v.optional(v.string()),
    name: v.string(),
    description: v.optional(v.string()),
    status: v.string(),
    priority: v.string(),
    timeline: v.optional(v.string()),
    progressPercent: v.number(),
    documentCount: v.number(),
    meetingCount: v.number(),
    taskCount: v.number(),
    createdAt: v.string(),
    updatedAt: v.string(),
  })
    .index('by_org', ['organizationId'])
    .index('by_status', ['status']),

  documents: defineTable({
    externalId: v.string(),
    organizationId: v.string(),
    projectId: v.optional(v.string()),
    title: v.string(),
    filename: v.string(),
    fileType: v.string(),
    fileSize: v.number(),
    category: v.string(),
    versionNumber: v.number(),
    status: v.string(),
    aiReady: v.boolean(),
    chunkCount: v.number(),
    checksumSha256: v.string(),
    tags: v.array(v.string()),
    uploaderId: v.optional(v.string()),
    uploaderName: v.optional(v.string()),
    description: v.optional(v.string()),
    createdAt: v.string(),
    updatedAt: v.string(),
  })
    .index('by_org', ['organizationId'])
    .index('by_category', ['category'])
    .index('by_status', ['status']),

  notifications: defineTable({
    externalId: v.string(),
    organizationId: v.string(),
    type: v.string(),
    title: v.string(),
    body: v.string(),
    actionUrl: v.optional(v.string()),
    isRead: v.boolean(),
    createdAt: v.string(),
  }).index('by_org', ['organizationId']),
});
