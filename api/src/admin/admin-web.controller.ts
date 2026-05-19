import { Body, Controller, Get, Param, Post, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { ok } from "../common/api-response.ts";
import type { AdminWebActionPayload, AdminWebPaginationQuery } from "./admin-web.types.ts";
import { AdminWebService } from "./admin-web.service.ts";

@Controller("api/admin")
export class AdminWebController {
  constructor(private readonly adminWebService: AdminWebService) {}

  @Get(":domain")
  async list(
    @CurrentUser() user: RequestUser,
    @Param("domain") domain: string,
    @Query() query: AdminWebPaginationQuery,
  ) {
    return ok(await this.adminWebService.list(user, domain, query));
  }

  @Get(":domain/overview")
  async overview(
    @CurrentUser() user: RequestUser,
    @Param("domain") domain: string,
    @Query() query: AdminWebPaginationQuery,
  ) {
    return ok(await this.adminWebService.overview(user, domain, query));
  }

  @Get(":domain/:id")
  async detail(
    @CurrentUser() user: RequestUser,
    @Param("domain") domain: string,
    @Param("id") id: string,
  ) {
    return ok(await this.adminWebService.detail(user, domain, id));
  }

  @Post(":domain/:action")
  async action(
    @CurrentUser() user: RequestUser,
    @Param("domain") domain: string,
    @Param("action") action: string,
    @Body() body: AdminWebActionPayload,
  ) {
    return ok(await this.adminWebService.action(user, domain, action, body));
  }
}
