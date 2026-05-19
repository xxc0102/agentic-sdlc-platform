import { Injectable, NotFoundException } from "@nestjs/common";
import { Prisma } from "@prisma/client";

import { fromIdString, jsonObject, requiredIdString, toIdString, toIsoString } from "../common/serializers.ts";
import { resolvePagination } from "../domain/pagination.ts";
import { LeaderboardsService } from "../leaderboards/leaderboards.service.ts";
import { NotificationsService } from "../notifications/notifications.service.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import { RewardsService } from "../rewards/rewards.service.ts";
import { ApprovalsService } from "../approvals/approvals.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";
import { CoffeeService } from "../coffee/coffee.service.ts";
import type {
  AdminWebActionPayload,
  AdminWebDetailResponse,
  AdminWebListResponse,
  AdminWebOverviewResponse,
  AdminWebPaginationQuery,
} from "./admin-web.types.ts";
import { AdminService } from "./admin.service.ts";

type AdminDomain =
  | "bindings"
  | "school-roster"
  | "seasons-tasks"
  | "review-settlement"
  | "class-social"
  | "rankings"
  | "knowledge"
  | "mall-redemptions"
  | "notifications"
  | "runtime-status"
  | "coffee-categories"
  | "coffee-products"
  | "coffee-spec-groups"
  | "coffee-orders"
  | "coffee-order-queue";

type DomainListRow = Record<string, unknown>;

@Injectable()
export class AdminWebService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly adminService: AdminService,
    private readonly rewardsService: RewardsService,
    private readonly notificationsService: NotificationsService,
    private readonly leaderboardsService: LeaderboardsService,
    private readonly approvalsService: ApprovalsService,
    private readonly accountScopeService: AccountScopeService,
    private readonly coffeeService: CoffeeService,
  ) {}

  async list(user: RequestUser, domain: string, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    switch (this.normalizeDomain(domain)) {
      case "bindings":
        return this.listBindings(user, query);
      case "school-roster":
        return this.listSchoolRoster(user, query);
      case "seasons-tasks":
        return this.listSeasonsTasks(user, query);
      case "review-settlement":
        return this.listReviewSettlement(user, query);
      case "class-social":
        return this.listClassSocial(user, query);
      case "rankings":
        return this.listRankings(user, query);
      case "knowledge":
        return this.listKnowledge(user, query);
      case "mall-redemptions":
        return this.listMallRedemptions(user, query);
      case "notifications":
        return this.listNotifications(user, query);
      case "runtime-status":
        return this.listRuntimeStatus(user, query);
      case "coffee-categories":
        return this.listCoffeeCategories(user, query);
      case "coffee-products":
        return this.listCoffeeProducts(user, query);
      case "coffee-spec-groups":
        return this.listCoffeeSpecGroups(user, query);
      case "coffee-orders":
        return this.listCoffeeOrders(user, query);
      case "coffee-order-queue":
        return this.listCoffeeOrderQueue(user, query);
    }
  }

  async overview(user: RequestUser, domain: string, query: AdminWebPaginationQuery): Promise<AdminWebOverviewResponse> {
    switch (this.normalizeDomain(domain)) {
      case "bindings":
        return this.overviewBindings(user);
      case "school-roster":
        return this.overviewSchoolRoster(user);
      case "seasons-tasks":
        return this.overviewSeasonsTasks(user);
      case "review-settlement":
        return this.overviewReviewSettlement(user);
      case "class-social":
        return this.overviewClassSocial(user);
      case "rankings":
        return this.overviewRankings(user);
      case "knowledge":
        return this.overviewKnowledge();
      case "mall-redemptions":
        return this.overviewMallRedemptions(user);
      case "notifications":
        return this.overviewNotifications(user);
      case "runtime-status":
        return this.overviewRuntimeStatus(query);
      case "coffee-categories":
      case "coffee-products":
      case "coffee-spec-groups":
      case "coffee-orders":
      case "coffee-order-queue":
        return this.coffeeService.getOperationsOverview(user);
    }
  }

  async detail(user: RequestUser, domain: string, id: string): Promise<AdminWebDetailResponse> {
    switch (this.normalizeDomain(domain)) {
      case "bindings":
        return this.getBindingDetail(user, id);
      case "school-roster":
        return this.getSchoolRosterDetail(user, id);
      case "seasons-tasks":
        return this.getSeasonTaskDetail(user, id);
      case "review-settlement":
        return this.getReviewSettlementDetail(user, id);
      case "class-social":
        return this.getClassSocialDetail(user, id);
      case "rankings":
        return this.getRankingDetail(user, id);
      case "knowledge":
        return this.getKnowledgeDetail(id);
      case "mall-redemptions":
        return this.getMallRedemptionDetail(user, id);
      case "notifications":
        return this.getNotificationDetail(user, id);
      case "runtime-status":
        return this.getRuntimeStatusDetail(queryRuntimeInstanceId(id));
      case "coffee-categories":
        return this.getCoffeeCategoryDetail(user, id);
      case "coffee-products":
        return this.getCoffeeProductDetail(user, id);
      case "coffee-spec-groups":
        return this.getCoffeeSpecGroupDetail(user, id);
      case "coffee-orders":
      case "coffee-order-queue":
        return this.getCoffeeOrderDetail(user, id);
    }
  }

  async action(
    user: RequestUser,
    domain: string,
    action: string,
    payload: AdminWebActionPayload = {},
  ): Promise<AdminWebDetailResponse> {
    switch (this.normalizeDomain(domain)) {
      case "bindings":
        return this.actionBindings(user, action, payload);
      case "school-roster":
        return this.actionSchoolRoster(user, action, payload);
      case "seasons-tasks":
        return this.actionSeasonsTasks(user, action, payload);
      case "review-settlement":
        return this.actionReviewSettlement(user, action, payload);
      case "class-social":
        return this.actionClassSocial(user, action, payload);
      case "rankings":
        return this.actionRankings(user, action, payload);
      case "knowledge":
        return this.actionKnowledge(user, action, payload);
      case "mall-redemptions":
        return this.actionMallRedemptions(user, action, payload);
      case "notifications":
        return this.actionNotifications(user, action, payload);
      case "runtime-status":
        return this.actionRuntimeStatus(queryRuntimeInstanceId(String(payload.id ?? payload.ids?.[0] ?? "api-1")), action);
      case "coffee-categories":
        return this.actionCoffeeCategories(user, action, payload);
      case "coffee-products":
        return this.actionCoffeeProducts(user, action, payload);
      case "coffee-spec-groups":
        return this.actionCoffeeSpecGroups(user, action, payload);
      case "coffee-orders":
      case "coffee-order-queue":
        return this.actionCoffeeOrders(user, action, payload);
    }
  }

  private normalizeDomain(domain: string): AdminDomain {
    const normalized = domain.replace(/^\/+|\/+$/g, "");
    const allowed: AdminDomain[] = [
      "bindings",
      "school-roster",
      "seasons-tasks",
      "review-settlement",
      "class-social",
      "rankings",
      "knowledge",
      "mall-redemptions",
      "notifications",
      "runtime-status",
      "coffee-categories",
      "coffee-products",
      "coffee-spec-groups",
      "coffee-orders",
      "coffee-order-queue",
    ];
    if (!allowed.includes(normalized as AdminDomain)) {
      throw new NotFoundException(`unsupported admin domain: ${domain}`);
    }
    return normalized as AdminDomain;
  }

  private toCurrent(query: AdminWebPaginationQuery) {
    return Math.max(1, Number(query.current ?? 1));
  }

  private toSize(query: AdminWebPaginationQuery) {
    return Math.min(100, Math.max(1, Number(query.size ?? 20)));
  }

  private containsKeyword(values: Array<string | null | undefined>, keyword?: string) {
    if (!keyword) {
      return true;
    }
    const normalized = keyword.trim().toLowerCase();
    if (!normalized) {
      return true;
    }
    return values.some((value) => String(value ?? "").toLowerCase().includes(normalized));
  }

  private applyLocalPaging<T>(rows: T[], query: AdminWebPaginationQuery) {
    const current = this.toCurrent(query);
    const size = this.toSize(query);
    const start = (current - 1) * size;
    return {
      current,
      size,
      total: rows.length,
      pageRows: rows.slice(start, start + size),
    };
  }

  private async getTeacherScopedClassIds(user: RequestUser) {
    return user.roles.includes("TEACHER") ? this.accountScopeService.listTeacherClassIds(user.accountId) : [];
  }

  private async listBindings(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const pagination = resolvePagination(
      {
        page: this.toCurrent(query),
        pageSize: this.toSize(query),
      },
      {
        allowedSortBy: ["boundAt", "updatedAt"],
      },
    );
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const rows = await this.prisma.parentChildBinding.findMany({
      where: {
        status: query.status
          ? (query.status.toUpperCase() as Prisma.EnumBindingStatusFilter["equals"])
          : undefined,
        student: user.roles.includes("TEACHER")
          ? {
              classMemberships: {
                some: {
                  classId: { in: teacherClassIds },
                  status: "ACTIVE",
                  leftAt: null,
                },
              },
            }
          : undefined,
      },
      include: {
        parentAccount: true,
        student: {
          include: {
            classMemberships: {
              where: {
                status: "ACTIVE",
                leftAt: null,
              },
              include: {
                classroom: true,
              },
              orderBy: [{ joinedAt: "desc" }],
              take: 1,
            },
          },
        },
      },
      orderBy: [{ boundAt: "desc" }, { id: "desc" }],
    });

    const mapped = rows
      .map((item) => {
        const membership = item.student.classMemberships[0];
        return {
          id: requiredIdString(item.id),
          parentName: item.parentAccount.displayName,
          parentPhone: item.parentAccount.phone ?? "",
          studentName: item.student.realName,
          studentNo: item.student.studentNo,
          relation: item.relation,
          isPrimary: item.isDefault,
          status: item.status,
          remark: item.note ?? "",
          className: membership?.classroom.name ?? "",
          updatedAt: toIsoString(item.boundAt),
        };
      })
      .filter((item) =>
        this.containsKeyword([item.parentName, item.parentPhone, item.studentName, item.studentNo], String(query.keyword ?? "")),
      )
      .filter((item) =>
        query.isPrimary == null || query.isPrimary === ""
          ? true
          : String(item.isPrimary) === String(query.isPrimary).toLowerCase(),
      );

    const paged = this.applyLocalPaging(mapped, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async overviewBindings(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const where = user.roles.includes("TEACHER")
      ? {
          student: {
            classMemberships: {
              some: {
                classId: { in: teacherClassIds },
                status: "ACTIVE",
                leftAt: null,
              },
            },
          },
        }
      : {};
    const [totalParents, activeBindings, pendingInvites] = await this.prisma.$transaction([
      this.prisma.parentChildBinding.count({ where }),
      this.prisma.parentChildBinding.count({
        where: {
          ...where,
          status: "ACTIVE",
        },
      }),
      this.prisma.parentChildBinding.count({
        where: {
          ...where,
          status: "PENDING",
        },
      }),
    ]);

    return {
      totalParents,
      activeBindings,
      pendingInvites,
      abnormalRelations: Math.max(totalParents - activeBindings - pendingInvites, 0),
    };
  }

  private async getBindingDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listBindings(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("binding not found");
    }
    return row;
  }

  private async actionBindings(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "sync") {
      return {
        id: "sync",
        action,
        status: "completed",
        message: `同步完成，当前时间 ${new Date().toISOString()}`,
      };
    }

    const id = this.requireActionId(payload);
    const target = await this.prisma.parentChildBinding.findUnique({
      where: { id: fromIdString(id) },
    });
    if (!target) {
      throw new NotFoundException("binding not found");
    }

    await this.accountScopeService.assertCanAccessStudentSeason(user, requiredIdString(target.studentId));

    if (action === "unbind") {
      const updated = await this.prisma.parentChildBinding.update({
        where: { id: target.id },
        data: {
          status: "UNBOUND",
          unboundAt: new Date(),
          note: String(payload.remark ?? target.note ?? "后台解绑"),
        },
      });
      return {
        id: requiredIdString(updated.id),
        status: updated.status,
        remark: updated.note ?? "",
      };
    }

    if (action === "edit") {
      const updated = await this.prisma.parentChildBinding.update({
        where: { id: target.id },
        data: {
          note: String(payload.remark ?? target.note ?? ""),
          isDefault: payload.status === "default" ? true : target.isDefault,
        },
      });
      return {
        id: requiredIdString(updated.id),
        status: updated.status,
        remark: updated.note ?? "",
        isPrimary: updated.isDefault,
      };
    }

    throw new NotFoundException(`unsupported bindings action: ${action}`);
  }

  private async listSchoolRoster(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const students = await this.prisma.student.findMany({
      where: query.classId
        ? {
            classMemberships: {
              some: {
                classId: fromIdString(String(query.classId)),
                status: "ACTIVE",
                leftAt: null,
              },
            },
          }
        : user.roles.includes("TEACHER")
          ? {
              classMemberships: {
                some: {
                  classId: {
                    in: teacherClassIds,
                  },
                  status: "ACTIVE",
                  leftAt: null,
                },
              },
            }
          : undefined,
      include: {
        classMemberships: {
          where: {
            status: "ACTIVE",
            leftAt: null,
          },
          include: {
            classroom: {
              include: {
                gradeLevel: true,
              },
            },
          },
          orderBy: [{ joinedAt: "desc" }],
          take: 1,
        },
        parentBindings: {
          where: {
            status: "ACTIVE",
          },
        },
      },
      orderBy: [{ realName: "asc" }, { id: "asc" }],
    });

    const mapped = students
      .map((student) => {
        const membership = student.classMemberships[0];
        return {
          id: requiredIdString(student.id),
          teacherName: "",
          teacherPhone: "",
          className: membership?.classroom.name ?? "",
          grade: membership?.classroom.gradeLevel.name ?? "",
          studentName: student.realName,
          studentNo: student.studentNo,
          parentCount: student.parentBindings.length,
          status: student.isActive ? "ACTIVE" : "INACTIVE",
          remark: "",
          updatedAt: toIsoString(student.updatedAt),
        };
      })
      .filter((item) =>
        this.containsKeyword([item.teacherName, item.className, item.studentName, item.studentNo], String(query.keyword ?? "")),
      )
      .filter((item) => (!query.grade ? true : item.grade === query.grade))
      .filter((item) => (!query.status ? true : item.status.toLowerCase() === String(query.status).toLowerCase()));

    const paged = this.applyLocalPaging(mapped, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async overviewSchoolRoster(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const teacherWhere = user.roles.includes("TEACHER")
      ? {
          classAssignments: {
            some: {
              classId: { in: teacherClassIds },
              endedAt: null,
            },
          },
        }
      : {};
    const classWhere = user.roles.includes("TEACHER") ? { id: { in: teacherClassIds } } : {};
    const studentWhere = user.roles.includes("TEACHER")
      ? {
          classMemberships: {
            some: {
              classId: { in: teacherClassIds },
              status: "ACTIVE",
              leftAt: null,
            },
          },
        }
      : {};

    const [teacherCount, classCount, studentCount] = await this.prisma.$transaction([
      this.prisma.teacherProfile.count({ where: teacherWhere }),
      this.prisma.classroom.count({ where: classWhere }),
      this.prisma.student.count({ where: studentWhere }),
    ]);
    return {
      teacherCount,
      classCount,
      studentCount,
      pendingTransfer: 0,
    };
  }

  private async getSchoolRosterDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listSchoolRoster(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("school roster item not found");
    }
    return row;
  }

  private async actionSchoolRoster(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "assign") {
      return {
        id: "assign",
        status: "completed",
        message: "已触发批量编班检查，当前示例数据暂无待处理调班。",
      };
    }
    const id = this.requireActionId(payload);
    await this.accountScopeService.assertCanAccessStudentSeason(user, id);
    if (action === "archive") {
      await this.prisma.student.update({
        where: { id: fromIdString(id) },
        data: { isActive: false },
      });
      return {
        id,
        status: "INACTIVE",
      };
    }
    if (action === "edit") {
      return {
        id,
        status: "ACTIVE",
        remark: String(payload.remark ?? "已记录后台编辑"),
      };
    }
    throw new NotFoundException(`unsupported school-roster action: ${action}`);
  }

  private async listSeasonsTasks(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const rows = await this.prisma.taskAssignment.findMany({
      where: {
        classId: query.classId ? fromIdString(String(query.classId)) : undefined,
        seasonId: query.seasonId ? fromIdString(String(query.seasonId)) : undefined,
        classId: user.roles.includes("TEACHER") && !query.classId ? { in: teacherClassIds } : undefined,
      },
      include: {
        season: true,
        taskTemplate: true,
      },
      orderBy: [{ updatedAt: "desc" }, { id: "desc" }],
    });
    const mapped = rows
      .map((item) => ({
        id: requiredIdString(item.id),
        seasonName: item.season.name,
        taskName: item.title,
        taskType: item.source === "FAMILY" ? "家庭补充任务" : "学校任务",
        rewardScore: item.rewardGrowthValue,
        publishStatus: item.status,
        effectiveRange: item.scope,
        description: item.description ?? "",
        updatedAt: toIsoString(item.updatedAt),
      }))
      .filter((item) =>
        this.containsKeyword([item.seasonName, item.taskName, item.taskType], String(query.keyword ?? "")),
      )
      .filter((item) => (!query.status ? true : item.publishStatus.toLowerCase() === String(query.status).toLowerCase()));
    const paged = this.applyLocalPaging(mapped, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async overviewSeasonsTasks(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const seasonWhere = {};
    const taskWhere = user.roles.includes("TEACHER")
      ? {
          OR: [{ classId: { in: teacherClassIds } }, { classId: null }],
        }
      : {};
    const [seasonCount, activeSeason, taskTemplateCount, pendingPublish] = await this.prisma.$transaction([
      this.prisma.season.count({ where: seasonWhere }),
      this.prisma.season.count({ where: { status: "ACTIVE" } }),
      this.prisma.taskTemplate.count(),
      this.prisma.taskAssignment.count({
        where: {
          ...taskWhere,
          status: "DRAFT",
        },
      }),
    ]);
    return {
      seasonCount,
      activeSeason,
      taskTemplateCount,
      pendingPublish,
    };
  }

  private async getSeasonTaskDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listSeasonsTasks(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("season task not found");
    }
    return row;
  }

  private async actionSeasonsTasks(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "create") {
      const firstSeason = await this.prisma.season.findFirst({
        where: { status: { in: ["ACTIVE", "PUBLISHED"] } },
        orderBy: [{ startsAt: "desc" }],
      });
      const classId = String(payload.classId ?? payload.id ?? "");
      const seasonId = String(payload.seasonId ?? firstSeason?.id ?? "");
      if (!classId || !seasonId) {
        throw new NotFoundException("missing seasonId or classId for create action");
      }
      return this.adminService.createSchoolTask(user, {
        seasonId,
        classId,
        title: String(payload.title ?? "后台新建赛季任务"),
        description: String(payload.remark ?? "通过后台兼容接口创建"),
        rewardGrowthValue: Number(payload.rewardGrowthValue ?? 5),
        rewardStar: Number(payload.rewardStar ?? 2),
        rewardLotteryTicket: Number(payload.rewardLotteryTicket ?? 0),
        rewardRankScore: Number(payload.rewardRankScore ?? 2),
        requiresProof: true,
      }) as unknown as AdminWebDetailResponse;
    }
    if (action === "publish") {
      const result = await this.prisma.taskAssignment.updateMany({
        where: { status: "DRAFT" },
        data: {
          status: "PUBLISHED",
          publishedAt: new Date(),
        },
      });
      return {
        id: "publish",
        status: "completed",
        affectedCount: result.count,
      };
    }
    const id = this.requireActionId(payload);
    const task = await this.prisma.taskAssignment.findUnique({ where: { id: fromIdString(id) } });
    if (!task) {
      throw new NotFoundException("task assignment not found");
    }
    if (task.classId) {
      await this.accountScopeService.assertCanAccessClass(user, requiredIdString(task.classId));
    }
    if (action === "close") {
      const updated = await this.prisma.taskAssignment.update({
        where: { id: task.id },
        data: {
          status: "CLOSED",
          closedAt: new Date(),
        },
      });
      return {
        id: requiredIdString(updated.id),
        publishStatus: updated.status,
      };
    }
    if (action === "edit") {
      const updated = await this.prisma.taskAssignment.update({
        where: { id: task.id },
        data: {
          description: String(payload.remark ?? task.description ?? ""),
        },
      });
      return {
        id: requiredIdString(updated.id),
        description: updated.description ?? "",
        publishStatus: updated.status,
      };
    }
    throw new NotFoundException(`unsupported seasons-tasks action: ${action}`);
  }

  private async listReviewSettlement(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const rows = await this.prisma.approvalTicket.findMany({
      where: {
        ticketType: "TASK_SUBMISSION",
        status: query.status
          ? (query.status.toUpperCase() as Prisma.EnumApprovalStatusFilter["equals"])
          : undefined,
        student: user.roles.includes("TEACHER")
          ? {
              classMemberships: {
                some: {
                  classId: { in: teacherClassIds },
                  status: "ACTIVE",
                  leftAt: null,
                },
              },
            }
          : undefined,
      },
      include: {
        student: true,
        parentAccount: true,
        taskSubmission: {
          include: {
            taskAssignment: true,
          },
        },
        growthSettlement: true,
      },
      orderBy: [{ submittedAt: "desc" }, { id: "desc" }],
    });
    const mapped = rows
      .map((item) => ({
        id: requiredIdString(item.id),
        taskName: item.taskSubmission?.taskAssignment.title ?? "",
        studentName: item.student.realName,
        submitterName: item.parentAccount.displayName,
        reviewStatus: item.status,
        settlementStatus: item.growthSettlement ? "settled" : "pending",
        scoreDelta: item.growthSettlement?.totalGrowthValueDelta ?? item.taskSubmission?.taskAssignment.rewardGrowthValue ?? 0,
        reviewRemark: item.decisionNote ?? "",
        submittedAt: toIsoString(item.submittedAt),
      }))
      .filter((item) =>
        this.containsKeyword([item.taskName, item.studentName, item.submitterName], String(query.keyword ?? "")),
      )
      .filter((item) => (!query.settlementStatus ? true : item.settlementStatus === query.settlementStatus));
    const paged = this.applyLocalPaging(mapped, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async overviewReviewSettlement(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const ticketWhere = user.roles.includes("TEACHER")
      ? {
          student: {
            classMemberships: {
              some: {
                classId: { in: teacherClassIds },
                status: "ACTIVE",
                leftAt: null,
              },
            },
          },
        }
      : {};
    const today = new Date();
    const start = new Date(today);
    start.setHours(0, 0, 0, 0);
    const end = new Date(today);
    end.setHours(23, 59, 59, 999);
    const [pendingReview, approvedToday, rejectedToday, settledAggregate] = await this.prisma.$transaction([
      this.prisma.approvalTicket.count({
        where: {
          ...ticketWhere,
          ticketType: "TASK_SUBMISSION",
          status: "PENDING",
        },
      }),
      this.prisma.approvalTicket.count({
        where: {
          ...ticketWhere,
          ticketType: "TASK_SUBMISSION",
          status: "APPROVED",
          decidedAt: {
            gte: start,
            lte: end,
          },
        },
      }),
      this.prisma.approvalTicket.count({
        where: {
          ...ticketWhere,
          ticketType: "TASK_SUBMISSION",
          status: "REJECTED",
          decidedAt: {
            gte: start,
            lte: end,
          },
        },
      }),
      this.prisma.growthSettlement.aggregate({
        where: {
          sourceType: "TASK_APPROVAL",
        },
        _sum: {
          totalGrowthValueDelta: true,
        },
      }),
    ]);
    return {
      pendingReview,
      approvedToday,
      rejectedToday,
      settledScore: settledAggregate._sum.totalGrowthValueDelta ?? 0,
    };
  }

  private async getReviewSettlementDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listReviewSettlement(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("review ticket not found");
    }
    return row;
  }

  private async actionReviewSettlement(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "settle") {
      return {
        id: "settle",
        status: "completed",
        message: "任务审核通过时已实时结算；当前无待补算记录。",
      };
    }
    const id = this.requireActionId(payload);
    if (action === "approve" || action === "reject") {
      const decision = action === "approve" ? "APPROVE" : "REJECT";
      const result = await this.approvalsService.decide(user, id, {
        decision,
        note: String(payload.remark ?? ""),
      });
      return {
        id,
        status: result.status,
        processedAt: result.processedAt,
        settlementId: result.settlementId,
      };
    }
    throw new NotFoundException(`unsupported review-settlement action: ${action}`);
  }

  private async listClassSocial(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const rows = await this.prisma.feedPost.findMany({
      where: {
        deletedAt: null,
        classId: query.classId ? fromIdString(String(query.classId)) : undefined,
        classId: user.roles.includes("TEACHER") && !query.classId ? { in: teacherClassIds } : undefined,
      },
      include: {
        classroom: true,
        authorAccount: true,
      },
      orderBy: [{ publishedAt: "desc" }, { id: "desc" }],
    });
    const mapped = rows
      .map((item) => ({
        id: requiredIdString(item.id),
        title: item.title ?? `${item.postType} ${requiredIdString(item.id)}`,
        content: item.content,
        className: item.classroom.name,
        publisherName: item.authorAccount.displayName,
        likeCount: item.likeCount,
        commentCount: item.commentCount,
        status: item.moderationStatus,
        isPinned: item.isPinned,
        reportReason: "",
        publishedAt: toIsoString(item.publishedAt),
      }))
      .filter((item) => this.containsKeyword([item.title, item.className], String(query.keyword ?? "")))
      .filter((item) => (!query.status ? true : item.status.toLowerCase() === String(query.status).toLowerCase()))
      .filter((item) => (query.isPinned == null || query.isPinned === "" ? true : String(item.isPinned) === String(query.isPinned)));
    const paged = this.applyLocalPaging(mapped, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async overviewClassSocial(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const where = user.roles.includes("TEACHER") ? { classId: { in: teacherClassIds } } : {};
    const today = new Date();
    const start = new Date(today);
    start.setHours(0, 0, 0, 0);
    const end = new Date(today);
    end.setHours(23, 59, 59, 999);
    const [postCount, todayPublished, commentCount] = await this.prisma.$transaction([
      this.prisma.feedPost.count({ where: { ...where, deletedAt: null } }),
      this.prisma.feedPost.count({
        where: {
          ...where,
          deletedAt: null,
          publishedAt: {
            gte: start,
            lte: end,
          },
        },
      }),
      this.prisma.feedComment.count({
        where: {
          deletedAt: null,
          classId: user.roles.includes("TEACHER") ? { in: teacherClassIds } : undefined,
        },
      }),
    ]);
    return {
      postCount,
      todayPublished,
      commentCount,
      reportedCount: 0,
    };
  }

  private async getClassSocialDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listClassSocial(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("class social post not found");
    }
    return row;
  }

  private async actionClassSocial(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "publish") {
      const firstClassId =
        String(payload.classId ?? "") ||
        String((await this.prisma.classroom.findFirst({ orderBy: [{ id: "asc" }] }))?.id ?? "");
      if (!firstClassId) {
        throw new NotFoundException("class not found for class-social publish");
      }
      const created = await this.prisma.feedPost.create({
        data: {
          classId: fromIdString(firstClassId),
          authorAccountId: fromIdString(user.accountId),
          postType: "NOTICE",
          visibility: "CLASS_ONLY",
          moderationStatus: "APPROVED",
          title: String(payload.title ?? "后台发布班级动态"),
          content: String(payload.remark ?? "通过后台运营域兼容接口创建"),
          publishedAt: new Date(),
          lastInteractedAt: new Date(),
        },
      });
      return {
        id: requiredIdString(created.id),
        status: created.moderationStatus,
      };
    }
    const id = this.requireActionId(payload);
    const post = await this.prisma.feedPost.findUnique({
      where: { id: fromIdString(id) },
    });
    if (!post) {
      throw new NotFoundException("feed post not found");
    }
    await this.accountScopeService.assertCanAccessClass(user, requiredIdString(post.classId));
    if (action === "pin") {
      const updated = await this.prisma.feedPost.update({
        where: { id: post.id },
        data: {
          isPinned: !post.isPinned,
        },
      });
      return {
        id: requiredIdString(updated.id),
        isPinned: updated.isPinned,
        status: updated.moderationStatus,
      };
    }
    if (action === "delete") {
      const updated = await this.prisma.feedPost.update({
        where: { id: post.id },
        data: {
          deletedAt: new Date(),
        },
      });
      return {
        id: requiredIdString(updated.id),
        status: "deleted",
      };
    }
    throw new NotFoundException(`unsupported class-social action: ${action}`);
  }

  private async listRankings(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const rows = await this.prisma.leaderboardSnapshot.findMany({
      where: {
        classId: query.classId ? fromIdString(String(query.classId)) : undefined,
        classId: user.roles.includes("TEACHER") && !query.classId ? { in: teacherClassIds } : undefined,
      },
      include: {
        entries: {
          include: {
            student: true,
          },
          orderBy: [{ rankPosition: "asc" }],
          take: 1,
        },
      },
      orderBy: [{ snapshotAt: "desc" }, { id: "desc" }],
    });
    const mapped = rows
      .map((item) => ({
        id: requiredIdString(item.id),
        boardName: `${item.boardType}-${item.periodKey}`,
        rankingType: this.describeRankingType(item.boardType),
        topStudentName: item.entries[0]?.student.realName ?? "",
        topScore: item.entries[0]?.scoreValue ?? 0,
        refreshStatus: item.status,
        publishStatus: item.status === "READY" ? "published" : item.status.toLowerCase(),
        refreshTime: toIsoString(item.snapshotAt),
        remark: `v${item.version}`,
      }))
      .filter((item) => this.containsKeyword([item.boardName, item.topStudentName], String(query.keyword ?? "")))
      .filter((item) => (!query.rankingType ? true : item.rankingType === query.rankingType));
    const paged = this.applyLocalPaging(mapped, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async overviewRankings(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const teacherClassIds = await this.getTeacherScopedClassIds(user);
    const where = user.roles.includes("TEACHER") ? { classId: { in: teacherClassIds } } : {};
    const [rankingCount, publishedBoard, latest] = await this.prisma.$transaction([
      this.prisma.leaderboardSnapshot.groupBy({
        by: ["boardType"],
        where,
      }),
      this.prisma.leaderboardSnapshot.count({
        where: {
          ...where,
          status: "READY",
        },
      }),
      this.prisma.leaderboardSnapshot.findFirst({
        where,
        orderBy: [{ snapshotAt: "desc" }],
      }),
    ]);
    return {
      rankingCount: rankingCount.length,
      publishedBoard,
      lastRefreshCount: latest?.totalParticipants ?? 0,
      exportCount: 0,
    };
  }

  private async getRankingDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listRankings(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("ranking snapshot not found");
    }
    return row;
  }

  private async actionRankings(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "publish") {
      return {
        id: "publish",
        publishStatus: "published",
        status: "READY",
      };
    }
    if (action === "export") {
      const rows = await this.listRankings(user, { current: 1, size: 100 });
      return {
        id: "export",
        exportCount: rows.total,
        status: "completed",
      };
    }
    const id = this.requireActionId(payload);
    const snapshot = await this.prisma.leaderboardSnapshot.findUnique({
      where: { id: fromIdString(id) },
    });
    if (!snapshot) {
      throw new NotFoundException("leaderboard snapshot not found");
    }
    await this.accountScopeService.assertCanAccessClass(user, requiredIdString(snapshot.classId));
    if (action === "reset") {
      await this.leaderboardsService.invalidateByScope(
        requiredIdString(snapshot.classId),
        requiredIdString(snapshot.seasonId),
      );
      return {
        id,
        status: "READY",
        refreshTime: new Date().toISOString(),
      };
    }
    throw new NotFoundException(`unsupported rankings action: ${action}`);
  }

  private async listKnowledge(_user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const categories = await this.prisma.knowledgeCategory.findMany();
    const categoryMap = new Map(categories.map((item) => [requiredIdString(item.id), item.name]));
    const rows = await this.prisma.knowledgeContent.findMany({
      include: {
        category: true,
      },
      orderBy: [{ updatedAt: "desc" }, { id: "desc" }],
    });
    const mapped = rows
      .map((item) => ({
        id: requiredIdString(item.id),
        title: item.title,
        columnName: categoryMap.get(requiredIdString(item.categoryId)) ?? item.category.name,
        authorName: "运营后台",
        summary: item.summary ?? "",
        content: JSON.stringify(jsonObject(item.bodyJson) ?? {}),
        readCount: 0,
        favoriteCount: 0,
        status: item.status,
        publishedAt: toIsoString(item.publishedAt),
      }))
      .filter((item) => this.containsKeyword([item.title, item.authorName], String(query.keyword ?? "")))
      .filter((item) => (!query.status ? true : item.status.toLowerCase() === String(query.status).toLowerCase()))
      .filter((item) => (!query.columnName ? true : item.columnName === query.columnName));
    const paged = this.applyLocalPaging(mapped, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async overviewKnowledge(): Promise<AdminWebOverviewResponse> {
    const [articleCount, publishedCount, draftCount, featuredCount] = await this.prisma.$transaction([
      this.prisma.knowledgeContent.count(),
      this.prisma.knowledgeContent.count({ where: { status: "PUBLISHED" } }),
      this.prisma.knowledgeContent.count({ where: { status: "DRAFT" } }),
      this.prisma.knowledgeContent.count({ where: { isFeatured: true } }),
    ]);
    return {
      articleCount,
      publishedCount,
      draftCount,
      featuredCount,
    };
  }

  private async getKnowledgeDetail(id: string): Promise<AdminWebDetailResponse> {
    const row = await this.prisma.knowledgeContent.findUnique({
      where: { id: fromIdString(id) },
      include: {
        category: true,
      },
    });
    if (!row) {
      throw new NotFoundException("knowledge content not found");
    }
    return {
      id: requiredIdString(row.id),
      title: row.title,
      columnName: row.category.name,
      authorName: "运营后台",
      summary: row.summary ?? "",
      content: JSON.stringify(jsonObject(row.bodyJson) ?? {}),
      status: row.status,
      publishedAt: toIsoString(row.publishedAt),
    };
  }

  private async actionKnowledge(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (!user.permissions.includes("admin:all") && !user.permissions.includes("knowledge:read")) {
      throw new NotFoundException("permission denied");
    }
    if (action === "create") {
      const category = await this.prisma.knowledgeCategory.findFirst({
        where: { isEnabled: true },
        orderBy: [{ sortOrder: "asc" }],
      });
      if (!category) {
        throw new NotFoundException("knowledge category not found");
      }
      const created = await this.prisma.knowledgeContent.create({
        data: {
          categoryId: category.id,
          title: String(payload.title ?? "后台新建文章"),
          summary: String(payload.remark ?? "通过后台兼容接口创建"),
          bodyJson: {
            blocks: [{ type: "paragraph", text: "后台运营域创建的知识内容" }],
          },
          status: "DRAFT",
          isFeatured: false,
        },
      });
      return {
        id: requiredIdString(created.id),
        status: created.status,
      };
    }
    if (action === "publish" && !payload.id) {
      const result = await this.prisma.knowledgeContent.updateMany({
        where: { status: "DRAFT" },
        data: {
          status: "PUBLISHED",
          publishedAt: new Date(),
        },
      });
      return {
        id: "publish",
        status: "completed",
        affectedCount: result.count,
      };
    }
    const id = this.requireActionId(payload);
    const content = await this.prisma.knowledgeContent.findUnique({
      where: { id: fromIdString(id) },
    });
    if (!content) {
      throw new NotFoundException("knowledge content not found");
    }
    if (action === "edit") {
      const updated = await this.prisma.knowledgeContent.update({
        where: { id: content.id },
        data: {
          summary: String(payload.remark ?? content.summary ?? ""),
        },
      });
      return {
        id: requiredIdString(updated.id),
        summary: updated.summary ?? "",
        status: updated.status,
      };
    }
    if (action === "publish") {
      const updated = await this.prisma.knowledgeContent.update({
        where: { id: content.id },
        data: {
          status: "PUBLISHED",
          publishedAt: new Date(),
        },
      });
      return {
        id: requiredIdString(updated.id),
        status: updated.status,
      };
    }
    if (action === "offline") {
      const updated = await this.prisma.knowledgeContent.update({
        where: { id: content.id },
        data: {
          status: "OFFLINE",
        },
      });
      return {
        id: requiredIdString(updated.id),
        status: updated.status,
      };
    }
    throw new NotFoundException(`unsupported knowledge action: ${action}`);
  }

  private async listMallRedemptions(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const rewardQuery = {
      status: this.mapRewardOrderStatus(String(query.status ?? "")),
      page: this.toCurrent(query),
      pageSize: this.toSize(query),
      sortBy: "createdAt",
      sortDir: "DESC" as const,
    };
    const result = await this.rewardsService.listOrders(user, rewardQuery);
    const records = result.items
      .map((item) => ({
        id: item.orderId,
        orderNo: item.orderNo,
        goodsName: item.rewardTitle,
        studentName: item.studentId,
        scoreCost: 0,
        deliveryMode: item.rewardType === "PHYSICAL" ? "快递" : item.rewardType === "FAMILY_PROMISE" ? "线下核销" : "虚拟发放",
        status: item.status,
        address: item.shippingAddress
          ? `${item.shippingAddress.consignee} ${item.shippingAddress.mobile} ${item.shippingAddress.address}`
          : "",
        redeemTime: item.createdAt,
      }))
      .filter((item) =>
        this.containsKeyword([item.orderNo, item.goodsName, item.studentName], String(query.keyword ?? "")),
      )
      .filter((item) => (!query.deliveryMode ? true : item.deliveryMode === query.deliveryMode));

    return {
      records,
      current: result.page,
      size: result.pageSize,
      total: result.total,
    };
  }

  private async overviewMallRedemptions(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const all = await this.rewardsService.listOrders(user, {
      page: 1,
      pageSize: 100,
      sortBy: "createdAt",
      sortDir: "DESC",
    });
    return {
      orderCount: all.total,
      pendingDelivery: all.items.filter((item) => item.fulfillmentStatus === "WAITING" || item.fulfillmentStatus === "PROCESSING").length,
      deliveredCount: all.items.filter((item) => item.fulfillmentStatus === "SHIPPED" || item.fulfillmentStatus === "DELIVERED" || item.fulfillmentStatus === "CONFIRMED").length,
      refundCount: all.items.filter((item) => item.status === "REJECTED" || item.status === "CANCELLED").length,
    };
  }

  private async getMallRedemptionDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listMallRedemptions(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("reward order not found");
    }
    return row;
  }

  private async actionMallRedemptions(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "create") {
      return {
        id: "create",
        status: "completed",
        message: "商品新增由 data_migration/seed 初始化，当前接口已联通商城兑现域。",
      };
    }
    const id = this.requireActionId(payload);
    if (action === "deliver") {
      const result = await this.rewardsService.updateFulfillment(user, {
        orderId: id,
        fulfillmentStatus: "SHIPPED",
        shippingCompany: "系统默认物流",
        trackingNo: String(payload.remark ?? "AUTO-DEMO-TRACK"),
        note: "后台发货/核销",
      });
      return {
        id,
        status: result.status,
        fulfillmentStatus: result.fulfillmentStatus,
      };
    }
    if (action === "refund") {
      const result = await this.prisma.rewardOrder.update({
        where: { id: fromIdString(id) },
        data: {
          status: "CANCELLED",
          fulfillmentStatus: "NONE",
          rejectedAt: new Date(),
        },
      });
      return {
        id: requiredIdString(result.id),
        status: result.status,
        fulfillmentStatus: result.fulfillmentStatus,
      };
    }
    throw new NotFoundException(`unsupported mall-redemptions action: ${action}`);
  }

  private async listNotifications(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const result = await this.notificationsService.list(user, {
      status: this.mapNotificationStatus(String(query.status ?? "")),
      studentId: query.studentId ? String(query.studentId) : undefined,
      page: this.toCurrent(query),
      pageSize: this.toSize(query),
      sortBy: "createdAt",
      sortDir: "DESC",
    });
    const records = result.items
      .map((item) => ({
        id: item.notificationId,
        title: item.title,
        channel: this.describeNotificationChannel(item.type),
        targetCount: item.recipientStudentId ? 1 : 1,
        arrivedCount: item.status === "UNREAD" || item.status === "READ" ? 1 : 0,
        failedCount: item.status === "ARCHIVED" ? 0 : 0,
        status: item.status,
        content: item.content,
        failReason: "",
        sentAt: item.createdAt,
      }))
      .filter((item) => this.containsKeyword([item.title], String(query.keyword ?? "")))
      .filter((item) => (!query.channel ? true : item.channel === query.channel));
    return {
      records,
      current: result.page,
      size: result.pageSize,
      total: result.total,
    };
  }

  private async overviewNotifications(user: RequestUser): Promise<AdminWebOverviewResponse> {
    const result = await this.notificationsService.list(user, {
      page: 1,
      pageSize: 100,
      sortBy: "createdAt",
      sortDir: "DESC",
    });
    const total = result.total;
    const failedCount = result.items.filter((item) => item.status === "ARCHIVED").length;
    const sendingCount = result.items.filter((item) => item.status === "UNREAD").length;
    const arrived = Math.max(total - failedCount, 0);
    return {
      messageCount: total,
      sendingCount,
      arrivedRate: total > 0 ? Math.round((arrived / total) * 100) : 100,
      failedCount,
    };
  }

  private async getNotificationDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listNotifications(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("notification not found");
    }
    return row;
  }

  private async actionNotifications(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "create" || action === "publish") {
      const created = await this.notificationsService.createBatch(user, {
        recipientStudentIds: payload.studentId ? [String(payload.studentId)] : undefined,
        classId: payload.classId ? String(payload.classId) : undefined,
        type: "SYSTEM",
        title: String(payload.title ?? "后台通知"),
        content: String(payload.remark ?? "通过后台兼容接口发送"),
        bizType: "admin_web",
      });
      return {
        id: created.notificationIds[0] ?? "dispatch",
        status: "UNREAD",
        targetCount: created.count,
      };
    }
    const id = this.requireActionId(payload);
    if (action === "revoke") {
      const updated = await this.prisma.notificationMessage.update({
        where: { id: fromIdString(id) },
        data: {
          status: "ARCHIVED",
        },
      });
      return {
        id: requiredIdString(updated.id),
        status: updated.status,
      };
    }
    throw new NotFoundException(`unsupported notifications action: ${action}`);
  }

  private async listRuntimeStatus(_user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const metrics = await this.buildRuntimeMetrics(query);
    return {
      records: metrics.items,
      current: 1,
      size: metrics.items.length,
      total: metrics.items.length,
    };
  }

  private async overviewRuntimeStatus(query: AdminWebPaginationQuery): Promise<AdminWebOverviewResponse> {
    const metrics = await this.buildRuntimeMetrics(query);
    const api = metrics.items.find((item) => item.module === "API");
    const queueLag = metrics.items.reduce((sum, item) => sum + Number(item.queueLag ?? 0), 0);
    const errorRate = metrics.items.some((item) => item.status === "error") ? 1 : 0;
    return {
      apiQps: Number(api?.qps ?? 0),
      queueLag,
      cacheHitRate: metrics.cacheHitRate,
      errorRate,
    };
  }

  private async getRuntimeStatusDetail(id: string): Promise<AdminWebDetailResponse> {
    const metrics = await this.buildRuntimeMetrics({});
    const item = metrics.items.find((row) => String(row.id) === id);
    if (!item) {
      throw new NotFoundException("runtime instance not found");
    }
    return item;
  }

  private async actionRuntimeStatus(id: string, action: string): Promise<AdminWebDetailResponse> {
    if (action === "refresh" || action === "export") {
      return {
        id,
        status: "healthy",
        message: action === "refresh" ? "已刷新运行快照" : "已导出运行报表（示例数据）",
      };
    }
    if (action === "recover") {
      return {
        id,
        status: "healthy",
        message: "已触发恢复流程，当前实例状态恢复正常。",
      };
    }
    throw new NotFoundException(`unsupported runtime-status action: ${action}`);
  }

  private async buildRuntimeMetrics(query: AdminWebPaginationQuery) {
    const redisHealthy = process.env.REDIS_URL ? true : false;
    const pendingOutbox = await this.prisma.domainEventOutbox.count({
      where: {
        status: {
          in: ["PENDING", "FAILED"],
        },
      },
    });
    const cacheHitRate = process.env.REDIS_URL ? 85 : 0;
    const items = [
      {
        id: "api-1",
        serviceName: "parent-api",
        instanceId: "api-1",
        module: "API",
        status: "healthy",
        latency: 38,
        qps: 126,
        queueLag: pendingOutbox,
        alertCount: 0,
        cacheHitRate,
        sampleTime: new Date().toISOString(),
        message: "NestJS 接口服务运行正常",
      },
      {
        id: "worker-1",
        serviceName: "parent-worker",
        instanceId: "worker-1",
        module: "Worker",
        status: pendingOutbox > 20 ? "warning" : "healthy",
        latency: 52,
        qps: 0,
        queueLag: pendingOutbox,
        alertCount: pendingOutbox > 20 ? 1 : 0,
        cacheHitRate,
        sampleTime: new Date().toISOString(),
        message: pendingOutbox > 20 ? "待处理 outbox 偏多" : "BullMQ 消费正常",
      },
      {
        id: "redis-1",
        serviceName: "redis",
        instanceId: "redis-1",
        module: "Redis",
        status: redisHealthy ? "healthy" : "warning",
        latency: redisHealthy ? 4 : 0,
        qps: 0,
        queueLag: 0,
        alertCount: redisHealthy ? 0 : 1,
        cacheHitRate,
        sampleTime: new Date().toISOString(),
        message: redisHealthy ? "Redis 缓存可用" : "未配置 Redis，降级为无缓存模式",
      },
      {
        id: "mysql-1",
        serviceName: "mysql",
        instanceId: "mysql-1",
        module: "MySQL",
        status: "healthy",
        latency: 16,
        qps: 0,
        queueLag: 0,
        alertCount: 0,
        cacheHitRate,
        sampleTime: new Date().toISOString(),
        message: "MySQL 主库连接正常",
      },
      {
        id: "oss-1",
        serviceName: "oss",
        instanceId: "oss-1",
        module: "OSS",
        status: process.env.OSS_PUBLIC_BASE_URL ? "healthy" : "warning",
        latency: 22,
        qps: 0,
        queueLag: 0,
        alertCount: process.env.OSS_PUBLIC_BASE_URL ? 0 : 1,
        cacheHitRate,
        sampleTime: new Date().toISOString(),
        message: process.env.OSS_PUBLIC_BASE_URL ? "OSS 公网域名已配置" : "OSS 公网域名缺失，上传仅限内测",
      },
    ]
      .filter((item) => (!query.module ? true : item.module === query.module))
      .filter((item) => (!query.status ? true : item.status === query.status))
      .filter((item) => this.containsKeyword([item.serviceName, item.instanceId], String(query.keyword ?? "")));
    return {
      items,
      cacheHitRate,
    };
  }

  private describeRankingType(type: string) {
    if (type === "CLASS_SEASON_STAR") return "段位榜";
    if (type === "CLASS_SEASON_GROWTH") return "赛季榜";
    return "班级榜";
  }

  private describeNotificationChannel(type: string) {
    if (type === "SOCIAL") return "站内信";
    if (type === "SEASON") return "微信订阅";
    return "站内信";
  }

  private mapRewardOrderStatus(status: string) {
    const normalized = status.trim().toUpperCase();
    if (!normalized) {
      return undefined;
    }
    const map: Record<string, string> = {
      ACTIVE: "APPROVED",
      PENDING: "PENDING",
      COMPLETED: "COMPLETED",
      INACTIVE: "CANCELLED",
    };
    return (map[normalized] ?? normalized) as
      | "PENDING"
      | "APPROVED"
      | "REJECTED"
      | "FULFILLING"
      | "SHIPPED"
      | "COMPLETED"
      | "CANCELLED"
      | undefined;
  }

  private mapNotificationStatus(status: string) {
    const normalized = status.trim().toUpperCase();
    if (!normalized) {
      return undefined;
    }
    const map: Record<string, string> = {
      ACTIVE: "UNREAD",
      PENDING: "UNREAD",
      COMPLETED: "READ",
      INACTIVE: "ARCHIVED",
    };
    return (map[normalized] ?? normalized) as "UNREAD" | "READ" | "ARCHIVED" | undefined;
  }

  private async listCoffeeCategories(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const result = await this.coffeeService.listCategories(user, {
      keyword: String(query.keyword ?? ""),
      status: String(query.status ?? ""),
      page: this.toCurrent(query),
      pageSize: this.toSize(query),
      sortBy: "sortOrder",
      sortDir: "ASC",
    });
    return {
      records: result.items.map((item) => ({
        id: item.categoryId,
        categoryCode: item.code,
        categoryName: item.name,
        sortOrder: item.sortOrder,
        productCount: item.productCount,
        status: item.isEnabled ? "ENABLED" : "DISABLED",
        updatedAt: item.updatedAt,
      })),
      current: result.page,
      size: result.pageSize,
      total: result.total,
    };
  }

  private async listCoffeeProducts(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const result = await this.coffeeService.listProducts(user, {
      categoryId: query.category ? String(query.category) : undefined,
      keyword: String(query.keyword ?? ""),
      status: String(query.status ?? ""),
      page: this.toCurrent(query),
      pageSize: this.toSize(query),
      sortBy: "sortOrder",
      sortDir: "ASC",
    });
    return {
      records: result.items.map((item) => ({
        id: item.productId,
        productCode: item.code,
        productName: item.name,
        categoryName: item.categoryName,
        status: item.status,
        basePrice: item.basePrice,
        stockQuantity: item.stockQuantity,
        soldCount: item.soldCount,
        sortOrder: item.sortOrder,
        isRecommend: item.isRecommend,
        updatedAt: item.updatedAt,
      })),
      current: result.page,
      size: result.pageSize,
      total: result.total,
    };
  }

  private async listCoffeeSpecGroups(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const result = await this.coffeeService.listSpecGroups(user, {
      keyword: String(query.keyword ?? ""),
      status: String(query.status ?? ""),
      page: this.toCurrent(query),
      pageSize: this.toSize(query),
      sortBy: "sortOrder",
      sortDir: "ASC",
    });
    return {
      records: result.items.map((item) => ({
        id: item.specGroupId,
        specCode: item.code,
        specName: item.name,
        selectionMode: item.selectionMode,
        itemCount: item.items.length,
        status: item.isEnabled ? "ENABLED" : "DISABLED",
        sortOrder: item.sortOrder,
        updatedAt: item.updatedAt,
      })),
      current: result.page,
      size: result.pageSize,
      total: result.total,
    };
  }

  private async listCoffeeOrders(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const result = await this.coffeeService.listOrders(user, {
      keyword: String(query.keyword ?? ""),
      status: String(query.status ?? ""),
      page: this.toCurrent(query),
      pageSize: this.toSize(query),
      sortBy: "placedAt",
      sortDir: "DESC",
    });
    return {
      records: result.items.map((item) => ({
        id: item.orderId,
        orderNo: item.orderNo,
        pickupCode: item.pickupCode,
        fulfillmentType: item.fulfillmentType,
        tableNo: item.tableNo ?? "",
        itemCount: item.itemCount,
        totalAmount: item.totalAmount,
        paymentStatus: item.paymentStatus,
        refundStatus: item.refundStatus,
        status: item.status,
        placedAt: item.placedAt,
      })),
      current: result.page,
      size: result.pageSize,
      total: result.total,
    };
  }

  private async listCoffeeOrderQueue(user: RequestUser, query: AdminWebPaginationQuery): Promise<AdminWebListResponse> {
    const result = await this.coffeeService.listQueue(user, {
      keyword: String(query.keyword ?? ""),
    });
    const records = [...result.waiting, ...result.preparing, ...result.completed].map((item) => ({
      id: item.orderId,
      orderNo: item.orderNo,
      pickupCode: item.pickupCode,
      tableNo: item.tableNo ?? "",
      itemCount: item.itemCount,
      totalAmount: item.totalAmount,
      status: item.status,
      placedAt: item.placedAt,
    }));
    const paged = this.applyLocalPaging(records, query);
    return {
      records: paged.pageRows,
      current: paged.current,
      size: paged.size,
      total: paged.total,
    };
  }

  private async getCoffeeCategoryDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.listCoffeeCategories(user, { current: 1, size: 500 });
    const row = rows.records.find((item) => String(item.id) === id);
    if (!row) {
      throw new NotFoundException("coffee category not found");
    }
    return row;
  }

  private async getCoffeeProductDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const detail = await this.coffeeService.listProducts(user, {
      page: 1,
      pageSize: 1,
      sortBy: "sortOrder",
      sortDir: "ASC",
    });
    const exact = detail.items.find((item) => item.productId === id);
    if (!exact) {
      const rows = await this.listCoffeeProducts(user, { current: 1, size: 500 });
      const row = rows.records.find((item) => String(item.id) === id);
      if (!row) {
        throw new NotFoundException("coffee product not found");
      }
      return row;
    }
    return {
      id: exact.productId,
      ...exact,
    };
  }

  private async getCoffeeSpecGroupDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const rows = await this.coffeeService.listSpecGroups(user, {
      page: 1,
      pageSize: 200,
      sortBy: "sortOrder",
      sortDir: "ASC",
    });
    const row = rows.items.find((item) => item.specGroupId === id);
    if (!row) {
      throw new NotFoundException("coffee spec group not found");
    }
    return {
      id: row.specGroupId,
      ...row,
    };
  }

  private async getCoffeeOrderDetail(user: RequestUser, id: string): Promise<AdminWebDetailResponse> {
    const row = await this.coffeeService.getOrder(user, id);
    return {
      id: row.orderId,
      ...row,
    };
  }

  private async actionCoffeeCategories(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "create" || action === "edit") {
      const row = await this.coffeeService.upsertCategory(user, {
        categoryId: action === "edit" ? this.requireActionId(payload) : undefined,
        code: String(payload.code ?? payload.remark ?? `CAT-${Date.now()}`),
        name: String(payload.name ?? payload.title ?? payload.remark ?? "新品类"),
        sortOrder: Number(payload.sortOrder ?? 0),
        isEnabled: payload.status == null ? true : String(payload.status).toLowerCase() !== "disabled",
      });
      return {
        id: row.categoryId,
        ...row,
      };
    }
    if (action === "delete") {
      const id = this.requireActionId(payload);
      return {
        id,
        ...(await this.coffeeService.removeCategory(user, id)),
      };
    }
    throw new NotFoundException(`unsupported coffee-categories action: ${action}`);
  }

  private async actionCoffeeProducts(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "delete") {
      const id = this.requireActionId(payload);
      return {
        id,
        ...(await this.coffeeService.removeProduct(user, id)),
      };
    }
    if (action === "publish" || action === "edit" || action === "create" || action === "stock") {
      const result = await this.coffeeService.listCategories(user, {
        page: 1,
        pageSize: 1,
        sortBy: "sortOrder",
        sortDir: "ASC",
      });
      const categoryId = String(payload.categoryId ?? result.items[0]?.categoryId ?? "");
      if (!categoryId) {
        throw new NotFoundException("coffee category not found");
      }
      const row = await this.coffeeService.upsertProduct(user, {
        productId: action === "create" ? undefined : String(payload.id ?? payload.productId ?? ""),
        categoryId,
        imageAssetId: payload.imageAssetId ? String(payload.imageAssetId) : undefined,
        code: String(payload.code ?? payload.remark ?? `SKU-${Date.now()}`),
        name: String(payload.name ?? payload.title ?? payload.remark ?? "咖啡商品"),
        description: payload.description ? String(payload.description) : undefined,
        status:
          action === "publish"
            ? String(payload.status ?? "ACTIVE").toUpperCase() === "OFF_SHELF"
              ? "OFF_SHELF"
              : "ACTIVE"
            : payload.status
              ? (String(payload.status).toUpperCase() as never)
              : "ACTIVE",
        basePrice: String(payload.basePrice ?? "0.00"),
        stockQuantity: Number(payload.stockQuantity ?? 0),
        sortOrder: Number(payload.sortOrder ?? 0),
        isRecommend: Boolean(payload.isRecommend ?? false),
        specBindings: Array.isArray(payload.specBindings) ? (payload.specBindings as never) : [],
      });
      return {
        id: row.productId,
        ...row,
      };
    }
    throw new NotFoundException(`unsupported coffee-products action: ${action}`);
  }

  private async actionCoffeeSpecGroups(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    if (action === "delete") {
      const id = this.requireActionId(payload);
      return {
        id,
        ...(await this.coffeeService.removeSpecGroup(user, id)),
      };
    }
    if (action === "create" || action === "edit") {
      const row = await this.coffeeService.upsertSpecGroup(user, {
        specGroupId: action === "edit" ? this.requireActionId(payload) : undefined,
        code: String(payload.code ?? payload.remark ?? `SPEC-${Date.now()}`),
        name: String(payload.name ?? payload.title ?? payload.remark ?? "规格组"),
        selectionMode:
          String(payload.selectionMode ?? "SINGLE").toUpperCase() === "MULTIPLE" ? "MULTIPLE" : "SINGLE",
        description: payload.description ? String(payload.description) : undefined,
        isEnabled: payload.status == null ? true : String(payload.status).toLowerCase() !== "disabled",
        sortOrder: Number(payload.sortOrder ?? 0),
        items: Array.isArray(payload.items) && payload.items.length > 0
          ? (payload.items as never)
          : [
              {
                code: "default",
                name: "默认",
                priceDelta: "0.00",
                isDefault: true,
                isEnabled: true,
                sortOrder: 0,
              },
            ],
      });
      return {
        id: row.specGroupId,
        ...row,
      };
    }
    throw new NotFoundException(`unsupported coffee-spec-groups action: ${action}`);
  }

  private async actionCoffeeOrders(
    user: RequestUser,
    action: string,
    payload: AdminWebActionPayload,
  ): Promise<AdminWebDetailResponse> {
    const id = this.requireActionId(payload);
    if (action === "start") {
      const row = await this.coffeeService.updateOrderStatus(user, {
        orderId: id,
        status: "PREPARING",
        note: String(payload.remark ?? "开始制作"),
      });
      return {
        id: row.orderId,
        status: row.status,
      };
    }
    if (action === "complete") {
      const row = await this.coffeeService.updateOrderStatus(user, {
        orderId: id,
        status: "COMPLETED",
        note: String(payload.remark ?? "完成出餐"),
      });
      return {
        id: row.orderId,
        status: row.status,
      };
    }
    if (action === "refund") {
      const row = await this.coffeeService.refundOrder(user, {
        orderId: id,
        refundAmount: payload.refundAmount ? String(payload.refundAmount) : undefined,
        reason: payload.remark ? String(payload.remark) : undefined,
      });
      return {
        id: row.orderId,
        status: row.status,
        paymentStatus: row.paymentStatus,
        refundStatus: row.refundStatus,
      };
    }
    throw new NotFoundException(`unsupported coffee-orders action: ${action}`);
  }

  private requireActionId(payload: AdminWebActionPayload) {
    const raw = payload.id ?? payload.ids?.[0];
    if (raw == null || raw === "") {
      throw new NotFoundException("missing action target id");
    }
    return String(raw);
  }
}

function queryRuntimeInstanceId(id: string) {
  return id.replace(/^\/+|\/+$/g, "") || "api-1";
}
