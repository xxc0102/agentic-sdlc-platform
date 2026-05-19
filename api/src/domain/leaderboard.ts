import type { LeaderboardType } from "../../../shared-contracts/src/index.ts";

export interface LeaderboardStudentSeason {
  studentSeasonId: string;
  studentId: string;
  classId: string;
  studentName: string;
  starBalance: number;
  growthValueBalance: number;
  lotteryTicketBalance: number;
  rankScore: number;
}

export interface LeaderboardPreviousRank {
  studentId: string;
  rankPosition: number;
}

export interface LeaderboardEntryDraft {
  rankPosition: number;
  studentSeasonId: string;
  studentId: string;
  classId: string;
  studentName: string;
  scoreValue: number;
  starBalance: number;
  growthValue: number;
  lotteryTicket: number;
  rankScore: number;
  deltaRank: number;
}

export function pickLeaderboardScore(boardType: LeaderboardType, row: LeaderboardStudentSeason): number {
  if (boardType === "CLASS_SEASON_GROWTH") {
    return row.growthValueBalance;
  }
  if (boardType === "CLASS_SEASON_RANK_SCORE") {
    return row.rankScore;
  }
  return row.starBalance;
}

export function buildLeaderboardEntries(
  boardType: LeaderboardType,
  rows: LeaderboardStudentSeason[],
  previousRanks: LeaderboardPreviousRank[] = [],
): LeaderboardEntryDraft[] {
  const rankMap = new Map(previousRanks.map((item) => [item.studentId, item.rankPosition]));

  return [...rows]
    .sort((left, right) => {
      const scoreDiff = pickLeaderboardScore(boardType, right) - pickLeaderboardScore(boardType, left);
      if (scoreDiff !== 0) {
        return scoreDiff;
      }
      const rankScoreDiff = right.rankScore - left.rankScore;
      if (rankScoreDiff !== 0) {
        return rankScoreDiff;
      }
      return left.studentId.localeCompare(right.studentId);
    })
    .map((row, index) => {
      const rankPosition = index + 1;
      const previousRank = rankMap.get(row.studentId);
      return {
        rankPosition,
        studentSeasonId: row.studentSeasonId,
        studentId: row.studentId,
        classId: row.classId,
        studentName: row.studentName,
        scoreValue: pickLeaderboardScore(boardType, row),
        starBalance: row.starBalance,
        growthValue: row.growthValueBalance,
        lotteryTicket: row.lotteryTicketBalance,
        rankScore: row.rankScore,
        deltaRank: previousRank ? previousRank - rankPosition : 0,
      };
    });
}
