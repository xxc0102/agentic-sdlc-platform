import type {
  AccountRole,
  AccountStatus,
  ApprovalDecision,
  ApprovalStatus,
  ApprovalTicketType,
  BindingStatus,
  ContentModerationStatus,
  EventType,
  FeedPostType,
  FulfillmentStatus,
  LeaderboardType,
  NotificationStatus,
  NotificationType,
  OutboxStatus,
  ParentRelation,
  Permission,
  QueueName,
  RewardOrderStatus,
  RewardType,
  SeasonStatus,
  SortDirection,
  CoffeeOrderFulfillmentType,
  CoffeeOrderRefundStatus,
  CoffeeOrderStatus,
  CoffeePaymentMethod,
  CoffeePaymentStatus,
  CoffeeProductStatus,
  CoffeeRefundStatus,
  CoffeeSpecSelectionMode,
  CoffeeStatusLogType,
  CoffeeStoreStatus,
  TaskAssignmentScope,
  TaskAssignmentSource,
  TaskAssignmentStatus,
  TaskSubmissionStatus,
  TeacherRole,
  UploadPurpose,
} from "./enums.ts";

export interface PaginationQuery {
  page?: number;
  pageSize?: number;
  sortBy?: string;
  sortDir?: SortDirection;
}

export interface PagedResponse<T> {
  page: number;
  pageSize: number;
  total: number;
  hasMore: boolean;
  items: T[];
}

export interface AuthenticatedAccount {
  id: string;
  username: string;
  displayName: string;
  status: AccountStatus;
  primaryRole: AccountRole;
  roles: AccountRole[];
  permissions: Permission[];
  activeChildId?: string;
}

export interface ParentChildCard {
  bindingId: string;
  studentId: string;
  studentName: string;
  studentNo: string;
  relation: ParentRelation;
  status: BindingStatus;
  isDefault: boolean;
  classId?: string;
  className?: string;
  schoolName?: string;
  seasonId?: string;
  seasonName?: string;
  avatarUrl?: string;
}

export interface AuthTokenBundle {
  accessToken: string;
  accessTokenExpiresAt: string;
  refreshToken: string;
  refreshTokenExpiresAt: string;
  account: AuthenticatedAccount;
  children: ParentChildCard[];
}

export interface PasswordLoginRequest {
  username: string;
  password: string;
}

export interface WechatLoginRequest {
  code: string;
  nickName?: string;
  avatarUrl?: string;
}

export interface BindPhoneRequest {
  phone: string;
  verificationCode: string;
}

export interface RefreshTokenRequest {
  refreshToken: string;
}

export interface SwitchChildRequest {
  studentId: string;
}

export interface ChildSeasonOverview {
  studentId: string;
  seasonId: string;
  seasonName: string;
  seasonStatus: SeasonStatus;
  classId?: string;
  className?: string;
  starBalance: number;
  lotteryTicketBalance: number;
  growthValueBalance: number;
  rankScore: number;
  pendingReviewCount: number;
  taskAssignedCount: number;
  taskApprovedCount: number;
  taskRejectedCount: number;
  unreadNotificationCount: number;
}

export interface ParentHomeOverview {
  accountId: string;
  displayName: string;
  defaultChildId?: string;
  children: ParentChildCard[];
  activeChild?: ChildSeasonOverview;
}

export interface TaskAssignmentSummary {
  assignmentId: string;
  seasonId: string;
  title: string;
  description?: string;
  source: TaskAssignmentSource;
  scope: TaskAssignmentScope;
  status: TaskAssignmentStatus;
  requiresProof: boolean;
  rewardStar: number;
  rewardGrowthValue: number;
  rewardLotteryTicket: number;
  rewardRankScore: number;
  startsAt?: string;
  dueAt?: string;
  studentId?: string;
  classId?: string;
  latestSubmissionStatus?: TaskSubmissionStatus;
  latestSubmissionId?: string;
  latestSubmissionAttemptNo?: number;
}

export interface CreateFamilyTaskRequest {
  studentId: string;
  seasonId: string;
  title: string;
  description?: string;
  requiresProof?: boolean;
  rewardStar?: number;
  rewardGrowthValue?: number;
  rewardLotteryTicket?: number;
  rewardRankScore?: number;
  startsAt?: string;
  dueAt?: string;
}

export interface SubmitTaskRequest {
  studentId: string;
  proofText?: string;
  proofJson?: Record<string, unknown>;
  assetIds?: string[];
}

export interface TaskSubmissionSummary {
  submissionId: string;
  assignmentId: string;
  studentId: string;
  status: TaskSubmissionStatus;
  attemptNo: number;
  proofText?: string;
  rejectionReason?: string;
  submittedAt: string;
  reviewedAt?: string;
}

export interface ApprovalTicketSummary {
  ticketId: string;
  ticketNo: string;
  ticketType: ApprovalTicketType;
  status: ApprovalStatus;
  studentId: string;
  studentName: string;
  submittedAt: string;
  currentStep: string;
  decisionNote?: string;
  snapshot?: Record<string, unknown>;
}

export interface ApprovalDecisionRequest {
  decision: ApprovalDecision;
  note?: string;
}

export interface ApprovalDecisionResponse {
  ticketId: string;
  status: ApprovalStatus;
  submissionStatus?: TaskSubmissionStatus;
  rewardOrderStatus?: RewardOrderStatus;
  affectedStudentSeasonId?: string;
  settlementId?: string;
  processedAt: string;
}

export interface FeedCommentSummary {
  commentId: string;
  postId: string;
  authorAccountId: string;
  authorName: string;
  authorStudentId?: string;
  content: string;
  moderationStatus: ContentModerationStatus;
  likeCount: number;
  replyCount: number;
  createdAt: string;
  parentCommentId?: string;
  rootCommentId?: string;
  likedByCurrentUser?: boolean;
}

export interface FeedPostSummary {
  postId: string;
  classId: string;
  seasonId?: string;
  postType: FeedPostType;
  title?: string;
  content: string;
  authorAccountId: string;
  authorName: string;
  authorStudentId?: string;
  moderationStatus: ContentModerationStatus;
  likeCount: number;
  commentCount: number;
  publishedAt: string;
  lastInteractedAt: string;
  isPinned: boolean;
  likedByCurrentUser?: boolean;
  assetUrls?: string[];
  latestComments?: FeedCommentSummary[];
}

export interface CreateFeedPostRequest {
  classId: string;
  seasonId?: string;
  studentId?: string;
  postType: FeedPostType;
  title?: string;
  content: string;
  assetIds?: string[];
}

export interface CreateFeedCommentRequest {
  studentId?: string;
  content: string;
  parentCommentId?: string;
  rootCommentId?: string;
}

export interface CreateUploadSignatureRequest {
  purpose: UploadPurpose;
  fileName: string;
  contentType: string;
  contentLength: number;
  studentId?: string;
}

export interface UploadSignatureSummary {
  assetId: string;
  uploadKey: string;
  bucket: string;
  objectKey: string;
  publicUrl?: string;
  fileUrl?: string;
  expiresAt: string;
  headers: Record<string, string>;
  formData?: Record<string, string>;
  fileFieldName?: string;
  method: "PUT" | "POST";
  uploadUrl: string;
}

export interface LeaderboardEntrySummary {
  rankPosition: number;
  studentId: string;
  studentName: string;
  studentSeasonId: string;
  scoreValue: number;
  starBalance: number;
  growthValue: number;
  lotteryTicket: number;
  rankScore: number;
  deltaRank?: number;
}

export interface LeaderboardSnapshotSummary {
  snapshotId: string;
  seasonId: string;
  classId: string;
  boardType: LeaderboardType;
  periodKey: string;
  version: number;
  totalParticipants: number;
  snapshotAt: string;
  entries: LeaderboardEntrySummary[];
}

export interface KnowledgeCategorySummary {
  categoryId: string;
  code: string;
  name: string;
  sortOrder: number;
}

export interface KnowledgeContentSummary {
  contentId: string;
  categoryId: string;
  title: string;
  summary?: string;
  coverUrl?: string;
  isFeatured: boolean;
  publishedAt?: string;
  bodyJson: Record<string, unknown>;
}

export interface RewardItemSummary {
  rewardItemId: string;
  code: string;
  seasonId?: string;
  classId?: string;
  rewardType: RewardType;
  title: string;
  description?: string;
  priceStar: number;
  priceLotteryTicket: number;
  priceGrowthValue: number;
  stockTotal?: number;
  stockLocked: number;
  stockUsed: number;
  perChildLimit?: number;
  requiresShipping: boolean;
  requiresPromiseNote: boolean;
  coverUrl?: string;
}

export interface ShippingAddressPayload {
  consignee: string;
  mobile: string;
  address: string;
}

export interface CreateRewardOrderRequest {
  studentId: string;
  rewardItemId: string;
  promiseNote?: string;
  shippingAddress?: ShippingAddressPayload;
  remark?: string;
  idempotencyKey: string;
}

export interface RewardOrderFulfillmentRequest {
  orderId: string;
  fulfillmentStatus: "PROCESSING" | "SHIPPED" | "DELIVERED" | "CONFIRMED";
  shippingCompany?: string;
  trackingNo?: string;
  note?: string;
}

export interface RewardOrderSummary {
  orderId: string;
  orderNo: string;
  rewardItemId: string;
  studentId: string;
  seasonId?: string;
  rewardType: RewardType;
  rewardTitle: string;
  status: RewardOrderStatus;
  fulfillmentStatus: FulfillmentStatus;
  promiseNote?: string;
  shippingAddress?: ShippingAddressPayload;
  approvedAt?: string;
  rejectedAt?: string;
  fulfilledAt?: string;
  completedAt?: string;
  createdAt: string;
}

export interface NotificationSummary {
  notificationId: string;
  type: NotificationType;
  title: string;
  content: string;
  status: NotificationStatus;
  bizType?: string;
  bizId?: string;
  recipientStudentId?: string;
  readAt?: string;
  createdAt: string;
}

export interface BatchNotificationRequest {
  recipientAccountIds?: string[];
  recipientStudentIds?: string[];
  classId?: string;
  seasonId?: string;
  type: NotificationType;
  title: string;
  content: string;
  bizType?: string;
  bizId?: string;
}

export interface TeacherSummary {
  teacherProfileId: string;
  accountId: string;
  teacherNo: string;
  realName: string;
  mobile?: string;
  title?: string;
  subjectName?: string;
  classRoles: Array<{
    classId: string;
    className: string;
    role: TeacherRole;
  }>;
}

export interface ClassroomSummary {
  classId: string;
  schoolId: string;
  schoolName: string;
  gradeLevelId: string;
  gradeLevelName: string;
  code: string;
  name: string;
  enrollmentYear: number;
  studentCount: number;
}

export interface StudentSummary {
  studentId: string;
  schoolId?: string;
  schoolName?: string;
  gradeLevelId?: string;
  gradeLevelName?: string;
  studentNo: string;
  realName: string;
  currentClassId?: string;
  currentClassName?: string;
  parentBindings: Array<{
    bindingId: string;
    parentAccountId: string;
    parentName: string;
    relation: ParentRelation;
    status: BindingStatus;
  }>;
}

export interface CreateBindingRequest {
  parentAccountId: string;
  studentId: string;
  relation: ParentRelation;
  isDefault?: boolean;
  note?: string;
}

export interface CreateSchoolTaskAssignmentRequest {
  seasonId: string;
  classId: string;
  taskTemplateId?: string;
  title: string;
  description?: string;
  requiresProof?: boolean;
  rewardStar?: number;
  rewardGrowthValue?: number;
  rewardLotteryTicket?: number;
  rewardRankScore?: number;
  startsAt?: string;
  dueAt?: string;
}

export interface DomainEventSummary {
  outboxId: string;
  eventType: EventType;
  aggregateType: string;
  aggregateId: string;
  status: OutboxStatus;
  retryCount: number;
  availableAt: string;
  processedAt?: string;
  payload: Record<string, unknown>;
}

export interface QueueJobPayload {
  queueName: QueueName;
  eventType: EventType;
  aggregateId: string;
  studentId?: string;
  classId?: string;
  seasonId?: string;
  ticketId?: string;
  rewardOrderId?: string;
  notificationId?: string;
}

export interface CoffeeStoreSummary {
  storeId: string;
  code: string;
  name: string;
  phone?: string;
  address: string;
  status: CoffeeStoreStatus;
  currencyCode: string;
  pickupPrefix: string;
  pickupSequencePadding: number;
  businessHours?: Record<string, unknown>;
  createdAt: string;
  updatedAt: string;
}

export interface CoffeeAdminLoginRequest {
  username: string;
  password: string;
}

export interface CoffeeAdminSession {
  accessToken: string;
  accessTokenExpiresAt: string;
  refreshToken: string;
  refreshTokenExpiresAt: string;
  account: {
    id: string;
    username: string;
    displayName: string;
    primaryRole: AccountRole;
    roles: AccountRole[];
    permissions: Permission[];
  };
  store: CoffeeStoreSummary;
}

export interface CoffeeStoreTableSummary {
  tableId: string;
  storeId: string;
  code: string;
  name: string;
  areaLabel?: string;
  capacity?: number;
  sortOrder: number;
  isDefault: boolean;
  isActive: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface CoffeeCategorySummary {
  categoryId: string;
  storeId: string;
  code: string;
  name: string;
  sortOrder: number;
  isEnabled: boolean;
  productCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface UpsertCoffeeCategoryRequest {
  categoryId?: string;
  code: string;
  name: string;
  sortOrder?: number;
  isEnabled?: boolean;
}

export interface CoffeeSpecItemSummary {
  itemId: string;
  code: string;
  name: string;
  priceDelta: string;
  isDefault: boolean;
  isEnabled: boolean;
  sortOrder: number;
}

export interface CoffeeSpecGroupSummary {
  specGroupId: string;
  storeId: string;
  code: string;
  name: string;
  selectionMode: CoffeeSpecSelectionMode;
  description?: string;
  isEnabled: boolean;
  sortOrder: number;
  items: CoffeeSpecItemSummary[];
  createdAt: string;
  updatedAt: string;
}

export interface UpsertCoffeeSpecGroupRequest {
  specGroupId?: string;
  code: string;
  name: string;
  selectionMode: CoffeeSpecSelectionMode;
  description?: string;
  isEnabled?: boolean;
  sortOrder?: number;
  items: Array<{
    itemId?: string;
    code: string;
    name: string;
    priceDelta?: string;
    isDefault?: boolean;
    isEnabled?: boolean;
    sortOrder?: number;
  }>;
}

export interface CoffeeProductSpecBindingSummary {
  bindingId: string;
  specGroupId: string;
  isRequired: boolean;
  minSelections: number;
  maxSelections: number;
  sortOrder: number;
  specGroup: CoffeeSpecGroupSummary;
}

export interface CoffeeProductSummary {
  productId: string;
  storeId: string;
  categoryId: string;
  categoryName: string;
  imageAssetId?: string;
  imageUrl?: string;
  code: string;
  name: string;
  description?: string;
  status: CoffeeProductStatus;
  basePrice: string;
  stockQuantity: number;
  soldCount: number;
  sortOrder: number;
  isRecommend: boolean;
  specBindings: CoffeeProductSpecBindingSummary[];
  createdAt: string;
  updatedAt: string;
}

export interface UpsertCoffeeProductRequest {
  productId?: string;
  categoryId: string;
  imageAssetId?: string;
  code: string;
  name: string;
  description?: string;
  status?: CoffeeProductStatus;
  basePrice: string;
  stockQuantity?: number;
  sortOrder?: number;
  isRecommend?: boolean;
  specBindings?: Array<{
    specGroupId: string;
    isRequired?: boolean;
    minSelections?: number;
    maxSelections?: number;
    sortOrder?: number;
  }>;
}

export interface CoffeeCashierCatalogSummary {
  store: CoffeeStoreSummary;
  categories: CoffeeCategorySummary[];
  tables: CoffeeStoreTableSummary[];
  products: CoffeeProductSummary[];
}

export interface CoffeeOrderItemPricePreview {
  productId: string;
  productName: string;
  quantity: number;
  basePrice: string;
  specAmount: string;
  lineTotalAmount: string;
  selections: Array<{
    specGroupId: string;
    specGroupName: string;
    itemId: string;
    itemName: string;
    priceDelta: string;
  }>;
}

export interface PreviewCoffeeOrderRequest {
  fulfillmentType: CoffeeOrderFulfillmentType;
  tableId?: string;
  customerNote?: string;
  items: Array<{
    productId: string;
    quantity: number;
    remark?: string;
    specItemIds?: string[];
  }>;
}

export interface CoffeeOrderPricePreview {
  itemCount: number;
  subtotalAmount: string;
  specAmount: string;
  totalAmount: string;
  items: CoffeeOrderItemPricePreview[];
}

export interface CreateCoffeeOrderRequest extends PreviewCoffeeOrderRequest {
  paymentMethod?: CoffeePaymentMethod;
}

export interface CoffeeOrderItemSummary {
  orderItemId: string;
  productId?: string;
  productCode: string;
  productName: string;
  basePrice: string;
  quantity: number;
  specPrice: string;
  unitPrice: string;
  lineTotalAmount: string;
  remark?: string;
  specSelections: Array<{
    specGroupId?: string;
    specItemId?: string;
    groupName: string;
    itemName: string;
    priceDelta: string;
    sortOrder: number;
  }>;
}

export interface CoffeePaymentRecordSummary {
  paymentRecordId: string;
  orderId: string;
  paymentMethod: CoffeePaymentMethod;
  status: CoffeePaymentStatus;
  amount: string;
  transactionNo?: string;
  channelReference?: string;
  paidAt?: string;
  remark?: string;
  createdAt: string;
  updatedAt: string;
}

export interface CoffeeRefundRecordSummary {
  refundRecordId: string;
  orderId: string;
  paymentRecordId?: string;
  refundNo: string;
  status: CoffeeRefundStatus;
  refundAmount: string;
  reason?: string;
  requestedAt: string;
  processedAt?: string;
  createdAt: string;
  updatedAt: string;
}

export interface CoffeeStatusLogSummary {
  logId: string;
  orderId?: string;
  paymentRecordId?: string;
  refundRecordId?: string;
  actorAccountId: string;
  actorName?: string;
  logType: CoffeeStatusLogType;
  fromStatus?: string;
  toStatus: string;
  note?: string;
  payload?: Record<string, unknown>;
  createdAt: string;
}

export interface CoffeeOrderSummary {
  orderId: string;
  orderNo: string;
  storeId: string;
  tableId?: string;
  tableName?: string;
  tableNo?: string;
  fulfillmentType: CoffeeOrderFulfillmentType;
  status: CoffeeOrderStatus;
  paymentStatus: CoffeePaymentStatus;
  refundStatus: CoffeeOrderRefundStatus;
  businessDate: string;
  pickupSequence: number;
  pickupCode: string;
  customerNote?: string;
  itemCount: number;
  subtotalAmount: string;
  specAmount: string;
  totalAmount: string;
  paidAmount: string;
  refundedAmount: string;
  placedAt: string;
  startedPreparingAt?: string;
  completedAt?: string;
  cancelledAt?: string;
  refundedAt?: string;
  createdAt: string;
  updatedAt: string;
  items: CoffeeOrderItemSummary[];
  paymentRecords: CoffeePaymentRecordSummary[];
  refundRecords: CoffeeRefundRecordSummary[];
}

export interface CoffeeQueueSummary {
  waiting: CoffeeOrderSummary[];
  preparing: CoffeeOrderSummary[];
  completed: CoffeeOrderSummary[];
}

export interface UpdateCoffeeOrderStatusRequest {
  orderId: string;
  status: "PREPARING" | "COMPLETED";
  note?: string;
}

export interface CreateCoffeeRefundRequest {
  orderId: string;
  refundAmount?: string;
  reason?: string;
}

export interface CoffeeOperationsOverview {
  totalCategories: number;
  enabledCategories: number;
  totalProducts: number;
  activeProducts: number;
  soldOutProducts: number;
  waitingOrders: number;
  preparingOrders: number;
  completedOrders: number;
  refundingOrders: number;
  todayRevenue: string;
}
