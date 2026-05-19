import test from "node:test";
import assert from "node:assert/strict";

import { resolveApprovalTransition } from "../src/domain/approval-flow.ts";
import {
  buildCoffeePricingSummary,
  centsToMoney,
  moneyToCents,
  resolveCoffeeOrderTransition,
  resolveCoffeeRefundState,
} from "../src/domain/coffee.ts";
import { buildLeaderboardEntries } from "../src/domain/leaderboard.ts";
import { resolvePagination, toPagedResponse } from "../src/domain/pagination.ts";
import { resolvePermissions, resolvePrimaryRole } from "../src/domain/rbac.ts";
import { buildSettlementDraft, invertSettlementDelta } from "../src/domain/settlement.ts";

test("rbac resolves primary role and merged permissions", () => {
  const roles = ["PARENT", "TEACHER"] as const;
  const permissions = resolvePermissions([...roles]);
  assert.equal(resolvePrimaryRole([...roles]), "TEACHER");
  assert.ok(permissions.includes("task:assign-school"));
  assert.ok(permissions.includes("reward:redeem"));
  assert.ok(permissions.includes("approval:read"));

  const adminPermissions = resolvePermissions(["ADMIN"]);
  assert.ok(adminPermissions.includes("coffee:order:write"));
});

test("coffee pricing summary accumulates base and spec amounts", () => {
  const summary = buildCoffeePricingSummary([
    {
      quantity: 2,
      basePriceCents: 1500,
      selectionPriceCents: [200, 100],
    },
    {
      quantity: 1,
      basePriceCents: 2200,
      selectionPriceCents: [],
    },
  ]);

  assert.deepEqual(summary, {
    itemCount: 3,
    subtotalAmountCents: 5200,
    specAmountCents: 600,
    totalAmountCents: 5800,
  });
  assert.equal(moneyToCents("58.00"), 5800);
  assert.equal(centsToMoney(5800), "58.00");
});

test("coffee order transition only allows waiting -> preparing -> completed", () => {
  assert.doesNotThrow(() => resolveCoffeeOrderTransition("WAITING_PREPARATION", "PREPARING"));
  assert.doesNotThrow(() => resolveCoffeeOrderTransition("PREPARING", "COMPLETED"));
  assert.throws(() => resolveCoffeeOrderTransition("COMPLETED", "PREPARING"));
  assert.throws(() => resolveCoffeeOrderTransition("WAITING_PREPARATION", "COMPLETED"));
});

test("coffee refund state distinguishes partial and full refund", () => {
  assert.deepEqual(
    resolveCoffeeRefundState({
      paidAmountCents: 3000,
      refundedAmountCents: 0,
      currentOrderStatus: "COMPLETED",
      refundAmountCents: 1000,
    }),
    {
      nextRefundedAmountCents: 1000,
      paymentStatus: "PARTIALLY_REFUNDED",
      refundStatus: "PARTIAL",
      orderStatus: "COMPLETED",
      fullyRefunded: false,
    },
  );

  assert.deepEqual(
    resolveCoffeeRefundState({
      paidAmountCents: 3000,
      refundedAmountCents: 1000,
      currentOrderStatus: "COMPLETED",
      refundAmountCents: 2000,
    }),
    {
      nextRefundedAmountCents: 3000,
      paymentStatus: "REFUNDED",
      refundStatus: "FULL",
      orderStatus: "REFUNDED",
      fullyRefunded: true,
    },
  );
});

test("pagination normalizes values", () => {
  const resolved = resolvePagination({ page: 0, pageSize: 999, sortBy: "createdAt", sortDir: "ASC" }, {
    maxPageSize: 100,
    allowedSortBy: ["createdAt"],
  });
  assert.deepEqual(resolved, {
    page: 1,
    pageSize: 100,
    skip: 0,
    take: 100,
    sortBy: "createdAt",
    sortDir: "ASC",
  });
  assert.equal(toPagedResponse(resolved, 150, new Array(100).fill(0)).hasMore, true);
});

test("approval flow maps task and reward decisions", () => {
  assert.deepEqual(resolveApprovalTransition("TASK_SUBMISSION", "APPROVE"), {
    ticketStatus: "APPROVED",
    submissionStatus: "APPROVED",
    createsSettlement: true,
    createsNotification: true,
  });
  assert.deepEqual(resolveApprovalTransition("REWARD_ORDER", "REJECT"), {
    ticketStatus: "REJECTED",
    rewardOrderStatus: "REJECTED",
    createsSettlement: false,
    createsNotification: true,
  });
});

test("settlement draft applies and inverts balances", () => {
  const draft = buildSettlementDraft(
    "TASK_APPROVAL",
    { starBalance: 10, lotteryTicketBalance: 1, growthValueBalance: 20, rankScore: 30 },
    { starDelta: 5, lotteryTicketDelta: 1, growthValueDelta: 10, rankScoreDelta: 8 },
  );

  assert.deepEqual(draft.nextBalances, {
    starBalance: 15,
    lotteryTicketBalance: 2,
    growthValueBalance: 30,
    rankScore: 38,
  });
  assert.equal(draft.ledgerEntries.length, 4);
  assert.deepEqual(invertSettlementDelta(draft.delta), {
    starDelta: -5,
    lotteryTicketDelta: -1,
    growthValueDelta: -10,
    rankScoreDelta: -8,
  });
});

test("leaderboard entries sort by selected score and delta rank", () => {
  const entries = buildLeaderboardEntries(
    "CLASS_SEASON_STAR",
    [
      {
        studentSeasonId: "1",
        studentId: "5001",
        classId: "4201",
        studentName: "陈小阳",
        starBalance: 26,
        growthValueBalance: 70,
        lotteryTicketBalance: 3,
        rankScore: 82,
      },
      {
        studentSeasonId: "2",
        studentId: "5002",
        classId: "4201",
        studentName: "陈小雨",
        starBalance: 18,
        growthValueBalance: 80,
        lotteryTicketBalance: 2,
        rankScore: 65,
      },
    ],
    [{ studentId: "5002", rankPosition: 1 }],
  );

  assert.equal(entries[0].studentId, "5001");
  assert.equal(entries[1].deltaRank, -1);
});
