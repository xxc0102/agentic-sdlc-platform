import { Body, Controller, Get, Post, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AdminService } from "./admin.service.ts";

@Controller("admin")
export class AdminController {
  constructor(private readonly adminService: AdminService) {}

  @Get("teachers")
  @Permissions("teacher:manage")
  listTeachers(
    @CurrentUser() user: RequestUser,
    @Query() query: { page?: number; pageSize?: number; sortBy?: string; sortDir?: "ASC" | "DESC" },
  ) {
    return this.adminService.listTeachers(user, query);
  }

  @Get("classes")
  @Permissions("classroom:manage")
  listClasses(
    @CurrentUser() user: RequestUser,
    @Query() query: { page?: number; pageSize?: number; sortBy?: string; sortDir?: "ASC" | "DESC" },
  ) {
    return this.adminService.listClasses(user, query);
  }

  @Get("students")
  @Permissions("student:manage")
  listStudents(
    @CurrentUser() user: RequestUser,
    @Query() query: { classId?: string; page?: number; pageSize?: number; sortBy?: string; sortDir?: "ASC" | "DESC" },
  ) {
    return this.adminService.listStudents(user, query);
  }

  @Post("bindings")
  @Permissions("student:manage")
  createBinding(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      parentAccountId: string;
      studentId: string;
      relation: "FATHER" | "MOTHER" | "GRANDFATHER" | "GRANDMOTHER" | "GUARDIAN" | "OTHER";
      isDefault?: boolean;
      note?: string;
    },
  ) {
    return this.adminService.createBinding(user, body);
  }

  @Post("tasks/school")
  @Permissions("task:assign-school")
  createSchoolTask(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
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
    return this.adminService.createSchoolTask(user, body);
  }
}
