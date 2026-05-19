import { Controller, Get, Query } from "@nestjs/common";

import { AuthService } from "../auth/auth.service.ts";
import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";

@Controller("parent")
export class ParentController {
  constructor(private readonly authService: AuthService) {}

  @Get("home")
  @Permissions("parent:self")
  getHome(@CurrentUser() user: RequestUser, @Query("studentId") studentId?: string) {
    return this.authService.getParentHome(user, studentId);
  }

  @Get("children")
  @Permissions("parent:children:read")
  getChildren(@CurrentUser() user: RequestUser) {
    return this.authService.getParentChildren(user);
  }
}
