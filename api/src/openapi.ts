import { sharedComponentSchemas } from "../../shared-contracts/src/index.ts";

function jsonContent(schemaRefOrInline: unknown) {
  return {
    "application/json": {
      schema: schemaRefOrInline,
    },
  };
}

function okEnvelopeSchema(dataSchema: unknown) {
  return {
    type: "object",
    required: ["code", "msg", "data"],
    properties: {
      code: { type: "integer", example: 200 },
      msg: { type: "string", example: "ok" },
      data: dataSchema,
    },
  };
}

function pagedQueryParameters(sortByDescription: string) {
  return [
    { name: "page", in: "query", schema: { type: "integer", minimum: 1, default: 1 } },
    { name: "pageSize", in: "query", schema: { type: "integer", minimum: 1, maximum: 100, default: 20 } },
    { name: "sortBy", in: "query", schema: { type: "string" }, description: sortByDescription },
    { name: "sortDir", in: "query", schema: { $ref: "#/components/schemas/SortDirection" } },
  ];
}

export function buildOpenApiDocument() {
  return {
    openapi: "3.1.0",
    info: {
      title: "Sunny Parent Platform API",
      version: "0.1.0",
      description:
        "独立家长端、教师/班级/学生后台与异步 worker 的业务后端接口契约。覆盖登录绑定、任务审核、成长结算、社交互动、榜单、知识广场、商城兑换与消息通知。",
    },
    servers: [{ url: "/" }],
    tags: [
      { name: "health" },
      { name: "auth" },
      { name: "parent" },
      { name: "tasks" },
      { name: "approvals" },
      { name: "feed" },
      { name: "leaderboards" },
      { name: "knowledge" },
      { name: "rewards" },
      { name: "notifications" },
      { name: "admin" },
      { name: "outbox" },
      { name: "coffee" },
    ],
    components: {
      securitySchemes: {
        bearerAuth: {
          type: "http",
          scheme: "bearer",
          bearerFormat: "JWT",
        },
      },
      schemas: sharedComponentSchemas,
    },
    paths: {
      "/health": {
        get: {
          tags: ["health"],
          summary: "健康检查",
          responses: {
            "200": {
              description: "服务可用",
              content: jsonContent({
                type: "object",
                required: ["status", "timestamp"],
                properties: {
                  status: { type: "string", enum: ["ok"] },
                  timestamp: { type: "string", format: "date-time" },
                },
              }),
            },
          },
        },
      },
      "/auth/login/password": {
        post: {
          tags: ["auth"],
          summary: "账号密码登录",
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/PasswordLoginRequest" }) },
          responses: {
            "200": { description: "登录成功", content: jsonContent({ $ref: "#/components/schemas/AuthTokenBundle" }) },
          },
        },
      },
      "/api/auth/login": {
        post: {
          tags: ["auth"],
          summary: "后台兼容登录入口",
          requestBody: {
            required: true,
            content: jsonContent({
              type: "object",
              required: ["userName", "password"],
              properties: {
                userName: { type: "string" },
                password: { type: "string" },
              },
            }),
          },
          responses: {
            "200": {
              description: "登录成功",
              content: jsonContent(
                okEnvelopeSchema({
                  type: "object",
                  required: ["token", "refreshToken"],
                  properties: {
                    token: { type: "string" },
                    refreshToken: { type: "string" },
                    userInfo: { type: "object", additionalProperties: true },
                    permissions: { type: "array", items: { type: "string" } },
                    menus: { type: "array", items: { type: "object", additionalProperties: true } },
                  },
                }),
              ),
            },
          },
        },
      },
      "/auth/login/wechat": {
        post: {
          tags: ["auth"],
          summary: "微信登录",
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/WechatLoginRequest" }) },
          responses: {
            "200": { description: "登录成功", content: jsonContent({ $ref: "#/components/schemas/AuthTokenBundle" }) },
          },
        },
      },
      "/auth/bind-phone": {
        post: {
          tags: ["auth"],
          summary: "绑定手机号",
          security: [{ bearerAuth: [] }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/BindPhoneRequest" }) },
          responses: {
            "200": {
              description: "绑定成功",
              content: jsonContent({
                type: "object",
                required: ["success"],
                properties: { success: { type: "boolean" } },
              }),
            },
          },
        },
      },
      "/auth/refresh": {
        post: {
          tags: ["auth"],
          summary: "刷新 access token",
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/RefreshTokenRequest" }) },
          responses: {
            "200": { description: "刷新成功", content: jsonContent({ $ref: "#/components/schemas/AuthTokenBundle" }) },
          },
        },
      },
      "/auth/switch-child": {
        post: {
          tags: ["auth"],
          summary: "切换当前孩子",
          security: [{ bearerAuth: [] }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/SwitchChildRequest" }) },
          responses: {
            "200": { description: "切换成功", content: jsonContent({ $ref: "#/components/schemas/AuthTokenBundle" }) },
          },
        },
      },
      "/auth/me": {
        get: {
          tags: ["auth"],
          summary: "当前登录态",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": { description: "当前账户", content: jsonContent({ $ref: "#/components/schemas/AuthTokenBundle" }) },
          },
        },
      },
      "/auth/uploads/sign": {
        post: {
          tags: ["auth"],
          summary: "申请 OSS 上传签名与 assetId",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/CreateUploadSignatureRequest" }),
          },
          responses: {
            "200": {
              description: "签名成功",
              content: jsonContent({ $ref: "#/components/schemas/UploadSignatureSummary" }),
            },
          },
        },
      },
      "/uploads/policy": {
        post: {
          tags: ["auth"],
          summary: "上传签名兼容入口",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({
              type: "object",
              required: ["fileName"],
              properties: {
                fileName: { type: "string" },
                mimeType: { type: "string" },
                contentType: { type: "string" },
                contentLength: { type: "integer", minimum: 1 },
                directory: { type: "string" },
                bizType: { type: "string" },
                purpose: { type: "string" },
                studentId: { type: "string", pattern: "^[0-9]+$" },
              },
            }),
          },
          responses: {
            "200": {
              description: "签名成功",
              content: jsonContent({
                allOf: [
                  { $ref: "#/components/schemas/UploadSignatureSummary" },
                  {
                    type: "object",
                    required: ["fileUrl", "fileFieldName"],
                    properties: {
                      fileUrl: { type: "string", format: "uri" },
                      publicUrl: { type: "string", format: "uri" },
                      fileFieldName: { type: "string", example: "file" },
                    },
                  },
                ],
              }),
            },
          },
        },
      },
      "/parent/home": {
        get: {
          tags: ["parent"],
          summary: "家长首页聚合",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "studentId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": { description: "首页聚合", content: jsonContent({ $ref: "#/components/schemas/ParentHomeOverview" }) },
          },
        },
      },
      "/home": {
        get: {
          tags: ["parent"],
          summary: "家教平台闭环遗留兼容首页入口",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": {
              description: "兼容首页聚合",
              content: jsonContent({ $ref: "#/components/schemas/ParentHomeOverview" }),
            },
          },
        },
      },
      "/parent/children": {
        get: {
          tags: ["parent"],
          summary: "我的孩子列表",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": {
              description: "孩子列表",
              content: jsonContent({
                type: "array",
                items: { $ref: "#/components/schemas/ParentChildCard" },
              }),
            },
          },
        },
      },
      "/tutors": {
        get: {
          tags: ["admin"],
          summary: "家教平台闭环遗留兼容教师列表入口",
          security: [{ bearerAuth: [] }],
          parameters: [...pagedQueryParameters("兼容 tutor-platform gate 校验")],
          responses: {
            "200": {
              description: "兼容教师列表",
              content: jsonContent(okEnvelopeSchema({ type: "array", items: { type: "object", additionalProperties: true } })),
            },
          },
        },
      },
      "/tutors/{tutorId}": {
        get: {
          tags: ["admin"],
          summary: "家教平台闭环遗留兼容教师详情入口",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "tutorId", in: "path", required: true, schema: { type: "string" } }],
          responses: {
            "200": {
              description: "兼容教师详情",
              content: jsonContent(okEnvelopeSchema({ type: "object", additionalProperties: true })),
            },
          },
        },
      },
      "/needs": {
        get: {
          tags: ["admin"],
          summary: "家教平台闭环遗留兼容需求列表入口",
          security: [{ bearerAuth: [] }],
          parameters: [...pagedQueryParameters("兼容 tutor-platform gate 校验")],
          responses: {
            "200": {
              description: "兼容需求列表",
              content: jsonContent(okEnvelopeSchema({ type: "array", items: { type: "object", additionalProperties: true } })),
            },
          },
        },
      },
      "/orders": {
        get: {
          tags: ["rewards"],
          summary: "家教平台闭环遗留兼容订单列表入口",
          security: [{ bearerAuth: [] }],
          parameters: [...pagedQueryParameters("兼容 tutor-platform gate 校验")],
          responses: {
            "200": {
              description: "兼容订单列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedRewardOrderSummary" }),
            },
          },
        },
      },
      "/orders/{orderId}": {
        get: {
          tags: ["rewards"],
          summary: "家教平台闭环遗留兼容订单详情入口",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "orderId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": {
              description: "兼容订单详情",
              content: jsonContent({ $ref: "#/components/schemas/RewardOrderSummary" }),
            },
          },
        },
      },
      "/orders/{orderId}/reviews": {
        post: {
          tags: ["rewards"],
          summary: "家教平台闭环遗留兼容订单评价入口",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "orderId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          requestBody: {
            required: true,
            content: jsonContent({
              type: "object",
              properties: {
                rating: { type: "integer", minimum: 1, maximum: 5 },
                content: { type: "string" },
              },
            }),
          },
          responses: {
            "200": {
              description: "兼容评价成功",
              content: jsonContent(
                okEnvelopeSchema({
                  type: "object",
                  required: ["reviewSubmitted"],
                  properties: {
                    reviewSubmitted: { type: "boolean" },
                  },
                }),
              ),
            },
          },
        },
      },
      "/tutor-applications/me": {
        get: {
          tags: ["admin"],
          summary: "家教平台闭环遗留兼容我的申请入口",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": {
              description: "兼容申请详情",
              content: jsonContent(okEnvelopeSchema({ type: "object", additionalProperties: true })),
            },
          },
        },
      },
      "/tasks": {
        get: {
          tags: ["tasks"],
          summary: "任务列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "studentId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "seasonId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "classId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "status", in: "query", schema: { $ref: "#/components/schemas/TaskAssignmentStatus" } },
            ...pagedQueryParameters("支持 dueAt、publishedAt"),
          ],
          responses: {
            "200": {
              description: "任务列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedTaskAssignmentSummary" }),
            },
          },
        },
      },
      "/tasks/family": {
        post: {
          tags: ["tasks"],
          summary: "创建家庭补充任务",
          security: [{ bearerAuth: [] }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/CreateFamilyTaskRequest" }) },
          responses: {
            "201": { description: "创建成功", content: jsonContent({ $ref: "#/components/schemas/TaskAssignmentSummary" }) },
          },
        },
      },
      "/tasks/{assignmentId}/submissions": {
        post: {
          tags: ["tasks"],
          summary: "提交任务打卡",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "assignmentId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/SubmitTaskRequest" }) },
          responses: {
            "201": { description: "提交成功", content: jsonContent({ $ref: "#/components/schemas/TaskSubmissionSummary" }) },
          },
        },
      },
      "/approvals": {
        get: {
          tags: ["approvals"],
          summary: "待我审核列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "studentId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "ticketType", in: "query", schema: { $ref: "#/components/schemas/ApprovalTicketType" } },
            { name: "status", in: "query", schema: { $ref: "#/components/schemas/ApprovalStatus" } },
            ...pagedQueryParameters("支持 submittedAt"),
          ],
          responses: {
            "200": {
              description: "审核列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedApprovalTicketSummary" }),
            },
          },
        },
      },
      "/approvals/{ticketId}/decision": {
        post: {
          tags: ["approvals"],
          summary: "审核通过或驳回",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "ticketId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/ApprovalDecisionRequest" }) },
          responses: {
            "200": { description: "审核完成", content: jsonContent({ $ref: "#/components/schemas/ApprovalDecisionResponse" }) },
          },
        },
      },
      "/feed/posts": {
        get: {
          tags: ["feed"],
          summary: "班级动态列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "classId", in: "query", required: true, schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "seasonId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            ...pagedQueryParameters("支持 publishedAt、lastInteractedAt"),
          ],
          responses: {
            "200": { description: "动态列表", content: jsonContent({ $ref: "#/components/schemas/PagedFeedPostSummary" }) },
          },
        },
        post: {
          tags: ["feed"],
          summary: "发布班级动态",
          security: [{ bearerAuth: [] }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/CreateFeedPostRequest" }) },
          responses: {
            "201": { description: "发布成功", content: jsonContent({ $ref: "#/components/schemas/FeedPostSummary" }) },
          },
        },
      },
      "/feed/posts/{postId}/comments": {
        post: {
          tags: ["feed"],
          summary: "发表评论",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "postId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/CreateFeedCommentRequest" }) },
          responses: {
            "201": { description: "评论成功", content: jsonContent({ $ref: "#/components/schemas/FeedCommentSummary" }) },
          },
        },
      },
      "/feed/posts/{postId}/likes/toggle": {
        post: {
          tags: ["feed"],
          summary: "切换帖子点赞",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "postId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": {
              description: "操作成功",
              content: jsonContent({
                type: "object",
                required: ["liked"],
                properties: { liked: { type: "boolean" } },
              }),
            },
          },
        },
      },
      "/feed/comments/{commentId}/likes/toggle": {
        post: {
          tags: ["feed"],
          summary: "切换评论点赞",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "commentId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": {
              description: "操作成功",
              content: jsonContent({
                type: "object",
                required: ["liked"],
                properties: { liked: { type: "boolean" } },
              }),
            },
          },
        },
      },
      "/leaderboards/latest": {
        get: {
          tags: ["leaderboards"],
          summary: "读取最新榜单快照",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "classId", in: "query", required: true, schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "seasonId", in: "query", required: true, schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "boardType", in: "query", required: true, schema: { $ref: "#/components/schemas/LeaderboardType" } },
            { name: "periodKey", in: "query", required: true, schema: { type: "string" } },
            { name: "limit", in: "query", schema: { type: "integer", minimum: 1, maximum: 100, default: 20 } },
          ],
          responses: {
            "200": {
              description: "榜单快照",
              content: jsonContent({ $ref: "#/components/schemas/LeaderboardSnapshotSummary" }),
            },
          },
        },
      },
      "/knowledge/categories": {
        get: {
          tags: ["knowledge"],
          summary: "知识分类",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": {
              description: "分类列表",
              content: jsonContent({
                type: "array",
                items: { $ref: "#/components/schemas/KnowledgeCategorySummary" },
              }),
            },
          },
        },
      },
      "/knowledge/contents": {
        get: {
          tags: ["knowledge"],
          summary: "知识内容列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "categoryId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "featuredOnly", in: "query", schema: { type: "boolean" } },
            ...pagedQueryParameters("支持 publishedAt、sortOrder"),
          ],
          responses: {
            "200": {
              description: "内容列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedKnowledgeContentSummary" }),
            },
          },
        },
      },
      "/knowledge/contents/{contentId}": {
        get: {
          tags: ["knowledge"],
          summary: "知识内容详情",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "contentId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": { description: "内容详情", content: jsonContent({ $ref: "#/components/schemas/KnowledgeContentSummary" }) },
          },
        },
      },
      "/rewards/items": {
        get: {
          tags: ["rewards"],
          summary: "奖励商城列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "seasonId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "classId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "rewardType", in: "query", schema: { $ref: "#/components/schemas/RewardType" } },
            ...pagedQueryParameters("支持 sortOrder、publishedAt"),
          ],
          responses: {
            "200": {
              description: "奖励列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedRewardItemSummary" }),
            },
          },
        },
      },
      "/rewards/orders": {
        get: {
          tags: ["rewards"],
          summary: "兑换记录",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "studentId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "status", in: "query", schema: { $ref: "#/components/schemas/RewardOrderStatus" } },
            ...pagedQueryParameters("支持 createdAt"),
          ],
          responses: {
            "200": {
              description: "兑换记录",
              content: jsonContent({ $ref: "#/components/schemas/PagedRewardOrderSummary" }),
            },
          },
        },
        post: {
          tags: ["rewards"],
          summary: "发起奖励兑换",
          security: [{ bearerAuth: [] }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/CreateRewardOrderRequest" }) },
          responses: {
            "201": { description: "兑换成功", content: jsonContent({ $ref: "#/components/schemas/RewardOrderSummary" }) },
          },
        },
      },
      "/rewards/orders/fulfillment": {
        post: {
          tags: ["rewards"],
          summary: "更新奖励履约进度",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/RewardOrderFulfillmentRequest" }),
          },
          responses: {
            "200": { description: "更新成功", content: jsonContent({ $ref: "#/components/schemas/RewardOrderSummary" }) },
          },
        },
      },
      "/notifications": {
        get: {
          tags: ["notifications"],
          summary: "消息通知列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "studentId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "status", in: "query", schema: { $ref: "#/components/schemas/NotificationStatus" } },
            ...pagedQueryParameters("支持 createdAt"),
          ],
          responses: {
            "200": {
              description: "消息列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedNotificationSummary" }),
            },
          },
        },
      },
      "/notifications/dispatch": {
        post: {
          tags: ["notifications"],
          summary: "批量创建并派发消息",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/BatchNotificationRequest" }),
          },
          responses: {
            "200": {
              description: "创建成功",
              content: jsonContent({
                type: "object",
                required: ["count", "notificationIds"],
                properties: {
                  count: { type: "integer", minimum: 1 },
                  notificationIds: {
                    type: "array",
                    items: { type: "string", pattern: "^[0-9]+$" },
                  },
                },
              }),
            },
          },
        },
      },
      "/notifications/{notificationId}/read": {
        post: {
          tags: ["notifications"],
          summary: "标记消息已读",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "notificationId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": {
              description: "标记成功",
              content: jsonContent({
                type: "object",
                required: ["success"],
                properties: { success: { type: "boolean" } },
              }),
            },
          },
        },
      },
      "/admin/teachers": {
        get: {
          tags: ["admin"],
          summary: "教师列表",
          security: [{ bearerAuth: [] }],
          parameters: pagedQueryParameters("支持 realName、createdAt"),
          responses: {
            "200": { description: "教师列表", content: jsonContent({ $ref: "#/components/schemas/PagedTeacherSummary" }) },
          },
        },
      },
      "/admin/classes": {
        get: {
          tags: ["admin"],
          summary: "班级列表",
          security: [{ bearerAuth: [] }],
          parameters: pagedQueryParameters("支持 name、enrollmentYear"),
          responses: {
            "200": { description: "班级列表", content: jsonContent({ $ref: "#/components/schemas/PagedClassroomSummary" }) },
          },
        },
      },
      "/admin/students": {
        get: {
          tags: ["admin"],
          summary: "学生列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "classId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            ...pagedQueryParameters("支持 realName、studentNo"),
          ],
          responses: {
            "200": { description: "学生列表", content: jsonContent({ $ref: "#/components/schemas/PagedStudentSummary" }) },
          },
        },
      },
      "/admin/bindings": {
        post: {
          tags: ["admin"],
          summary: "创建家长-孩子绑定",
          security: [{ bearerAuth: [] }],
          requestBody: { required: true, content: jsonContent({ $ref: "#/components/schemas/CreateBindingRequest" }) },
          responses: {
            "201": { description: "绑定成功", content: jsonContent({ $ref: "#/components/schemas/ParentChildCard" }) },
          },
        },
      },
      "/admin/tasks/school": {
        post: {
          tags: ["admin"],
          summary: "教师或后台创建班级任务",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/CreateSchoolTaskAssignmentRequest" }),
          },
          responses: {
            "201": { description: "创建成功", content: jsonContent({ $ref: "#/components/schemas/TaskAssignmentSummary" }) },
          },
        },
      },
      "/admin/outbox": {
        get: {
          tags: ["outbox"],
          summary: "领域事件 outbox 列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "status", in: "query", schema: { $ref: "#/components/schemas/OutboxStatus" } },
            ...pagedQueryParameters("支持 availableAt、createdAt"),
          ],
          responses: {
            "200": { description: "outbox 列表", content: jsonContent({ $ref: "#/components/schemas/PagedDomainEventSummary" }) },
          },
        },
      },
      "/coffee/auth/login": {
        post: {
          tags: ["coffee"],
          summary: "咖啡后台登录",
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/CoffeeAdminLoginRequest" }),
          },
          responses: {
            "200": { description: "登录成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeAdminSession" }) },
          },
        },
      },
      "/coffee/auth/me": {
        get: {
          tags: ["coffee"],
          summary: "咖啡后台当前登录态",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": { description: "当前登录态", content: jsonContent({ $ref: "#/components/schemas/CoffeeAdminSession" }) },
          },
        },
      },
      "/coffee/operations/overview": {
        get: {
          tags: ["coffee"],
          summary: "门店运营总览",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": {
              description: "运营总览",
              content: jsonContent({ $ref: "#/components/schemas/CoffeeOperationsOverview" }),
            },
          },
        },
      },
      "/coffee/cashier/catalog": {
        get: {
          tags: ["coffee"],
          summary: "收银台商品目录",
          security: [{ bearerAuth: [] }],
          responses: {
            "200": {
              description: "目录数据",
              content: jsonContent({ $ref: "#/components/schemas/CoffeeCashierCatalogSummary" }),
            },
          },
        },
      },
      "/coffee/categories": {
        get: {
          tags: ["coffee"],
          summary: "分类列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "keyword", in: "query", schema: { type: "string" } },
            { name: "status", in: "query", schema: { type: "string" } },
            ...pagedQueryParameters("支持 sortOrder、updatedAt、createdAt"),
          ],
          responses: {
            "200": {
              description: "分类列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedCoffeeCategorySummary" }),
            },
          },
        },
        post: {
          tags: ["coffee"],
          summary: "新增或更新分类",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/UpsertCoffeeCategoryRequest" }),
          },
          responses: {
            "200": { description: "保存成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeCategorySummary" }) },
          },
        },
      },
      "/coffee/categories/{categoryId}": {
        delete: {
          tags: ["coffee"],
          summary: "删除分类",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "categoryId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": {
              description: "删除成功",
              content: jsonContent({
                type: "object",
                required: ["categoryId", "deleted"],
                properties: {
                  categoryId: { type: "string", pattern: "^[0-9]+$" },
                  deleted: { type: "boolean" },
                },
              }),
            },
          },
        },
      },
      "/coffee/spec-groups": {
        get: {
          tags: ["coffee"],
          summary: "规格组列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "keyword", in: "query", schema: { type: "string" } },
            { name: "status", in: "query", schema: { type: "string" } },
            ...pagedQueryParameters("支持 sortOrder、updatedAt、createdAt"),
          ],
          responses: {
            "200": {
              description: "规格组列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedCoffeeSpecGroupSummary" }),
            },
          },
        },
        post: {
          tags: ["coffee"],
          summary: "新增或更新规格组",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/UpsertCoffeeSpecGroupRequest" }),
          },
          responses: {
            "200": { description: "保存成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeSpecGroupSummary" }) },
          },
        },
      },
      "/coffee/spec-groups/{specGroupId}": {
        delete: {
          tags: ["coffee"],
          summary: "删除规格组",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "specGroupId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": {
              description: "删除成功",
              content: jsonContent({
                type: "object",
                required: ["specGroupId", "deleted"],
                properties: {
                  specGroupId: { type: "string", pattern: "^[0-9]+$" },
                  deleted: { type: "boolean" },
                },
              }),
            },
          },
        },
      },
      "/coffee/products": {
        get: {
          tags: ["coffee"],
          summary: "商品列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "categoryId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "keyword", in: "query", schema: { type: "string" } },
            { name: "status", in: "query", schema: { $ref: "#/components/schemas/CoffeeProductStatus" } },
            ...pagedQueryParameters("支持 sortOrder、updatedAt、createdAt、soldCount、stockQuantity、basePrice"),
          ],
          responses: {
            "200": {
              description: "商品列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedCoffeeProductSummary" }),
            },
          },
        },
        post: {
          tags: ["coffee"],
          summary: "新增或更新商品",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/UpsertCoffeeProductRequest" }),
          },
          responses: {
            "200": { description: "保存成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeProductSummary" }) },
          },
        },
      },
      "/coffee/products/{productId}": {
        delete: {
          tags: ["coffee"],
          summary: "删除商品",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "productId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": {
              description: "删除成功",
              content: jsonContent({
                type: "object",
                required: ["productId", "deleted"],
                properties: {
                  productId: { type: "string", pattern: "^[0-9]+$" },
                  deleted: { type: "boolean" },
                },
              }),
            },
          },
        },
      },
      "/coffee/orders/preview": {
        post: {
          tags: ["coffee"],
          summary: "收银台计价预览",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/PreviewCoffeeOrderRequest" }),
          },
          responses: {
            "200": { description: "计价成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeOrderPricePreview" }) },
          },
        },
      },
      "/coffee/orders": {
        get: {
          tags: ["coffee"],
          summary: "订单列表",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "keyword", in: "query", schema: { type: "string" } },
            { name: "status", in: "query", schema: { $ref: "#/components/schemas/CoffeeOrderStatus" } },
            { name: "refundStatus", in: "query", schema: { $ref: "#/components/schemas/CoffeeOrderRefundStatus" } },
            { name: "fulfillmentType", in: "query", schema: { $ref: "#/components/schemas/CoffeeOrderFulfillmentType" } },
            ...pagedQueryParameters("支持 placedAt、updatedAt、pickupSequence、totalAmount"),
          ],
          responses: {
            "200": {
              description: "订单列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedCoffeeOrderSummary" }),
            },
          },
        },
        post: {
          tags: ["coffee"],
          summary: "创建订单并虚拟支付",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/CreateCoffeeOrderRequest" }),
          },
          responses: {
            "200": { description: "下单成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeOrderSummary" }) },
          },
        },
      },
      "/coffee/orders/queue": {
        get: {
          tags: ["coffee"],
          summary: "订单队列",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "keyword", in: "query", schema: { type: "string" } }],
          responses: {
            "200": { description: "订单队列", content: jsonContent({ $ref: "#/components/schemas/CoffeeQueueSummary" }) },
          },
        },
      },
      "/coffee/orders/status": {
        post: {
          tags: ["coffee"],
          summary: "更新订单流转状态",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/UpdateCoffeeOrderStatusRequest" }),
          },
          responses: {
            "200": { description: "状态更新成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeOrderSummary" }) },
          },
        },
      },
      "/coffee/orders/refund": {
        post: {
          tags: ["coffee"],
          summary: "订单虚拟退款",
          security: [{ bearerAuth: [] }],
          requestBody: {
            required: true,
            content: jsonContent({ $ref: "#/components/schemas/CreateCoffeeRefundRequest" }),
          },
          responses: {
            "200": { description: "退款成功", content: jsonContent({ $ref: "#/components/schemas/CoffeeOrderSummary" }) },
          },
        },
      },
      "/coffee/orders/{orderId}": {
        get: {
          tags: ["coffee"],
          summary: "订单详情",
          security: [{ bearerAuth: [] }],
          parameters: [{ name: "orderId", in: "path", required: true, schema: { type: "string", pattern: "^[0-9]+$" } }],
          responses: {
            "200": { description: "订单详情", content: jsonContent({ $ref: "#/components/schemas/CoffeeOrderSummary" }) },
          },
        },
      },
      "/coffee/status-logs": {
        get: {
          tags: ["coffee"],
          summary: "咖啡门店审计日志",
          security: [{ bearerAuth: [] }],
          parameters: [
            { name: "orderId", in: "query", schema: { type: "string", pattern: "^[0-9]+$" } },
            { name: "logType", in: "query", schema: { $ref: "#/components/schemas/CoffeeStatusLogType" } },
            ...pagedQueryParameters("支持 createdAt"),
          ],
          responses: {
            "200": {
              description: "状态日志列表",
              content: jsonContent({ $ref: "#/components/schemas/PagedCoffeeStatusLogSummary" }),
            },
          },
        },
      },
    },
  };
}
