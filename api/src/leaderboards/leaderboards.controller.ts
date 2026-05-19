import { Controller, Get, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { LeaderboardsService } from "./leaderboards.service.ts";

@Controller("leaderboards")
export class LeaderboardsController {
  constructor(private readonly leaderboardsService: LeaderboardsService) {}

  @Get("latest")
  @Permissions("leaderboard:read")
  getLatest(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      classId: string;
      seasonId: string;
      boardType: "CLASS_SEASON_STAR" | "CLASS_SEASON_GROWTH" | "CLASS_SEASON_RANK_SCORE";
      periodKey: string;
      limit?: number;
    },
  ) {
    return this.leaderboardsService.getLatest(user, query);
  }
}
