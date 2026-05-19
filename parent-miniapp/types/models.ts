export type {
  ApprovalTicketSummary,
  AuthTokenBundle,
  FeedCommentSummary,
  FeedPostSummary,
  KnowledgeCategorySummary,
  KnowledgeContentSummary,
  LeaderboardEntrySummary,
  LeaderboardSnapshotSummary,
  NotificationSummary,
  PagedResponse,
  ParentChildCard,
  ParentHomeOverview,
  RewardItemSummary,
  RewardOrderSummary,
  TaskAssignmentSummary,
  TaskSubmissionSummary,
} from "../../shared-contracts/src/contracts.ts";

import type { CreateUploadSignatureRequest, UploadSignatureSummary } from "../../shared-contracts/src/contracts.ts";

export type OssUploadPolicy = UploadSignatureSummary;

export interface RuntimeConfig {
  apiBaseUrl: string;
  useMockWechat: boolean;
  mockWechatSuffix: string;
}

export interface UploadedAsset {
  assetId?: string;
  url: string;
  objectKey?: string;
  name: string;
  size?: number;
  mimeType?: string;
}

export type UploadBizType = CreateUploadSignatureRequest["purpose"];
