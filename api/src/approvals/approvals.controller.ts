import { Body, Controller, Get, Param, Post, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { ApprovalsService } from "./approvals.service.ts";

@Controller("approvals")
export class ApprovalsController {
  constructor(private readonly approvalsService: ApprovalsService) {}

  @Get()
  @Permissions("approval:read")
  list(
    @CurrentUser() user: RequestUser,
    @Query()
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
    return this.approvalsService.list(user, query);
  }

  @Post(":ticketId/decision")
  @Permissions("approval:decide")
  decide(
    @CurrentUser() user: RequestUser,
    @Param("ticketId") ticketId: string,
    @Body() body: { decision: "APPROVE" | "REJECT"; note?: string },
  ) {
    return this.approvalsService.decide(user, ticketId, body);
  }
}
