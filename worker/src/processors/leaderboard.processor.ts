import type { PrismaClient } from "@prisma/client";

import type { LeaderboardType } from "../../../shared-contracts/src/index.ts";
import { buildLeaderboardEntries } from "../../../api/src/domain/leaderboard.ts";

const boardTypes: LeaderboardType[] = [
  "CLASS_SEASON_STAR",
  "CLASS_SEASON_GROWTH",
  "CLASS_SEASON_RANK_SCORE",
];

export async function rebuildLeaderboardsForScope(
  prisma: PrismaClient,
  input: { classId: bigint; seasonId: bigint; periodKey: string },
) {
  const rows = await prisma.studentSeason.findMany({
    where: {
      classId: input.classId,
      seasonId: input.seasonId,
    },
    include: {
      student: true,
    },
  });

  const previousSnapshots = await prisma.leaderboardSnapshot.findMany({
    where: {
      classId: input.classId,
      seasonId: input.seasonId,
      periodKey: input.periodKey,
      status: "READY",
    },
    include: {
      entries: true,
    },
    orderBy: [{ version: "desc" }],
  });

  for (const boardType of boardTypes) {
    const previous = previousSnapshots.find((snapshot) => snapshot.boardType === boardType);
    const nextVersion = (previous?.version ?? 0) + 1;
    const entries = buildLeaderboardEntries(
      boardType,
      rows.map((row) => ({
        studentSeasonId: String(row.id),
        studentId: String(row.studentId),
        classId: String(row.classId ?? input.classId),
        studentName: row.student.realName,
        starBalance: row.currentStarBalance,
        growthValueBalance: row.currentGrowthValueBalance,
        lotteryTicketBalance: row.currentLotteryTicketBalance,
        rankScore: row.currentRankScore,
      })),
      previous?.entries.map((entry) => ({
        studentId: String(entry.studentId),
        rankPosition: entry.rankPosition,
      })) ?? [],
    );

    await prisma.$transaction(async (tx) => {
      const snapshot = await tx.leaderboardSnapshot.create({
        data: {
          seasonId: input.seasonId,
          classId: input.classId,
          boardType,
          periodKey: input.periodKey,
          version: nextVersion,
          status: "BUILDING",
          totalParticipants: entries.length,
          snapshotAt: new Date(),
        },
      });

      if (entries.length > 0) {
        await tx.leaderboardSnapshotEntry.createMany({
          data: entries.map((entry) => ({
            snapshotId: snapshot.id,
            studentSeasonId: BigInt(entry.studentSeasonId),
            classId: BigInt(entry.classId),
            studentId: BigInt(entry.studentId),
            rankPosition: entry.rankPosition,
            scoreValue: entry.scoreValue,
            starBalance: entry.starBalance,
            growthValue: entry.growthValue,
            lotteryTicket: entry.lotteryTicket,
            rankScore: entry.rankScore,
            deltaRank: entry.deltaRank,
          })),
        });
      }

      await tx.leaderboardSnapshot.update({
        where: { id: snapshot.id },
        data: {
          status: "READY",
        },
      });
    });
  }
}
