import { Injectable } from "@nestjs/common";

import { fromIdString, requiredIdString } from "../common/serializers.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";

@Injectable()
export class AdminService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly accountScopeService: AccountScopeService,
  ) {}

  async listTeachers(
    user: RequestUser,
    query: { page?: number; pageSize?: number; sortBy?: string; sortDir?: "ASC" | "DESC" },
  ) {
    const pagination = resolvePagination(query, {
      allowedSortBy: ["realName", "createdAt"],
    });
    const teacherClassIds = user.roles.includes("TEACHER")
      ? await this.accountScopeService.listTeacherClassIds(user.accountId)
      : [];
    const where = user.roles.includes("TEACHER")
      ? {
          classAssignments: {
            some: {
              classId: {
                in: teacherClassIds,
              },
              endedAt: null,
            },
          },
        }
      : {};

    const [items, total] = await this.prisma.$transaction([
      this.prisma.teacherProfile.findMany({
        where,
        include: {
          account: true,
          classAssignments: {
            where: {
              endedAt: null,
            },
            include: {
              classroom: true,
            },
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "asc" }]
          : [{ realName: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.teacherProfile.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => ({
        teacherProfileId: requiredIdString(item.id),
        accountId: requiredIdString(item.accountId),
        teacherNo: item.teacherNo,
        realName: item.realName,
        mobile: item.mobile ?? undefined,
        title: item.title ?? undefined,
        subjectName: item.subjectName ?? undefined,
        classRoles: item.classAssignments.map((assignment) => ({
          classId: requiredIdString(assignment.classId),
          className: assignment.classroom.name,
          role: assignment.role,
        })),
      })),
    );
  }

  async listClasses(
    user: RequestUser,
    query: { page?: number; pageSize?: number; sortBy?: string; sortDir?: "ASC" | "DESC" },
  ) {
    const pagination = resolvePagination(query, {
      allowedSortBy: ["name", "enrollmentYear"],
    });
    const teacherClassIds = user.roles.includes("TEACHER")
      ? await this.accountScopeService.listTeacherClassIds(user.accountId)
      : [];
    const where = user.roles.includes("TEACHER")
      ? {
          id: {
            in: teacherClassIds,
          },
        }
      : {};

    const [items, total] = await this.prisma.$transaction([
      this.prisma.classroom.findMany({
        where,
        include: {
          school: true,
          gradeLevel: true,
          _count: {
            select: {
              classStudents: {
                where: {
                  status: "ACTIVE",
                  leftAt: null,
                },
              },
            },
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "asc" }]
          : [{ enrollmentYear: "desc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.classroom.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => ({
        classId: requiredIdString(item.id),
        schoolId: requiredIdString(item.schoolId),
        schoolName: item.school.name,
        gradeLevelId: requiredIdString(item.gradeLevelId),
        gradeLevelName: item.gradeLevel.name,
        code: item.code,
        name: item.name,
        enrollmentYear: item.enrollmentYear,
        studentCount: item._count.classStudents,
      })),
    );
  }

  async listStudents(
    user: RequestUser,
    query: { classId?: string; page?: number; pageSize?: number; sortBy?: string; sortDir?: "ASC" | "DESC" },
  ) {
    const pagination = resolvePagination(query, {
      allowedSortBy: ["realName", "studentNo"],
    });

    const teacherClassIds = user.roles.includes("TEACHER")
      ? await this.accountScopeService.listTeacherClassIds(user.accountId)
      : [];
    if (user.roles.includes("TEACHER") && query.classId) {
      await this.accountScopeService.assertCanAccessClass(user, query.classId);
    }

    const where = query.classId
      ? {
          classMemberships: {
            some: {
              classId: fromIdString(query.classId),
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
      : {};

    const [items, total] = await this.prisma.$transaction([
      this.prisma.student.findMany({
        where,
        include: {
          school: true,
          gradeLevel: true,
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
          parentBindings: {
            where: {
              status: "ACTIVE",
            },
            include: {
              parentAccount: true,
            },
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "asc" }]
          : [{ realName: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.student.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => ({
        studentId: requiredIdString(item.id),
        schoolId: item.schoolId ? requiredIdString(item.schoolId) : undefined,
        schoolName: item.school?.name,
        gradeLevelId: item.currentGradeLevelId ? requiredIdString(item.currentGradeLevelId) : undefined,
        gradeLevelName: item.gradeLevel?.name,
        studentNo: item.studentNo,
        realName: item.realName,
        currentClassId: item.classMemberships[0]?.classId ? requiredIdString(item.classMemberships[0].classId) : undefined,
        currentClassName: item.classMemberships[0]?.classroom.name,
        parentBindings: item.parentBindings.map((binding) => ({
          bindingId: requiredIdString(binding.id),
          parentAccountId: requiredIdString(binding.parentAccountId),
          parentName: binding.parentAccount.displayName,
          relation: binding.relation,
          status: binding.status,
        })),
      })),
    );
  }

  async createBinding(
    user: RequestUser,
    input: {
      parentAccountId: string;
      studentId: string;
      relation: "FATHER" | "MOTHER" | "GRANDFATHER" | "GRANDMOTHER" | "GUARDIAN" | "OTHER";
      isDefault?: boolean;
      note?: string;
    },
  ) {
    await this.accountScopeService.assertCanAccessStudentSeason(user, input.studentId);

    const binding = await this.prisma.parentChildBinding.create({
      data: {
        parentAccountId: fromIdString(input.parentAccountId),
        studentId: fromIdString(input.studentId),
        relation: input.relation,
        isDefault: input.isDefault ?? false,
        note: input.note,
        status: "ACTIVE",
      },
      include: {
        student: {
          include: {
            avatarAsset: true,
            classMemberships: {
              where: {
                status: "ACTIVE",
                leftAt: null,
              },
              include: {
                classroom: {
                  include: {
                    school: true,
                  },
                },
              },
              take: 1,
            },
            seasons: {
              include: {
                season: true,
              },
              orderBy: [{ season: { startsAt: "desc" } }],
              take: 1,
            },
          },
        },
      },
    });

    return {
      bindingId: requiredIdString(binding.id),
      studentId: requiredIdString(binding.studentId),
      studentName: binding.student.realName,
      studentNo: binding.student.studentNo,
      relation: binding.relation,
      status: binding.status,
      isDefault: binding.isDefault,
      classId: binding.student.classMemberships[0]?.classId
        ? requiredIdString(binding.student.classMemberships[0].classId)
        : undefined,
      className: binding.student.classMemberships[0]?.classroom.name,
      schoolName: binding.student.classMemberships[0]?.classroom.school.name,
      seasonId: binding.student.seasons[0]?.seasonId
        ? requiredIdString(binding.student.seasons[0].seasonId)
        : undefined,
      seasonName: binding.student.seasons[0]?.season.name,
      avatarUrl: binding.student.avatarAsset
        ? `${binding.student.avatarAsset.bucket}/${binding.student.avatarAsset.objectKey}`
        : undefined,
    };
  }

  async createSchoolTask(
    user: RequestUser,
    input: {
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
    },
  ) {
    await this.accountScopeService.assertCanAccessClass(user, input.classId);
    const classId = fromIdString(input.classId);
    const seasonId = fromIdString(input.seasonId);
    const task = await this.prisma.$transaction(async (tx) => {
      const created = await tx.taskAssignment.create({
        data: {
          taskTemplateId: input.taskTemplateId ? fromIdString(input.taskTemplateId) : undefined,
          seasonId,
          classId,
          createdByAccountId: fromIdString(user.accountId),
          source: "SCHOOL",
          scope: "CLASS",
          title: input.title,
          description: input.description,
          requiresProof: input.requiresProof ?? true,
          rewardStar: input.rewardStar ?? 0,
          rewardGrowthValue: input.rewardGrowthValue ?? 0,
          rewardLotteryTicket: input.rewardLotteryTicket ?? 0,
          rewardRankScore: input.rewardRankScore ?? 0,
          startsAt: input.startsAt ? new Date(input.startsAt) : undefined,
          dueAt: input.dueAt ? new Date(input.dueAt) : undefined,
          status: "PUBLISHED",
          publishedAt: new Date(),
        },
      });

      await tx.studentSeason.updateMany({
        where: {
          classId,
          seasonId,
        },
        data: {
          taskAssignedCount: { increment: 1 },
        },
      });

      return created;
    });

    return {
      assignmentId: requiredIdString(task.id),
      seasonId: requiredIdString(task.seasonId),
      title: task.title,
      description: task.description ?? undefined,
      source: task.source,
      scope: task.scope,
      status: task.status,
      requiresProof: task.requiresProof,
      rewardStar: task.rewardStar,
      rewardGrowthValue: task.rewardGrowthValue,
      rewardLotteryTicket: task.rewardLotteryTicket,
      rewardRankScore: task.rewardRankScore,
      startsAt: task.startsAt?.toISOString(),
      dueAt: task.dueAt?.toISOString(),
      classId: task.classId ? requiredIdString(task.classId) : undefined,
    };
  }
}
