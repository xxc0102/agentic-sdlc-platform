import { Body, Controller, Get, Post } from "@nestjs/common";

import { ok } from "../common/api-response.ts";
import { CurrentUser } from "../security/current-user.decorator.ts";
import { Public } from "../security/public.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AdminCompatService } from "./admin-compat.service.ts";

@Controller("api")
export class AdminAuthController {
  constructor(private readonly adminCompatService: AdminCompatService) {}

  @Post("auth/login")
  @Public()
  async login(@Body() body: { userName?: string; password?: string }) {
    const data = await this.adminCompatService.login(body);
    return ok(data, "login success");
  }

  @Get("user/info")
  async info(@CurrentUser() user: RequestUser) {
    return ok(await this.adminCompatService.getUserInfo(user));
  }

  @Get("v3/system/menus")
  async menus(@CurrentUser() user: RequestUser) {
    return ok(await this.adminCompatService.getMenuList(user));
  }
}
