import {
  ForbiddenException,
  Injectable,
  NotFoundException,
} from "@nestjs/common";

import type { RequestUser } from "../security/auth-context.ts";
import { PrismaService } from "../prisma/prisma.service.ts";

@Injectable()
export class AccountScopeService {
  constructor(private readonly prisma: PrismaService) {}

  async getActiveBinding(accountId: bigint, studentId: bigint) {
    const binding = await this.prisma.parentChildBinding.findFirst({
      where: {
        parentAccountId: accountId,
        studentId,
        status: "ACTIVE",
      },
      include: {
        student: {
          include: {
            classMemberships: {
              where: {
                status: "ACTIVE",
                leftAt: null,
              },
              orderBy: [{ joinedAt: "desc" }],
              take: 1,
              include: {
                classroom: true,
              },
            },
          },
        },
      },
    });
    if (!binding) {
      throw new ForbiddenException("student is not bound to current parent");
    }
    return binding;
  }

  async getBoundStudentIds(accountId: bigint) {
    const bindings = await this.prisma.parentChildBinding.findMany({
      where: {
        parentAccountId: accountId,
        status: "ACTIVE",
      },
      select: {
        studentId: true,
      },
    });
    return bindings.map((item) => item.studentId);
  }

  async getPrimaryClassMembership(studentId: bigint) {
    const membership = await this.prisma.classStudent.findFirst({
      where: {
        studentId,
        status: "ACTIVE",
        leftAt: null,
      },
      orderBy: [{ joinedAt: "desc" }],
      include: {
        classroom: {
          include: {
            school: true,
            gradeLevel: true,
          },
        },
      },
    });
    if (!membership) {
      throw new NotFoundException("active class membership not found");
    }
    return membership;
  }

  async assertParentOwnsStudent(accountId: string, studentId: string) {
    return this.getActiveBinding(BigInt(accountId), BigInt(studentId));
  }

  async assertCanAccessClass(user: RequestUser, classId: string) {
    if (user.roles.includes("ADMIN")) {
      return;
    }

    if (user.roles.includes("TEACHER")) {
      const assignment = await this.prisma.classTeacher.findFirst({
        where: {
          teacherProfile: {
            accountId: BigInt(user.accountId),
          },
          classId: BigInt(classId),
          endedAt: null,
        },
        select: {
          id: true,
        },
      });
      if (!assignment) {
        throw new ForbiddenException("class is outside current teacher scope");
      }
      return;
    }

    const bindings = await this.prisma.parentChildBinding.findMany({
      where: {
        parentAccountId: BigInt(user.accountId),
        status: "ACTIVE",
      },
      include: {
        student: {
          include: {
            classMemberships: {
              where: {
                status: "ACTIVE",
                leftAt: null,
                classId: BigInt(classId),
              },
              take: 1,
            },
          },
        },
      },
    });
    const hasAccess = bindings.some((binding) => binding.student.classMemberships.length > 0);
    if (!hasAccess) {
      throw new ForbiddenException("class is outside current account scope");
    }
  }

  async assertCanAccessStudentSeason(user: RequestUser, studentId: string, seasonId?: string) {
    if (user.roles.includes("ADMIN")) {
      return;
    }

    if (user.roles.includes("PARENT")) {
      await this.assertParentOwnsStudent(user.accountId, studentId);
      return;
    }

    if (seasonId) {
      const studentSeason = await this.prisma.studentSeason.findFirst({
        where: {
          studentId: BigInt(studentId),
          seasonId: BigInt(seasonId),
        },
        select: {
          id: true,
          classId: true,
        },
      });
      if (!studentSeason) {
        throw new NotFoundException("student season not found");
      }
      if (studentSeason.classId) {
        await this.assertCanAccessClass(user, String(studentSeason.classId));
        return;
      }
    }

    const membership = await this.prisma.classStudent.findFirst({
      where: {
        studentId: BigInt(studentId),
        status: "ACTIVE",
        leftAt: null,
      },
      select: {
        classId: true,
      },
      orderBy: [{ joinedAt: "desc" }],
    });

    if (!membership?.classId) {
      throw new NotFoundException("active class membership not found");
    }

    await this.assertCanAccessClass(user, String(membership.classId));
  }

  async listTeacherClassIds(accountId: string) {
    const rows = await this.prisma.classTeacher.findMany({
      where: {
        teacherProfile: {
          accountId: BigInt(accountId),
        },
        endedAt: null,
      },
      select: {
        classId: true,
      },
    });
    return rows.map((row) => row.classId);
  }
}
