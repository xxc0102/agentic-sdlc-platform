import { BadRequestException, Injectable } from "@nestjs/common";

import { fromIdString, requiredIdString, toIsoString } from "../common/serializers.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";
import { DomainEventsService } from "../support/domain-events.service.ts";

@Injectable()
export class NotificationsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly accountScopeService: AccountScopeService,
    private readonly domainEventsService: DomainEventsService,
  ) {}

  async list(
    user: RequestUser,
    query: {
      studentId?: string;
      status?: "UNREAD" | "READ" | "ARCHIVED";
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
    const where = {
      recipientAccountId: fromIdString(user.accountId),
      recipientStudentId: query.studentId ? fromIdString(query.studentId) : undefined,
      status: query.status,
    };

    const [items, total] = await this.prisma.$transaction([
      this.prisma.notificationMessage.findMany({
        where,
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ createdAt: "desc" }, { id: "desc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.notificationMessage.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => ({
        notificationId: requiredIdString(item.id),
        type: item.type,
        title: item.title,
        content: item.content,
        status: item.status,
        bizType: item.bizType ?? undefined,
        bizId: item.bizId ? requiredIdString(item.bizId) : undefined,
        recipientStudentId: item.recipientStudentId ? requiredIdString(item.recipientStudentId) : undefined,
        readAt: toIsoString(item.readAt),
        createdAt: item.createdAt.toISOString(),
      })),
    );
  }

  async markRead(user: RequestUser, notificationId: string) {
    await this.prisma.notificationMessage.updateMany({
      where: {
        id: fromIdString(notificationId),
        recipientAccountId: fromIdString(user.accountId),
      },
      data: {
        status: "READ",
        readAt: new Date(),
      },
    });
    return { success: true };
  }

  async createBatch(
    user: RequestUser,
    input: {
      recipientAccountIds?: string[];
      recipientStudentIds?: string[];
      classId?: string;
      seasonId?: string;
      type: "SYSTEM" | "AUDIT" | "SOCIAL" | "REWARD" | "SEASON";
      title: string;
      content: string;
      bizType?: string;
      bizId?: string;
    },
  ) {
    const explicitAccountIds = (input.recipientAccountIds ?? []).map(fromIdString);
    const explicitStudentIds = (input.recipientStudentIds ?? []).map(fromIdString);

    if (input.classId) {
      await this.accountScopeService.assertCanAccessClass(user, input.classId);
    }

    const scopedBindings =
      input.classId || explicitStudentIds.length
        ? await this.prisma.parentChildBinding.findMany({
            where: {
              status: "ACTIVE",
              studentId: explicitStudentIds.length ? { in: explicitStudentIds } : undefined,
              student: input.classId
                ? {
                    classMemberships: {
                      some: {
                        classId: fromIdString(input.classId),
                        status: "ACTIVE",
                        leftAt: null,
                      },
                    },
                  }
                : undefined,
            },
            select: {
              parentAccountId: true,
              studentId: true,
            },
          })
        : [];

    const recipientPairs = new Map<string, { accountId: bigint; studentId?: bigint }>();
    for (const accountId of explicitAccountIds) {
      recipientPairs.set(`${accountId}`, { accountId });
    }
    for (const binding of scopedBindings) {
      recipientPairs.set(`${binding.parentAccountId}:${binding.studentId}`, {
        accountId: binding.parentAccountId,
        studentId: binding.studentId,
      });
    }

    if (recipientPairs.size === 0) {
      throw new BadRequestException("no recipients resolved for notification batch");
    }

    const created = await this.prisma.$transaction(async (tx) => {
      const notifications = [];
      for (const recipient of recipientPairs.values()) {
        const row = await this.domainEventsService.createNotification(tx, {
          recipientAccountId: recipient.accountId,
          recipientStudentId: recipient.studentId,
          type: input.type,
          title: input.title,
          content: input.content,
          bizType: input.bizType,
          bizId: input.bizId ? fromIdString(input.bizId) : undefined,
        });

        await this.domainEventsService.appendOutboxEvent(tx, {
          eventType: "notification.dispatch.requested",
          aggregateType: "notification_message",
          aggregateId: requiredIdString(row.id),
          payload: {
            notificationId: requiredIdString(row.id),
            studentId: row.recipientStudentId ? requiredIdString(row.recipientStudentId) : undefined,
            classId: input.classId,
            seasonId: input.seasonId,
          },
          createdByAccountId: fromIdString(user.accountId),
        });
        notifications.push(row);
      }
      return notifications;
    });

    return {
      count: created.length,
      notificationIds: created.map((item) => requiredIdString(item.id)),
    };
  }
}
