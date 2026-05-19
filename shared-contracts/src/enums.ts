export const accountRoleValues = ["PARENT", "TEACHER", "ADMIN", "STUDENT"] as const;
export type AccountRole = (typeof accountRoleValues)[number];

export const accountStatusValues = [
  "ACTIVE",
  "PENDING_VERIFICATION",
  "SUSPENDED",
  "DISABLED",
] as const;
export type AccountStatus = (typeof accountStatusValues)[number];

export const parentRelationValues = [
  "FATHER",
  "MOTHER",
  "GRANDFATHER",
  "GRANDMOTHER",
  "GUARDIAN",
  "OTHER",
] as const;
export type ParentRelation = (typeof parentRelationValues)[number];

export const bindingStatusValues = ["PENDING", "ACTIVE", "UNBOUND", "REJECTED"] as const;
export type BindingStatus = (typeof bindingStatusValues)[number];

export const teacherRoleValues = ["HEADTEACHER", "SUBJECT_TEACHER", "ASSISTANT"] as const;
export type TeacherRole = (typeof teacherRoleValues)[number];

export const seasonStatusValues = ["DRAFT", "PUBLISHED", "ACTIVE", "FINISHED", "ARCHIVED"] as const;
export type SeasonStatus = (typeof seasonStatusValues)[number];

export const taskAssignmentSourceValues = ["SCHOOL", "FAMILY"] as const;
export type TaskAssignmentSource = (typeof taskAssignmentSourceValues)[number];

export const taskAssignmentScopeValues = ["CLASS", "STUDENT"] as const;
export type TaskAssignmentScope = (typeof taskAssignmentScopeValues)[number];

export const taskAssignmentStatusValues = ["DRAFT", "PUBLISHED", "CLOSED", "CANCELLED"] as const;
export type TaskAssignmentStatus = (typeof taskAssignmentStatusValues)[number];

export const taskSubmissionStatusValues = [
  "PENDING_REVIEW",
  "APPROVED",
  "REJECTED",
  "REVOKED",
] as const;
export type TaskSubmissionStatus = (typeof taskSubmissionStatusValues)[number];

export const approvalTicketTypeValues = ["TASK_SUBMISSION", "REWARD_ORDER"] as const;
export type ApprovalTicketType = (typeof approvalTicketTypeValues)[number];

export const approvalStatusValues = [
  "PENDING",
  "APPROVED",
  "REJECTED",
  "REVOKED",
  "CANCELLED",
] as const;
export type ApprovalStatus = (typeof approvalStatusValues)[number];

export const approvalDecisionValues = ["APPROVE", "REJECT"] as const;
export type ApprovalDecision = (typeof approvalDecisionValues)[number];

export const growthAssetTypeValues = ["STAR", "LOTTERY_TICKET", "GROWTH_VALUE", "RANK_SCORE"] as const;
export type GrowthAssetType = (typeof growthAssetTypeValues)[number];

export const growthSourceTypeValues = [
  "TASK_APPROVAL",
  "REWARD_REDEEM",
  "MANUAL_ADJUST",
  "ROLLBACK",
  "SEASON_INIT",
] as const;
export type GrowthSourceType = (typeof growthSourceTypeValues)[number];

export const leaderboardTypeValues = [
  "CLASS_SEASON_STAR",
  "CLASS_SEASON_GROWTH",
  "CLASS_SEASON_RANK_SCORE",
] as const;
export type LeaderboardType = (typeof leaderboardTypeValues)[number];

export const snapshotStatusValues = ["BUILDING", "READY", "FAILED"] as const;
export type SnapshotStatus = (typeof snapshotStatusValues)[number];

export const contentModerationStatusValues = [
  "NONE",
  "PENDING",
  "APPROVED",
  "REJECTED",
  "HIDDEN",
] as const;
export type ContentModerationStatus = (typeof contentModerationStatusValues)[number];

export const feedPostTypeValues = [
  "CLASS_DYNAMIC",
  "HOMEWORK_SHOWCASE",
  "HONOR_MOMENT",
  "NOTICE",
] as const;
export type FeedPostType = (typeof feedPostTypeValues)[number];

export const rewardTypeValues = ["VIRTUAL", "PHYSICAL", "FAMILY_PROMISE"] as const;
export type RewardType = (typeof rewardTypeValues)[number];

export const rewardItemStatusValues = ["DRAFT", "ACTIVE", "OFFLINE"] as const;
export type RewardItemStatus = (typeof rewardItemStatusValues)[number];

export const rewardOrderStatusValues = [
  "PENDING",
  "APPROVED",
  "REJECTED",
  "FULFILLING",
  "SHIPPED",
  "COMPLETED",
  "CANCELLED",
] as const;
export type RewardOrderStatus = (typeof rewardOrderStatusValues)[number];

export const fulfillmentStatusValues = [
  "NONE",
  "WAITING",
  "PROCESSING",
  "SHIPPED",
  "DELIVERED",
  "CONFIRMED",
] as const;
export type FulfillmentStatus = (typeof fulfillmentStatusValues)[number];

export const notificationTypeValues = ["SYSTEM", "AUDIT", "SOCIAL", "REWARD", "SEASON"] as const;
export type NotificationType = (typeof notificationTypeValues)[number];

export const notificationStatusValues = ["UNREAD", "READ", "ARCHIVED"] as const;
export type NotificationStatus = (typeof notificationStatusValues)[number];

export const outboxStatusValues = ["PENDING", "PROCESSING", "SUCCEEDED", "FAILED", "DEAD"] as const;
export type OutboxStatus = (typeof outboxStatusValues)[number];

export const sortDirectionValues = ["ASC", "DESC"] as const;
export type SortDirection = (typeof sortDirectionValues)[number];

export const coffeeStoreStatusValues = ["ACTIVE", "INACTIVE"] as const;
export type CoffeeStoreStatus = (typeof coffeeStoreStatusValues)[number];

export const coffeeSpecSelectionModeValues = ["SINGLE", "MULTIPLE"] as const;
export type CoffeeSpecSelectionMode = (typeof coffeeSpecSelectionModeValues)[number];

export const coffeeProductStatusValues = ["ACTIVE", "OFF_SHELF", "SOLD_OUT"] as const;
export type CoffeeProductStatus = (typeof coffeeProductStatusValues)[number];

export const coffeeOrderFulfillmentTypeValues = ["DINE_IN", "TAKEAWAY"] as const;
export type CoffeeOrderFulfillmentType = (typeof coffeeOrderFulfillmentTypeValues)[number];

export const coffeeOrderStatusValues = [
  "WAITING_PREPARATION",
  "PREPARING",
  "COMPLETED",
  "CANCELLED",
  "REFUNDED",
] as const;
export type CoffeeOrderStatus = (typeof coffeeOrderStatusValues)[number];

export const coffeePaymentMethodValues = ["VIRTUAL", "CASH", "WECHAT", "ALIPAY", "CARD"] as const;
export type CoffeePaymentMethod = (typeof coffeePaymentMethodValues)[number];

export const coffeePaymentStatusValues = [
  "PENDING",
  "PAID",
  "PARTIALLY_REFUNDED",
  "REFUNDED",
  "VOIDED",
] as const;
export type CoffeePaymentStatus = (typeof coffeePaymentStatusValues)[number];

export const coffeeOrderRefundStatusValues = ["NONE", "PARTIAL", "FULL"] as const;
export type CoffeeOrderRefundStatus = (typeof coffeeOrderRefundStatusValues)[number];

export const coffeeRefundStatusValues = ["PENDING", "SUCCEEDED", "FAILED", "CANCELLED"] as const;
export type CoffeeRefundStatus = (typeof coffeeRefundStatusValues)[number];

export const coffeeStatusLogTypeValues = ["ORDER", "PAYMENT", "REFUND"] as const;
export type CoffeeStatusLogType = (typeof coffeeStatusLogTypeValues)[number];

export const uploadPurposeValues = [
  "TASK_SUBMISSION",
  "FEED_POST",
  "STUDENT_AVATAR",
  "KNOWLEDGE_COVER",
  "REWARD_COVER",
  "COFFEE_PRODUCT",
] as const;
export type UploadPurpose = (typeof uploadPurposeValues)[number];

export const permissionValues = [
  "parent:self",
  "parent:children:read",
  "parent:children:switch",
  "task:read",
  "task:submit",
  "task:create-family",
  "approval:read",
  "approval:decide",
  "feed:read",
  "feed:write",
  "feed:comment",
  "feed:like",
  "leaderboard:read",
  "knowledge:read",
  "reward:read",
  "reward:redeem",
  "reward:manage",
  "notification:read",
  "notification:write",
  "teacher:manage",
  "classroom:manage",
  "student:manage",
  "season:manage",
  "task:assign-school",
  "coffee:store:read",
  "coffee:table:read",
  "coffee:category:manage",
  "coffee:product:manage",
  "coffee:spec:manage",
  "coffee:order:read",
  "coffee:order:write",
  "coffee:order:queue",
  "coffee:refund:manage",
  "coffee:upload",
  "admin:all",
  "rbac:grant",
  "message:dispatch",
] as const;
export type Permission = (typeof permissionValues)[number];

export const queueNameValues = [
  "approval-followup",
  "leaderboard-rebuild",
  "notification-dispatch",
  "outbox-dispatch",
] as const;
export type QueueName = (typeof queueNameValues)[number];

export const eventTypeValues = [
  "task.submission.pending_review",
  "task.submission.approved",
  "task.submission.rejected",
  "reward.order.pending_review",
  "reward.order.approved",
  "reward.order.rejected",
  "leaderboard.rebuild.requested",
  "notification.dispatch.requested",
] as const;
export type EventType = (typeof eventTypeValues)[number];
