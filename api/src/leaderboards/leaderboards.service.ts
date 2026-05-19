import { Injectable, NotFoundException } from "@nestjs/common";

import type { LeaderboardSnapshotSummary } from "../../../shared-contracts/src/index.ts";
import { requiredIdString } from "../common/serializers.ts";
import { RedisService } from "../cache/redis.service.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";

@Injectable()
export class LeaderboardsService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly redis: RedisService,
    private readonly accountScopeService: AccountScopeService,
  ) {}

  async getLatest(
    user: RequestUser,
    query: {
      classId: string;
      seasonId: string;
      boardType: "CLASS_SEASON_STAR" | "CLASS_SEASON_GROWTH" | "CLASS_SEASON_RANK_SCORE";
      periodKey: string;
      limit?: number;
    },
  ): Promise<LeaderboardSnapshotSummary> {
    await this.accountScopeService.assertCanAccessClass(user, query.classId);
    const limit = Math.min(100, Math.max(1, query.limit ?? 20));
    const cacheKey = `leaderboard:${query.classId}:${query.seasonId}:${query.boardType}:${query.periodKey}:${limit}`;
    const cached = await this.redis.getJson<LeaderboardSnapshotSummary>(cacheKey);
    if (cached) {
      return cached;
    }

    const snapshot = await this.prisma.leaderboardSnapshot.findFirst({
      where: {
        classId: BigInt(query.classId),
        seasonId: BigInt(query.seasonId),
        boardType: query.boardType,
        periodKey: query.periodKey,
        status: "READY",
      },
      include: {
        entries: {
          include: {
            student: true,
          },
          orderBy: [{ rankPosition: "asc" }],
          take: limit,
        },
      },
      orderBy: [{ version: "desc" }, { snapshotAt: "desc" }],
    });

    if (!snapshot) {
      throw new NotFoundException("leaderboard snapshot not found");
    }

    const response: LeaderboardSnapshotSummary = {
      snapshotId: requiredIdString(snapshot.id),
      seasonId: requiredIdString(snapshot.seasonId),
      classId: requiredIdString(snapshot.classId),
      boardType: snapshot.boardType,
      periodKey: snapshot.periodKey,
      version: snapshot.version,
      totalParticipants: snapshot.totalParticipants,
      snapshotAt: snapshot.snapshotAt.toISOString(),
      entries: snapshot.entries.map((entry) => ({
        rankPosition: entry.rankPosition,
        studentId: requiredIdString(entry.studentId),
        studentName: entry.student.realName,
        studentSeasonId: requiredIdString(entry.studentSeasonId),
        scoreValue: entry.scoreValue,
        starBalance: entry.starBalance,
        growthValue: entry.growthValue,
        lotteryTicket: entry.lotteryTicket,
        rankScore: entry.rankScore,
        deltaRank: entry.deltaRank ?? undefined,
      })),
    };

    await this.redis.setJson(cacheKey, response, 60);
    return response;
  }

  async invalidateByScope(classId: string, seasonId: string) {
    await this.redis.deletePattern(`leaderboard:${classId}:${seasonId}:*`);
  }
}
