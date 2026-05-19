import { Body, Controller, Get, Param, Post, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { TasksService } from "./tasks.service.ts";

@Controller("tasks")
export class TasksController {
  constructor(private readonly tasksService: TasksService) {}

  @Get()
  @Permissions("task:read")
  list(
    @CurrentUser() user: RequestUser,
    @Query() query: {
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
    return this.tasksService.listTasks(user, query);
  }

  @Post("family")
  @Permissions("task:create-family")
  createFamilyTask(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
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
    },
  ) {
    return this.tasksService.createFamilyTask(user, body);
  }

  @Post(":assignmentId/submissions")
  @Permissions("task:submit")
  submit(
    @CurrentUser() user: RequestUser,
    @Param("assignmentId") assignmentId: string,
    @Body()
    body: {
      studentId: string;
      proofText?: string;
      proofJson?: Record<string, unknown>;
      assetIds?: string[];
    },
  ) {
    return this.tasksService.submitTask(user, assignmentId, body);
  }
}
