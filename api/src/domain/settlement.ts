import type { GrowthSourceType } from "../../../shared-contracts/src/index.ts";

export interface StudentSeasonBalances {
  starBalance: number;
  lotteryTicketBalance: number;
  growthValueBalance: number;
  rankScore: number;
}

export interface SettlementDelta {
  starDelta: number;
  lotteryTicketDelta: number;
  growthValueDelta: number;
  rankScoreDelta: number;
}

export interface LedgerEntryDraft {
  assetType: "STAR" | "LOTTERY_TICKET" | "GROWTH_VALUE" | "RANK_SCORE";
  deltaValue: number;
  balanceBefore: number;
  balanceAfter: number;
}

export interface SettlementDraft {
  sourceType: GrowthSourceType;
  delta: SettlementDelta;
  nextBalances: StudentSeasonBalances;
  ledgerEntries: LedgerEntryDraft[];
}

export function buildSettlementDraft(
  sourceType: GrowthSourceType,
  current: StudentSeasonBalances,
  delta: SettlementDelta,
): SettlementDraft {
  const nextBalances = {
    starBalance: current.starBalance + delta.starDelta,
    lotteryTicketBalance: current.lotteryTicketBalance + delta.lotteryTicketDelta,
    growthValueBalance: current.growthValueBalance + delta.growthValueDelta,
    rankScore: current.rankScore + delta.rankScoreDelta,
  };

  if (Object.values(nextBalances).some((value) => value < 0)) {
    throw new Error("settlement would produce negative balances");
  }

  const ledgerEntries: LedgerEntryDraft[] = [
    {
      assetType: "STAR",
      deltaValue: delta.starDelta,
      balanceBefore: current.starBalance,
      balanceAfter: nextBalances.starBalance,
    },
    {
      assetType: "LOTTERY_TICKET",
      deltaValue: delta.lotteryTicketDelta,
      balanceBefore: current.lotteryTicketBalance,
      balanceAfter: nextBalances.lotteryTicketBalance,
    },
    {
      assetType: "GROWTH_VALUE",
      deltaValue: delta.growthValueDelta,
      balanceBefore: current.growthValueBalance,
      balanceAfter: nextBalances.growthValueBalance,
    },
    {
      assetType: "RANK_SCORE",
      deltaValue: delta.rankScoreDelta,
      balanceBefore: current.rankScore,
      balanceAfter: nextBalances.rankScore,
    },
  ].filter((entry) => entry.deltaValue !== 0);

  return {
    sourceType,
    delta,
    nextBalances,
    ledgerEntries,
  };
}

export function invertSettlementDelta(delta: SettlementDelta): SettlementDelta {
  return {
    starDelta: -delta.starDelta,
    lotteryTicketDelta: -delta.lotteryTicketDelta,
    growthValueDelta: -delta.growthValueDelta,
    rankScoreDelta: -delta.rankScoreDelta,
  };
}
