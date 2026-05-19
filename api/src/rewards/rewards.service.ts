import {
  BadRequestException,
  Injectable,
  NotFoundException,
} from "@nestjs/common";

import {
  generateRewardOrderNo,
  generateTicketNo,
} from "../common/codes.ts";
import {
  fromIdString,
  jsonObject,
  requiredIdString,
  toIsoString,
  assetUrlFromRecord,
} from "../common/serializers.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import {
  validateRewardRedemption,
} from "../domain/reward-flow.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";
import { DomainEventsService } from "../support/domain-events.service.ts";

@Injectable()
export class RewardsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly accountScopeService: AccountScopeService,
    private readonly domainEventsService: DomainEventsService,
  ) {}

  async listItems(
    user: RequestUser,
    query: {
      seasonId?: string;
      classId?: string;
      rewardType?: "VIRTUAL" | "PHYSICAL" | "FAMILY_PROMISE";
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    if (query.classId) {
      await this.accountScopeService.assertCanAccessClass(user, query.classId);
    }
    if (user.roles.includes("TEACHER") && !query.classId) {
      const teacherClassIds = await this.accountScopeService.listTeacherClassIds(user.accountId);
      if (teacherClassIds.length === 0) {
        return toPagedResponse(resolvePagination(query, {
          allowedSortBy: ["sortOrder", "publishedAt"],
        }), 0, []);
      }
    }

    const pagination = resolvePagination(query, {
      allowedSortBy: ["sortOrder", "publishedAt"],
    });
    const where: Record<string, unknown> = {
      seasonId: query.seasonId ? fromIdString(query.seasonId) : undefined,
      scopeClassId: query.classId ? fromIdString(query.classId) : undefined,
      rewardType: query.rewardType,
      status: "ACTIVE" as const,
    };

    if (user.roles.includes("TEACHER") && !query.classId) {
      const teacherClassIds = await this.accountScopeService.listTeacherClassIds(user.accountId);
      where.scopeClassId = {
        in: teacherClassIds,
      };
    }

    const [items, total] = await this.prisma.$transaction([
      this.prisma.rewardItem.findMany({
        where,
        include: {
          coverAsset: true,
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "asc" }]
          : [{ sortOrder: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.rewardItem.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => ({
        rewardItemId: requiredIdString(item.id),
        code: item.code,
        seasonId: item.seasonId ? requiredIdString(item.seasonId) : undefined,
        classId: item.scopeClassId ? requiredIdString(item.scopeClassId) : undefined,
        rewardType: item.rewardType,
        title: item.title,
        description: item.description ?? undefined,
        priceStar: item.priceStar,
        priceLotteryTicket: item.priceLotteryTicket,
        priceGrowthValue: item.priceGrowthValue,
        stockTotal: item.stockTotal ?? undefined,
        stockLocked: item.stockLocked,
        stockUsed: item.stockUsed,
        perChildLimit: item.perChildLimit ?? undefined,
        requiresShipping: item.requiresShipping,
        requiresPromiseNote: item.requiresPromiseNote,
        coverUrl: assetUrlFromRecord(item.coverAsset),
      })),
    );
  }

  async listOrders(
    user: RequestUser,
    query: {
      studentId?: string;
      status?: "PENDING" | "APPROVED" | "REJECTED" | "FULFILLING" | "SHIPPED" | "COMPLETED" | "CANCELLED";
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    if (query.studentId) {
      await this.accountScopeService.assertCanAccessStudentSeason(user, query.studentId);
    }
    const pagination = resolvePagination(query, {
      allowedSortBy: ["createdAt"],
    });
    const where: Record<string, unknown> = {
      studentId: query.studentId ? fromIdString(query.studentId) : undefined,
      status: query.status,
    };

    if (user.roles.includes("PARENT")) {
      where.parentAccountId = fromIdString(user.accountId);
    } else if (user.roles.includes("TEACHER")) {
      const teacherClassIds = await this.accountScopeService.listTeacherClassIds(user.accountId);
      const scopedStudentIds = teacherClassIds.length
        ? (
            await this.prisma.studentSeason.findMany({
              where: {
                classId: {
                  in: teacherClassIds,
                },
              },
              select: {
                studentId: true,
              },
            })
          ).map((row) => row.studentId)
        : [];
      where.studentId = query.studentId
        ? fromIdString(query.studentId)
        : {
            in: scopedStudentIds,
          };
    } else if (!user.roles.includes("ADMIN")) {
      where.parentAccountId = fromIdString(user.accountId);
    }

    const [items, total] = await this.prisma.$transaction([
      this.prisma.rewardOrder.findMany({
        where,
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ createdAt: "desc" }, { id: "desc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.rewardOrder.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toRewardOrderSummary(item)),
    );
  }

  async createOrder(
    user: RequestUser,
    input: {
      studentId: string;
      rewardItemId: string;
      promiseNote?: string;
      shippingAddress?: Record<string, unknown>;
      remark?: string;
      idempotencyKey: string;
    },
  ) {
    await this.accountScopeService.assertParentOwnsStudent(user.accountId, input.studentId);

    const [rewardItem, studentSeason, existingOrder, existingCount] = await this.prisma.$transaction([
      this.prisma.rewardItem.findUnique({
        where: {
          id: fromIdString(input.rewardItemId),
        },
      }),
      this.prisma.studentSeason.findFirst({
        where: {
          studentId: fromIdString(input.studentId),
          season: {
            status: {
              in: ["ACTIVE", "PUBLISHED"],
            },
          },
        },
        orderBy: [{ season: { startsAt: "desc" } }],
      }),
      this.prisma.rewardOrder.findUnique({
        where: {
          idempotencyKey: input.idempotencyKey,
        },
      }),
      this.prisma.rewardOrder.count({
        where: {
          studentId: fromIdString(input.studentId),
          rewardItemId: fromIdString(input.rewardItemId),
          status: {
            not: "REJECTED",
          },
        },
      }),
    ]);

    if (existingOrder) {
      return this.toRewardOrderSummary(existingOrder);
    }
    if (!rewardItem || rewardItem.status !== "ACTIVE") {
      throw new NotFoundException("reward item not found");
    }
    if (!studentSeason) {
      throw new NotFoundException("student season not found");
    }

    validateRewardRedemption({
      rewardType: rewardItem.rewardType,
      priceStar: rewardItem.priceStar,
      priceLotteryTicket: rewardItem.priceLotteryTicket,
      priceGrowthValue: rewardItem.priceGrowthValue,
      stockTotal: rewardItem.stockTotal,
      stockLocked: rewardItem.stockLocked,
      stockUsed: rewardItem.stockUsed,
      perChildLimit: rewardItem.perChildLimit,
      existingOrderCount: existingCount,
      requiresShipping: rewardItem.requiresShipping,
      requiresPromiseNote: rewardItem.requiresPromiseNote,
      promiseNote: input.promiseNote,
      shippingAddress: input.shippingAddress,
      currentBalances: {
        starBalance: studentSeason.currentStarBalance,
        lotteryTicketBalance: studentSeason.currentLotteryTicketBalance,
        growthValueBalance: studentSeason.currentGrowthValueBalance,
      },
    });

    const order = await this.prisma.$transaction(async (tx) => {
      const created = await tx.rewardOrder.create({
        data: {
          orderNo: generateRewardOrderNo(),
          rewardItemId: rewardItem.id,
          studentId: fromIdString(input.studentId),
          seasonId: studentSeason.seasonId,
          parentAccountId: fromIdString(user.accountId),
          rewardTypeSnapshot: rewardItem.rewardType,
          rewardTitleSnapshot: rewardItem.title,
          priceStarSnapshot: rewardItem.priceStar,
          priceLotteryTicketSnapshot: rewardItem.priceLotteryTicket,
          priceGrowthValueSnapshot: rewardItem.priceGrowthValue,
          status: "PENDING",
          fulfillmentStatus: "NONE",
          promiseNote: input.promiseNote,
          shippingAddressJson: input.shippingAddress,
          remark: input.remark,
          idempotencyKey: input.idempotencyKey,
        },
      });

      await tx.rewardOrderStatusLog.create({
        data: {
          rewardOrderId: created.id,
          actorAccountId: fromIdString(user.accountId),
          toStatus: "PENDING",
          note: "reward order created",
        },
      });

      if (typeof rewardItem.stockTotal === "number") {
        await tx.rewardItem.update({
          where: { id: rewardItem.id },
          data: {
            stockLocked: { increment: 1 },
          },
        });
      }

      const ticket = await tx.approvalTicket.create({
        data: {
          ticketNo: generateTicketNo(),
          ticketType: "REWARD_ORDER",
          rewardOrderId: created.id,
          studentId: fromIdString(input.studentId),
          parentAccountId: fromIdString(user.accountId),
          status: "PENDING",
          currentStep: "parent_review",
          snapshotJson: {
            rewardTitle: rewardItem.title,
            studentId: input.studentId,
          },
        },
      });

      await tx.approvalActionLog.create({
        data: {
          ticketId: ticket.id,
          actorAccountId: fromIdString(user.accountId),
          action: "SUBMITTED",
          toStatus: "PENDING",
          note: "reward redemption submitted",
        },
      });

      await this.domainEventsService.createNotification(tx, {
        recipientAccountId: fromIdString(user.accountId),
        recipientStudentId: fromIdString(input.studentId),
        type: "REWARD",
        title: "奖励待审核",
        content: `“${rewardItem.title}”奖励兑换已提交，等待你确认。`,
        bizType: "approval_ticket",
        bizId: ticket.id,
      });

      await this.domainEventsService.appendOutboxEvent(tx, {
        eventType: "reward.order.pending_review",
        aggregateType: "approval_ticket",
        aggregateId: requiredIdString(ticket.id),
        payload: {
          ticketId: requiredIdString(ticket.id),
          rewardOrderId: requiredIdString(created.id),
          studentId: input.studentId,
          seasonId: requiredIdString(studentSeason.seasonId),
        },
        createdByAccountId: fromIdString(user.accountId),
      });

      return created;
    });

    return this.toRewardOrderSummary(order);
  }

  async updateFulfillment(
    user: RequestUser,
    input: {
      orderId: string;
      fulfillmentStatus: "PROCESSING" | "SHIPPED" | "DELIVERED" | "CONFIRMED";
      shippingCompany?: string;
      trackingNo?: string;
      note?: string;
    },
  ) {
    const order = await this.prisma.rewardOrder.findUnique({
      where: {
        id: fromIdString(input.orderId),
      },
      include: {
        rewardItem: true,
      },
    });
    if (!order) {
      throw new NotFoundException("reward order not found");
    }

    await this.accountScopeService.assertCanAccessStudentSeason(
      user,
      requiredIdString(order.studentId),
      order.seasonId ? requiredIdString(order.seasonId) : undefined,
    );

    if (order.status !== "APPROVED" && order.status !== "FULFILLING" && order.status !== "SHIPPED") {
      throw new BadRequestException("reward order is not ready for fulfillment");
    }

    const nextOrderStatus =
      input.fulfillmentStatus === "PROCESSING"
        ? "FULFILLING"
        : input.fulfillmentStatus === "SHIPPED"
          ? "SHIPPED"
          : "COMPLETED";

    const updated = await this.prisma.$transaction(async (tx) => {
      const row = await tx.rewardOrder.update({
        where: {
          id: order.id,
        },
        data: {
          status: nextOrderStatus,
          fulfillmentStatus: input.fulfillmentStatus,
          fulfilledAt:
            input.fulfillmentStatus === "PROCESSING" || input.fulfillmentStatus === "SHIPPED"
              ? new Date()
              : order.fulfilledAt,
          completedAt:
            input.fulfillmentStatus === "DELIVERED" || input.fulfillmentStatus === "CONFIRMED"
              ? new Date()
              : null,
        },
      });

      await tx.rewardOrderStatusLog.create({
        data: {
          rewardOrderId: row.id,
          actorAccountId: fromIdString(user.accountId),
          fromStatus: order.status,
          toStatus: row.status,
          note: input.note ?? `fulfillment status -> ${input.fulfillmentStatus}`,
          payloadJson: {
            shippingCompany: input.shippingCompany,
            trackingNo: input.trackingNo,
            fulfillmentStatus: input.fulfillmentStatus,
          },
        },
      });

      await this.domainEventsService.createNotification(tx, {
        recipientAccountId: row.parentAccountId,
        recipientStudentId: row.studentId,
        type: "REWARD",
        title: "奖励兑换进度更新",
        content:
          input.fulfillmentStatus === "SHIPPED"
            ? `“${row.rewardTitleSnapshot}”已发货。`
            : input.fulfillmentStatus === "CONFIRMED"
              ? `“${row.rewardTitleSnapshot}”已确认完成。`
              : `“${row.rewardTitleSnapshot}”履约进度已更新。`,
        bizType: "reward_order",
        bizId: row.id,
      });

      await this.domainEventsService.appendOutboxEvent(tx, {
        eventType: "notification.dispatch.requested",
        aggregateType: "reward_order",
        aggregateId: requiredIdString(row.id),
        payload: {
          rewardOrderId: requiredIdString(row.id),
          notificationId: requiredIdString(row.id),
          studentId: requiredIdString(row.studentId),
          seasonId: row.seasonId ? requiredIdString(row.seasonId) : undefined,
        },
        createdByAccountId: fromIdString(user.accountId),
      });

      return row;
    });

    return this.toRewardOrderSummary(updated);
  }

  private toRewardOrderSummary(item: {
    id: bigint;
    orderNo: string;
    rewardItemId: bigint;
    studentId: bigint;
    seasonId: bigint | null;
    rewardTypeSnapshot: "VIRTUAL" | "PHYSICAL" | "FAMILY_PROMISE";
    rewardTitleSnapshot: string;
    status: "PENDING" | "APPROVED" | "REJECTED" | "FULFILLING" | "SHIPPED" | "COMPLETED" | "CANCELLED";
    fulfillmentStatus: "NONE" | "WAITING" | "PROCESSING" | "SHIPPED" | "DELIVERED" | "CONFIRMED";
    promiseNote: string | null;
    shippingAddressJson: unknown;
    approvedAt: Date | null;
    rejectedAt: Date | null;
    fulfilledAt: Date | null;
    completedAt: Date | null;
    createdAt: Date;
  }) {
    return {
      orderId: requiredIdString(item.id),
      orderNo: item.orderNo,
      rewardItemId: requiredIdString(item.rewardItemId),
      studentId: requiredIdString(item.studentId),
      seasonId: item.seasonId ? requiredIdString(item.seasonId) : undefined,
      rewardType: item.rewardTypeSnapshot,
      rewardTitle: item.rewardTitleSnapshot,
      status: item.status,
      fulfillmentStatus: item.fulfillmentStatus,
      promiseNote: item.promiseNote ?? undefined,
      shippingAddress: jsonObject(item.shippingAddressJson),
      approvedAt: toIsoString(item.approvedAt),
      rejectedAt: toIsoString(item.rejectedAt),
      fulfilledAt: toIsoString(item.fulfilledAt),
      completedAt: toIsoString(item.completedAt),
      createdAt: item.createdAt.toISOString(),
    };
  }
}
