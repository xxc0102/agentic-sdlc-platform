import test from "node:test";
import assert from "node:assert/strict";

import { buildLeaderboardEntries } from "../../api/src/domain/leaderboard.ts";

test("worker leaderboard logic preserves ranking order", () => {
  const entries = buildLeaderboardEntries("CLASS_SEASON_RANK_SCORE", [
    {
      studentSeasonId: "6101",
      studentId: "5001",
      classId: "4201",
      studentName: "陈小阳",
      starBalance: 26,
      growthValueBalance: 70,
      lotteryTicketBalance: 3,
      rankScore: 82,
    },
    {
      studentSeasonId: "6102",
      studentId: "5002",
      classId: "4201",
      studentName: "陈小雨",
      starBalance: 18,
      growthValueBalance: 55,
      lotteryTicketBalance: 2,
      rankScore: 65,
    },
  ]);

  assert.equal(entries[0].studentId, "5001");
  assert.equal(entries[0].rankPosition, 1);
  assert.equal(entries[1].rankPosition, 2);
});
