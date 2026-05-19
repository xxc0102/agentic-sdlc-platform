import { Body, Controller, Get, Param, Post, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { NotificationsService } from "./notifications.service.ts";

@Controller("notifications")
export class NotificationsController {
  constructor(private readonly notificationsService: NotificationsService) {}

  @Get()
  @Permissions("notification:read")
  list(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      studentId?: string;
      status?: "UNREAD" | "READ" | "ARCHIVED";
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.notificationsService.list(user, query);
  }

  @Post(":notificationId/read")
  @Permissions("notification:read")
  markRead(@CurrentUser() user: RequestUser, @Param("notificationId") notificationId: string) {
    return this.notificationsService.markRead(user, notificationId);
  }

  @Post("dispatch")
  @Permissions("notification:write")
  createBatch(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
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
    return this.notificationsService.createBatch(user, body);
  }
}
