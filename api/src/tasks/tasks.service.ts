import {
  BadRequestException,
  Injectable,
  NotFoundException,
} from "@nestjs/common";

import type {
  ApprovalDecisionResponse,
  CreateFamilyTaskRequest,
  SubmitTaskRequest,
  TaskAssignmentSummary,
  TaskSubmissionSummary,
} from "../../../shared-contracts/src/index.ts";
import { generateTicketNo } from "../common/codes.ts";
import {
  assetUrlFromRecord,
  fromIdString,
  jsonObject,
  requiredIdString,
  toIsoString,
} from "../common/serializers.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";
import { DomainEventsService } from "../support/domain-events.service.ts";

@Injectable()
export class TasksService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly accountScopeService: AccountScopeService,
    private readonly domainEventsService: DomainEventsService,
  ) {}

  async listTasks(
    user: RequestUser,
    query: {
      studentId?: string;
      seasonId?: string;
      classId?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    const pagination = resolvePagination(query, {
      allowedSortBy: ["dueAt", "publishedAt"],
    });

    const where = await this.buildTaskWhere(
      user,
      query.studentId,
      query.seasonId,
      query.classId,
      query.status,
    );

    const [items, total] = await this.prisma.$transaction([
      this.prisma.taskAssignment.findMany({
        where,
        include: {
          submissions: {
            orderBy: [{ attemptNo: "desc" }],
            take: 1,
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ dueAt: "asc" }, { id: "desc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.taskAssignment.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toTaskAssignmentSummary(item)),
    );
  }

  async createFamilyTask(user: RequestUser, input: CreateFamilyTaskRequest): Promise<TaskAssignmentSummary> {
    await this.accountScopeService.assertParentOwnsStudent(user.accountId, input.studentId);

    const activeSeason = await this.prisma.studentSeason.findFirst({
      where: {
        studentId: fromIdString(input.studentId),
        seasonId: fromIdString(input.seasonId),
      },
    });
    if (!activeSeason) {
      throw new NotFoundException("student season not found");
    }

    const assignment = await this.prisma.$transaction(async (tx) => {
      const created = await tx.taskAssignment.create({
        data: {
          seasonId: activeSeason.seasonId,
          classId: null,
          studentId: activeSeason.studentId,
          createdByAccountId: fromIdString(user.accountId),
          source: "FAMILY",
          scope: "STUDENT",
          title: input.title,
          description: input.description,
          requiresProof: input.requiresProof ?? true,
          rewardStar: input.rewardStar ?? 0,
          rewardGrowthValue: input.rewardGrowthValue ?? 0,
          rewardLotteryTicket: input.rewardLotteryTicket ?? 0,
          rewardRankScore: input.rewardRankScore ?? 0,
          startsAt: input.startsAt ? new Date(input.startsAt) : null,
          dueAt: input.dueAt ? new Date(input.dueAt) : null,
          status: "PUBLISHED",
          publishedAt: new Date(),
        },
      });

      await tx.studentSeason.update({
        where: { id: activeSeason.id },
        data: {
          taskAssignedCount: { increment: 1 },
        },
      });

      return created;
    });

    return this.toTaskAssignmentSummary({
      ...assignment,
      submissions: [],
    });
  }

  async submitTask(
    user: RequestUser,
    assignmentId: string,
    input: SubmitTaskRequest,
  ): Promise<TaskSubmissionSummary> {
    await this.accountScopeService.assertParentOwnsStudent(user.accountId, input.studentId);

    const assignment = await this.prisma.taskAssignment.findUnique({
      where: {
        id: fromIdString(assignmentId),
      },
      include: {
        season: true,
        student: true,
      },
    });

    if (!assignment) {
      throw new NotFoundException("task assignment not found");
    }
    if (assignment.status !== "PUBLISHED") {
      throw new BadRequestException("task is not open for submission");
    }
    if (assignment.studentId && requiredIdString(assignment.studentId) !== input.studentId) {
      throw new BadRequestException("task does not belong to selected child");
    }
    if (!assignment.studentId && assignment.classId) {
      const membership = await this.prisma.classStudent.findFirst({
        where: {
          classId: assignment.classId,
          studentId: fromIdString(input.studentId),
          status: "ACTIVE",
          leftAt: null,
        },
      });
      if (!membership) {
        throw new BadRequestException("selected child is not in the task class");
      }
    }

    const targetStudentId = assignment.studentId ?? fromIdString(input.studentId);
    const parentAccountId = fromIdString(user.accountId);
    const latestSubmission = await this.prisma.taskSubmission.findFirst({
      where: {
        taskAssignmentId: assignment.id,
      },
      orderBy: [{ attemptNo: "desc" }],
    });

    const result = await this.prisma.$transaction(async (tx) => {
      const submission = await tx.taskSubmission.create({
        data: {
          taskAssignmentId: assignment.id,
          seasonId: assignment.seasonId,
          studentId: targetStudentId,
          submittedByAccountId: parentAccountId,
          attemptNo: (latestSubmission?.attemptNo ?? 0) + 1,
          proofText: input.proofText,
          proofJson: input.proofJson ?? undefined,
          status: "PENDING_REVIEW",
        },
      });

      if (input.assetIds?.length) {
        await tx.taskSubmissionAsset.createMany({
          data: input.assetIds.map((assetId, index) => ({
            submissionId: submission.id,
            assetId: fromIdString(assetId),
            sortOrder: index + 1,
          })),
        });
      }

      const ticket = await tx.approvalTicket.create({
        data: {
          ticketNo: generateTicketNo(),
          ticketType: "TASK_SUBMISSION",
          taskSubmissionId: submission.id,
          studentId: targetStudentId,
          parentAccountId,
          status: "PENDING",
          currentStep: "parent_review",
          snapshotJson: {
            taskTitle: assignment.title,
            studentId: requiredIdString(targetStudentId),
          },
        },
      });

      await tx.approvalActionLog.create({
        data: {
          ticketId: ticket.id,
          actorAccountId: parentAccountId,
          action: "SUBMITTED",
          toStatus: "PENDING",
          note: "task submitted for parent review",
        },
      });

      await tx.studentSeason.updateMany({
        where: {
          studentId: targetStudentId,
          seasonId: assignment.seasonId,
        },
        data: {
          pendingReviewCount: { increment: 1 },
        },
      });

      await this.domainEventsService.createNotification(tx, {
        recipientAccountId: parentAccountId,
        recipientStudentId: targetStudentId,
        type: "AUDIT",
        title: "任务待审核",
        content: `孩子提交了“${assignment.title}”，等待你审核。`,
        bizType: "approval_ticket",
        bizId: ticket.id,
      });

      await this.domainEventsService.appendOutboxEvent(tx, {
        eventType: "task.submission.pending_review",
        aggregateType: "approval_ticket",
        aggregateId: requiredIdString(ticket.id),
        payload: {
          ticketId: requiredIdString(ticket.id),
          submissionId: requiredIdString(submission.id),
          studentId: requiredIdString(targetStudentId),
          seasonId: requiredIdString(assignment.seasonId),
        },
        createdByAccountId: parentAccountId,
      });

      return submission;
    });

    return this.toTaskSubmissionSummary(result);
  }

  private async buildTaskWhere(
    user: RequestUser,
    studentId?: string,
    seasonId?: string,
    classId?: string,
    status?: string,
  ) {
    const where: Record<string, unknown> = {};

    if (user.roles.includes("PARENT")) {
      const boundStudentIds = studentId
        ? [fromIdString(studentId)]
        : await this.accountScopeService.getBoundStudentIds(BigInt(user.accountId));

      if (studentId) {
        await this.accountScopeService.assertParentOwnsStudent(user.accountId, studentId);
      }

      const classIds = (
        await this.prisma.classStudent.findMany({
          where: {
            studentId: {
              in: boundStudentIds,
            },
            status: "ACTIVE",
            leftAt: null,
          },
          select: {
            classId: true,
          },
        })
      ).map((item) => item.classId);

      where.OR = [
        {
          studentId: {
            in: boundStudentIds,
          },
        },
        ...(classIds.length
          ? [
              {
                classId: {
                  in: classIds,
                },
              },
            ]
          : []),
      ];
    } else if (user.roles.includes("TEACHER")) {
      const teacherClassIds = classId
        ? [fromIdString(classId)]
        : await this.accountScopeService.listTeacherClassIds(user.accountId);

      if (classId) {
        await this.accountScopeService.assertCanAccessClass(user, classId);
      }

      if (teacherClassIds.length === 0) {
        where.classId = {
          in: [],
        };
      } else {
        where.classId = {
          in: teacherClassIds,
        };
      }
    }

    if (studentId && !user.roles.includes("PARENT")) {
      await this.accountScopeService.assertCanAccessStudentSeason(user, studentId, seasonId);
      where.studentId = fromIdString(studentId);
    }
    if (classId && !user.roles.includes("PARENT")) {
      where.classId = fromIdString(classId);
    }
    if (seasonId) {
      where.seasonId = fromIdString(seasonId);
    }
    if (status) {
      where.status = status;
    }

    return where;
  }

  private toTaskAssignmentSummary(item: {
    id: bigint;
    seasonId: bigint;
    title: string;
    description: string | null;
    source: "SCHOOL" | "FAMILY";
    scope: "CLASS" | "STUDENT";
    status: "DRAFT" | "PUBLISHED" | "CLOSED" | "CANCELLED";
    requiresProof: boolean;
    rewardStar: number;
    rewardGrowthValue: number;
    rewardLotteryTicket: number;
    rewardRankScore: number;
    startsAt: Date | null;
    dueAt: Date | null;
    studentId: bigint | null;
    classId: bigint | null;
    submissions: Array<{
      id: bigint;
      status: "PENDING_REVIEW" | "APPROVED" | "REJECTED" | "REVOKED";
      attemptNo: number;
    }>;
  }): TaskAssignmentSummary {
    const latestSubmission = item.submissions[0];
    return {
      assignmentId: requiredIdString(item.id),
      seasonId: requiredIdString(item.seasonId),
      title: item.title,
      description: item.description ?? undefined,
      source: item.source,
      scope: item.scope,
      status: item.status,
      requiresProof: item.requiresProof,
      rewardStar: item.rewardStar,
      rewardGrowthValue: item.rewardGrowthValue,
      rewardLotteryTicket: item.rewardLotteryTicket,
      rewardRankScore: item.rewardRankScore,
      startsAt: toIsoString(item.startsAt),
      dueAt: toIsoString(item.dueAt),
      studentId: item.studentId ? requiredIdString(item.studentId) : undefined,
      classId: item.classId ? requiredIdString(item.classId) : undefined,
      latestSubmissionStatus: latestSubmission?.status,
      latestSubmissionId: latestSubmission ? requiredIdString(latestSubmission.id) : undefined,
      latestSubmissionAttemptNo: latestSubmission?.attemptNo,
    };
  }

  private toTaskSubmissionSummary(submission: {
    id: bigint;
    taskAssignmentId: bigint;
    studentId: bigint;
    status: "PENDING_REVIEW" | "APPROVED" | "REJECTED" | "REVOKED";
    attemptNo: number;
    proofText: string | null;
    rejectionReason: string | null;
    submittedAt: Date;
    reviewedAt: Date | null;
  }): TaskSubmissionSummary {
    return {
      submissionId: requiredIdString(submission.id),
      assignmentId: requiredIdString(submission.taskAssignmentId),
      studentId: requiredIdString(submission.studentId),
      status: submission.status,
      attemptNo: submission.attemptNo,
      proofText: submission.proofText ?? undefined,
      rejectionReason: submission.rejectionReason ?? undefined,
      submittedAt: submission.submittedAt.toISOString(),
      reviewedAt: toIsoString(submission.reviewedAt),
    };
  }
}
