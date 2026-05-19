import {
  BadRequestException,
  Injectable,
  NotFoundException,
} from "@nestjs/common";

import type {
  ApprovalDecisionRequest,
  ApprovalDecisionResponse,
  ApprovalTicketSummary,
} from "../../../shared-contracts/src/index.ts";
import { generateSettlementNo } from "../common/codes.ts";
import {
  fromIdString,
  requiredIdString,
  jsonObject,
} from "../common/serializers.ts";
import { resolveApprovalTransition } from "../domain/approval-flow.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { buildSettlementDraft } from "../domain/settlement.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";
import { DomainEventsService } from "../support/domain-events.service.ts";

@Injectable()
export class ApprovalsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly accountScopeService: AccountScopeService,
    private readonly domainEventsService: DomainEventsService,
  ) {}

  async list(
    user: RequestUser,
    query: {
      studentId?: string;
      ticketType?: "TASK_SUBMISSION" | "REWARD_ORDER";
      status?: "PENDING" | "APPROVED" | "REJECTED" | "REVOKED" | "CANCELLED";
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    const pagination = resolvePagination(query, {
      allowedSortBy: ["submittedAt"],
    });

    const where: Record<string, unknown> = {};
    if (user.roles.includes("PARENT")) {
      where.parentAccountId = fromIdString(user.accountId);
    } else if (user.roles.includes("TEACHER")) {
      const classIds = await this.accountScopeService.listTeacherClassIds(user.accountId);
      const studentSeasonRows = classIds.length
        ? await this.prisma.studentSeason.findMany({
            where: {
              classId: {
                in: classIds,
              },
            },
            select: {
              studentId: true,
            },
          })
        : [];
      where.studentId = {
        in: studentSeasonRows.map((row) => row.studentId),
      };
    }
    if (query.studentId) {
      await this.accountScopeService.assertCanAccessStudentSeason(user, query.studentId);
      where.studentId = fromIdString(query.studentId);
    }
    if (query.ticketType) {
      where.ticketType = query.ticketType;
    }
    if (query.status) {
      where.status = query.status;
    }

    const [items, total] = await this.prisma.$transaction([
      this.prisma.approvalTicket.findMany({
        where,
        include: {
          student: true,
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ submittedAt: "desc" }, { id: "desc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.approvalTicket.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toApprovalSummary(item)),
    );
  }

  async decide(
    user: RequestUser,
    ticketId: string,
    input: ApprovalDecisionRequest,
  ): Promise<ApprovalDecisionResponse> {
    const ticket = await this.prisma.approvalTicket.findUnique({
      where: {
        id: fromIdString(ticketId),
      },
      include: {
        taskSubmission: {
          include: {
            taskAssignment: true,
          },
        },
        rewardOrder: {
          include: {
            rewardItem: true,
          },
        },
      },
    });

    if (!ticket) {
      throw new NotFoundException("approval ticket not found");
    }
    if (ticket.status !== "PENDING") {
      throw new BadRequestException("approval ticket is not pending");
    }
    if (user.roles.includes("PARENT") && requiredIdString(ticket.parentAccountId) !== user.accountId) {
      throw new BadRequestException("approval ticket is outside current parent scope");
    }
    if (!user.roles.includes("PARENT")) {
      await this.accountScopeService.assertCanAccessStudentSeason(
        user,
        requiredIdString(ticket.studentId),
        ticket.taskSubmission?.seasonId ? requiredIdString(ticket.taskSubmission.seasonId) : undefined,
      );
    }

    const transition = resolveApprovalTransition(ticket.ticketType, input.decision);
    const processedAt = new Date();

    return this.prisma.$transaction(async (tx) => {
      const updatedTicket = await tx.approvalTicket.update({
        where: {
          id: ticket.id,
        },
        data: {
          status: transition.ticketStatus,
          decidedAt: processedAt,
          decidedByAccountId: fromIdString(user.accountId),
          decisionNote: input.note,
        },
      });

      await tx.approvalActionLog.create({
        data: {
          ticketId: ticket.id,
          actorAccountId: fromIdString(user.accountId),
          action: input.decision === "APPROVE" ? "APPROVED" : "REJECTED",
          fromStatus: "PENDING",
          toStatus: transition.ticketStatus,
          note: input.note,
        },
      });

      let settlementId: string | undefined;

      if (ticket.ticketType === "TASK_SUBMISSION" && ticket.taskSubmission) {
        await tx.taskSubmission.update({
          where: { id: ticket.taskSubmission.id },
          data: {
            status: transition.submissionStatus,
            rejectionReason: input.decision === "REJECT" ? input.note : null,
            reviewedAt: processedAt,
          },
        });

        await tx.studentSeason.updateMany({
          where: {
            studentId: ticket.studentId,
            seasonId: ticket.taskSubmission.seasonId,
          },
          data: {
            pendingReviewCount: { decrement: 1 },
            ...(input.decision === "APPROVE"
              ? { taskApprovedCount: { increment: 1 } }
              : { taskRejectedCount: { increment: 1 } }),
          },
        });

        if (input.decision === "APPROVE") {
          const studentSeason = await tx.studentSeason.findFirst({
            where: {
              studentId: ticket.studentId,
              seasonId: ticket.taskSubmission.seasonId,
            },
          });
          if (!studentSeason) {
            throw new NotFoundException("student season not found for settlement");
          }

          const draft = buildSettlementDraft(
            "TASK_APPROVAL",
            {
              starBalance: studentSeason.currentStarBalance,
              lotteryTicketBalance: studentSeason.currentLotteryTicketBalance,
              growthValueBalance: studentSeason.currentGrowthValueBalance,
              rankScore: studentSeason.currentRankScore,
            },
            {
              starDelta: ticket.taskSubmission.taskAssignment.rewardStar,
              lotteryTicketDelta: ticket.taskSubmission.taskAssignment.rewardLotteryTicket,
              growthValueDelta: ticket.taskSubmission.taskAssignment.rewardGrowthValue,
              rankScoreDelta: ticket.taskSubmission.taskAssignment.rewardRankScore,
            },
          );

          const settlement = await tx.growthSettlement.create({
            data: {
              settlementNo: generateSettlementNo(),
              approvalTicketId: ticket.id,
              studentSeasonId: studentSeason.id,
              studentId: ticket.studentId,
              seasonId: ticket.taskSubmission.seasonId,
              sourceType: "TASK_APPROVAL",
              sourceId: ticket.taskSubmission.id,
              status: "APPLIED",
              totalStarDelta: draft.delta.starDelta,
              totalLotteryTicketDelta: draft.delta.lotteryTicketDelta,
              totalGrowthValueDelta: draft.delta.growthValueDelta,
              totalRankScoreDelta: draft.delta.rankScoreDelta,
              idempotencyKey: `task-approval-${ticket.id}`,
              appliedAt: processedAt,
            },
          });

          await tx.growthLedgerEntry.createMany({
            data: draft.ledgerEntries.map((entry) => ({
              studentSeasonId: studentSeason.id,
              settlementId: settlement.id,
              studentId: ticket.studentId,
              seasonId: ticket.taskSubmission!.seasonId,
              assetType: entry.assetType,
              deltaValue: entry.deltaValue,
              balanceBefore: entry.balanceBefore,
              balanceAfter: entry.balanceAfter,
              sourceType: "TASK_APPROVAL",
              sourceId: ticket.taskSubmission!.id,
              idempotencyKey: `task-approval-${ticket.id}-${entry.assetType.toLowerCase()}`,
              occurredAt: processedAt,
            })),
          });

          await tx.studentSeason.update({
            where: {
              id: studentSeason.id,
            },
            data: {
              currentStarBalance: draft.nextBalances.starBalance,
              currentLotteryTicketBalance: draft.nextBalances.lotteryTicketBalance,
              currentGrowthValueBalance: draft.nextBalances.growthValueBalance,
              currentRankScore: draft.nextBalances.rankScore,
              lastSettledAt: processedAt,
            },
          });

          settlementId = requiredIdString(settlement.id);

          await this.domainEventsService.appendOutboxEvent(tx, {
            eventType: "task.submission.approved",
            aggregateType: "approval_ticket",
            aggregateId: requiredIdString(ticket.id),
            payload: {
              ticketId: requiredIdString(ticket.id),
              submissionId: requiredIdString(ticket.taskSubmission.id),
              settlementId,
              studentId: requiredIdString(ticket.studentId),
              seasonId: requiredIdString(ticket.taskSubmission.seasonId),
            },
            createdByAccountId: fromIdString(user.accountId),
          });
        } else {
          await this.domainEventsService.appendOutboxEvent(tx, {
            eventType: "task.submission.rejected",
            aggregateType: "approval_ticket",
            aggregateId: requiredIdString(ticket.id),
            payload: {
              ticketId: requiredIdString(ticket.id),
              submissionId: requiredIdString(ticket.taskSubmission.id),
              studentId: requiredIdString(ticket.studentId),
              seasonId: requiredIdString(ticket.taskSubmission.seasonId),
            },
            createdByAccountId: fromIdString(user.accountId),
          });
        }
      }

      if (ticket.ticketType === "REWARD_ORDER" && ticket.rewardOrder) {
        await tx.rewardOrder.update({
          where: { id: ticket.rewardOrder.id },
          data: {
            status: transition.rewardOrderStatus,
            approvedAt: input.decision === "APPROVE" ? processedAt : null,
            rejectedAt: input.decision === "REJECT" ? processedAt : null,
            fulfillmentStatus: input.decision === "APPROVE" ? "WAITING" : "NONE",
          },
        });

        await tx.rewardOrderStatusLog.create({
          data: {
            rewardOrderId: ticket.rewardOrder.id,
            actorAccountId: fromIdString(user.accountId),
            fromStatus: "PENDING",
            toStatus: transition.rewardOrderStatus!,
            note: input.note,
          },
        });

        if (input.decision === "APPROVE") {
          const studentSeason = await tx.studentSeason.findFirst({
            where: {
              studentId: ticket.rewardOrder.studentId,
              seasonId: ticket.rewardOrder.seasonId ?? undefined,
            },
          });
          if (studentSeason) {
            const draft = buildSettlementDraft(
              "REWARD_REDEEM",
              {
                starBalance: studentSeason.currentStarBalance,
                lotteryTicketBalance: studentSeason.currentLotteryTicketBalance,
                growthValueBalance: studentSeason.currentGrowthValueBalance,
                rankScore: studentSeason.currentRankScore,
              },
              {
                starDelta: -ticket.rewardOrder.priceStarSnapshot,
                lotteryTicketDelta: -ticket.rewardOrder.priceLotteryTicketSnapshot,
                growthValueDelta: -ticket.rewardOrder.priceGrowthValueSnapshot,
                rankScoreDelta: 0,
              },
            );

            const settlement = await tx.growthSettlement.create({
              data: {
                settlementNo: generateSettlementNo("GR"),
                approvalTicketId: ticket.id,
                studentSeasonId: studentSeason.id,
                studentId: ticket.rewardOrder.studentId,
                seasonId: ticket.rewardOrder.seasonId ?? studentSeason.seasonId,
                sourceType: "REWARD_REDEEM",
                sourceId: ticket.rewardOrder.id,
                status: "APPLIED",
                totalStarDelta: draft.delta.starDelta,
                totalLotteryTicketDelta: draft.delta.lotteryTicketDelta,
                totalGrowthValueDelta: draft.delta.growthValueDelta,
                totalRankScoreDelta: draft.delta.rankScoreDelta,
                idempotencyKey: `reward-redeem-${ticket.id}`,
                appliedAt: processedAt,
              },
            });

            await tx.growthLedgerEntry.createMany({
              data: draft.ledgerEntries.map((entry) => ({
                studentSeasonId: studentSeason.id,
                settlementId: settlement.id,
                studentId: ticket.rewardOrder!.studentId,
                seasonId: ticket.rewardOrder!.seasonId ?? studentSeason.seasonId,
                assetType: entry.assetType,
                deltaValue: entry.deltaValue,
                balanceBefore: entry.balanceBefore,
                balanceAfter: entry.balanceAfter,
                sourceType: "REWARD_REDEEM",
                sourceId: ticket.rewardOrder!.id,
                idempotencyKey: `reward-redeem-${ticket.id}-${entry.assetType.toLowerCase()}`,
                occurredAt: processedAt,
              })),
            });

            await tx.studentSeason.update({
              where: { id: studentSeason.id },
              data: {
                currentStarBalance: draft.nextBalances.starBalance,
                currentLotteryTicketBalance: draft.nextBalances.lotteryTicketBalance,
                currentGrowthValueBalance: draft.nextBalances.growthValueBalance,
                currentRankScore: draft.nextBalances.rankScore,
                lastSettledAt: processedAt,
              },
            });

            settlementId = requiredIdString(settlement.id);
          }

          const rewardItem = ticket.rewardOrder.rewardItem;
          if (typeof rewardItem.stockTotal === "number") {
            await tx.rewardItem.update({
              where: { id: rewardItem.id },
              data: {
                stockLocked: { decrement: rewardItem.stockLocked > 0 ? 1 : 0 },
                stockUsed: { increment: 1 },
              },
            });
          }
          await this.domainEventsService.appendOutboxEvent(tx, {
            eventType: "reward.order.approved",
            aggregateType: "approval_ticket",
            aggregateId: requiredIdString(ticket.id),
            payload: {
              ticketId: requiredIdString(ticket.id),
              rewardOrderId: requiredIdString(ticket.rewardOrder.id),
              studentId: requiredIdString(ticket.studentId),
              seasonId: ticket.rewardOrder.seasonId ? requiredIdString(ticket.rewardOrder.seasonId) : undefined,
            },
            createdByAccountId: fromIdString(user.accountId),
          });
        } else {
          const rewardItem = ticket.rewardOrder.rewardItem;
          if (typeof rewardItem.stockTotal === "number") {
            await tx.rewardItem.update({
              where: { id: rewardItem.id },
              data: {
                stockLocked: { decrement: rewardItem.stockLocked > 0 ? 1 : 0 },
              },
            });
          }
          await this.domainEventsService.appendOutboxEvent(tx, {
            eventType: "reward.order.rejected",
            aggregateType: "approval_ticket",
            aggregateId: requiredIdString(ticket.id),
            payload: {
              ticketId: requiredIdString(ticket.id),
              rewardOrderId: requiredIdString(ticket.rewardOrder.id),
              studentId: requiredIdString(ticket.studentId),
              seasonId: ticket.rewardOrder.seasonId ? requiredIdString(ticket.rewardOrder.seasonId) : undefined,
            },
            createdByAccountId: fromIdString(user.accountId),
          });
        }
      }

      await this.domainEventsService.createNotification(tx, {
        recipientAccountId: ticket.parentAccountId,
        recipientStudentId: ticket.studentId,
        type: ticket.ticketType === "TASK_SUBMISSION" ? "AUDIT" : "REWARD",
        title: input.decision === "APPROVE" ? "审核已通过" : "审核未通过",
        content: input.decision === "APPROVE" ? "你发起的申请已通过审核。" : `你发起的申请未通过审核：${input.note ?? "请重新提交"}`,
        bizType: "approval_ticket",
        bizId: ticket.id,
      });

      const studentSeasonAfterDecision =
        ticket.ticketType === "TASK_SUBMISSION"
          ? await tx.studentSeason.findFirst({
              where: {
                studentId: ticket.studentId,
                seasonId: ticket.taskSubmission?.seasonId,
              },
              select: { id: true },
            })
          : null;

      return {
        ticketId: requiredIdString(updatedTicket.id),
        status: updatedTicket.status,
        submissionStatus: transition.submissionStatus,
        rewardOrderStatus: transition.rewardOrderStatus,
        affectedStudentSeasonId: studentSeasonAfterDecision
          ? requiredIdString(studentSeasonAfterDecision.id)
          : undefined,
        settlementId,
        processedAt: processedAt.toISOString(),
      };
    });
  }

  private toApprovalSummary(item: {
    id: bigint;
    ticketNo: string;
    ticketType: "TASK_SUBMISSION" | "REWARD_ORDER";
    status: "PENDING" | "APPROVED" | "REJECTED" | "REVOKED" | "CANCELLED";
    studentId: bigint;
    currentStep: string;
    decisionNote: string | null;
    snapshotJson: unknown;
    submittedAt: Date;
    student: {
      realName: string;
    };
  }): ApprovalTicketSummary {
    return {
      ticketId: requiredIdString(item.id),
      ticketNo: item.ticketNo,
      ticketType: item.ticketType,
      status: item.status,
      studentId: requiredIdString(item.studentId),
      studentName: item.student.realName,
      submittedAt: item.submittedAt.toISOString(),
      currentStep: item.currentStep,
      decisionNote: item.decisionNote ?? undefined,
      snapshot: jsonObject(item.snapshotJson),
    };
  }
}
