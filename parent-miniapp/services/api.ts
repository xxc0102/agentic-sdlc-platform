import type {
  ApprovalTicketSummary,
  AuthTokenBundle,
  KnowledgeCategorySummary,
  KnowledgeContentSummary,
  LeaderboardSnapshotSummary,
  NotificationSummary,
  OssUploadPolicy,
  PagedResponse,
  ParentChildCard,
  ParentHomeOverview,
  RewardItemSummary,
  RewardOrderSummary,
  TaskAssignmentSummary,
  TaskSubmissionSummary,
  FeedPostSummary,
} from "../types/models";
import { request } from "./http";

export function loginWithWechat(payload: {
  code: string;
  nickName?: string;
  avatarUrl?: string;
}) {
  return request<AuthTokenBundle>({
    url: "/auth/login/wechat",
    method: "POST",
    data: payload,
    auth: false,
  });
}

export function bindPhone(payload: {
  phone: string;
  verificationCode: string;
}) {
  return request<{ success: boolean }>({
    url: "/auth/bind-phone",
    method: "POST",
    data: payload,
  });
}

export function switchChild(studentId: string) {
  return request<AuthTokenBundle>({
    url: "/auth/switch-child",
    method: "POST",
    data: { studentId },
  });
}

export function getMe() {
  return request<AuthTokenBundle>({
    url: "/auth/me",
  });
}

export function getParentHome(studentId?: string) {
  return request<ParentHomeOverview>({
    url: studentId ? `/parent/home?studentId=${encodeURIComponent(studentId)}` : "/parent/home",
  });
}

export function getChildren() {
  return request<ParentChildCard[]>({
    url: "/parent/children",
  });
}

export function listTasks(query: Record<string, any>) {
  return request<PagedResponse<TaskAssignmentSummary>>({
    url: `/tasks${buildQuery(query)}`,
  });
}

export function createFamilyTask(payload: Record<string, any>) {
  return request<TaskAssignmentSummary>({
    url: "/tasks/family",
    method: "POST",
    data: payload,
  });
}

export function submitTask(assignmentId: string, payload: Record<string, any>) {
  return request<TaskSubmissionSummary>({
    url: `/tasks/${assignmentId}/submissions`,
    method: "POST",
    data: payload,
  });
}

export function listApprovals(query: Record<string, any>) {
  return request<PagedResponse<ApprovalTicketSummary>>({
    url: `/approvals${buildQuery(query)}`,
  });
}

export function decideApproval(ticketId: string, payload: {
  decision: "APPROVE" | "REJECT";
  note?: string;
}) {
  return request<any>({
    url: `/approvals/${ticketId}/decision`,
    method: "POST",
    data: payload,
  });
}

export function listPosts(query: Record<string, any>) {
  return request<PagedResponse<FeedPostSummary>>({
    url: `/feed/posts${buildQuery(query)}`,
  });
}

export function createPost(payload: Record<string, any>) {
  return request<FeedPostSummary>({
    url: "/feed/posts",
    method: "POST",
    data: payload,
  });
}

export function createComment(postId: string, payload: Record<string, any>) {
  return request<any>({
    url: `/feed/posts/${postId}/comments`,
    method: "POST",
    data: payload,
  });
}

export function togglePostLike(postId: string) {
  return request<{ liked: boolean }>({
    url: `/feed/posts/${postId}/likes/toggle`,
    method: "POST",
    data: {},
  });
}

export function toggleCommentLike(commentId: string) {
  return request<{ liked: boolean }>({
    url: `/feed/comments/${commentId}/likes/toggle`,
    method: "POST",
    data: {},
  });
}

export function getLatestLeaderboard(query: Record<string, any>) {
  return request<LeaderboardSnapshotSummary>({
    url: `/leaderboards/latest${buildQuery(query)}`,
  });
}

export function listKnowledgeCategories() {
  return request<KnowledgeCategorySummary[]>({
    url: "/knowledge/categories",
  });
}

export function listKnowledgeContents(query: Record<string, any>) {
  return request<PagedResponse<KnowledgeContentSummary>>({
    url: `/knowledge/contents${buildQuery(query)}`,
  });
}

export function getKnowledgeContent(contentId: string) {
  return request<KnowledgeContentSummary>({
    url: `/knowledge/contents/${contentId}`,
  });
}

export function listRewardItems(query: Record<string, any>) {
  return request<PagedResponse<RewardItemSummary>>({
    url: `/rewards/items${buildQuery(query)}`,
  });
}

export function listRewardOrders(query: Record<string, any>) {
  return request<PagedResponse<RewardOrderSummary>>({
    url: `/rewards/orders${buildQuery(query)}`,
  });
}

export function createRewardOrder(payload: Record<string, any>) {
  return request<RewardOrderSummary>({
    url: "/rewards/orders",
    method: "POST",
    data: payload,
  });
}

export function listNotifications(query: Record<string, any>) {
  return request<PagedResponse<NotificationSummary>>({
    url: `/notifications${buildQuery(query)}`,
  });
}

export function markNotificationRead(notificationId: string) {
  return request<{ success: boolean }>({
    url: `/notifications/${notificationId}/read`,
    method: "POST",
    data: {},
  });
}

export function createUploadPolicy(payload: {
  fileName: string;
  mimeType?: string;
  directory?: string;
  bizType?: string;
}) {
  return request<OssUploadPolicy>({
    url: "/uploads/policy",
    method: "POST",
    data: payload,
  });
}

function buildQuery(query?: Record<string, any>) {
  if (!query) {
    return "";
  }
  const pairs = Object.keys(query)
    .filter((key) => query[key] !== undefined && query[key] !== null && query[key] !== "")
    .map((key) => `${encodeURIComponent(key)}=${encodeURIComponent(String(query[key]))}`);
  return pairs.length ? `?${pairs.join("&")}` : "";
}
