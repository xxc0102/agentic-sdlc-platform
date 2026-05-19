import { BadRequestException } from "@nestjs/common";

export interface RewardRedeemInput {
  rewardType: "VIRTUAL" | "PHYSICAL" | "FAMILY_PROMISE";
  priceStar: number;
  priceLotteryTicket: number;
  priceGrowthValue: number;
  stockTotal?: number | null;
  stockLocked: number;
  stockUsed: number;
  perChildLimit?: number | null;
  existingOrderCount: number;
  requiresShipping: boolean;
  requiresPromiseNote: boolean;
  promiseNote?: string;
  shippingAddress?: Record<string, unknown>;
  currentBalances: {
    starBalance: number;
    lotteryTicketBalance: number;
    growthValueBalance: number;
  };
}

export function validateRewardRedemption(input: RewardRedeemInput) {
  if (input.currentBalances.starBalance < input.priceStar) {
    throw new BadRequestException("insufficient star balance");
  }
  if (input.currentBalances.lotteryTicketBalance < input.priceLotteryTicket) {
    throw new BadRequestException("insufficient lottery ticket balance");
  }
  if (input.currentBalances.growthValueBalance < input.priceGrowthValue) {
    throw new BadRequestException("insufficient growth value balance");
  }
  if (
    typeof input.perChildLimit === "number" &&
    input.perChildLimit > 0 &&
    input.existingOrderCount >= input.perChildLimit
  ) {
    throw new BadRequestException("reward per-child limit exceeded");
  }
  if (typeof input.stockTotal === "number") {
    const remaining = input.stockTotal - input.stockLocked - input.stockUsed;
    if (remaining <= 0) {
      throw new BadRequestException("reward stock exhausted");
    }
  }
  if (input.requiresShipping && !input.shippingAddress) {
    throw new BadRequestException("shipping address is required");
  }
  if (input.requiresPromiseNote && !input.promiseNote) {
    throw new BadRequestException("promise note is required");
  }
}

export function rewardSettlementDelta(input: RewardRedeemInput) {
  return {
    starDelta: -input.priceStar,
    lotteryTicketDelta: -input.priceLotteryTicket,
    growthValueDelta: -input.priceGrowthValue,
    rankScoreDelta: 0,
  };
}

export function applyRewardStockOnCreate(stock: {
  stockTotal?: number | null;
  stockLocked: number;
  stockUsed: number;
}) {
  if (typeof stock.stockTotal !== "number") {
    return stock;
  }
  return {
    ...stock,
    stockLocked: stock.stockLocked + 1,
  };
}

export function applyRewardStockOnApprove(stock: {
  stockTotal?: number | null;
  stockLocked: number;
  stockUsed: number;
}) {
  if (typeof stock.stockTotal !== "number") {
    return stock;
  }
  return {
    ...stock,
    stockLocked: Math.max(0, stock.stockLocked - 1),
    stockUsed: stock.stockUsed + 1,
  };
}

export function applyRewardStockOnReject(stock: {
  stockTotal?: number | null;
  stockLocked: number;
  stockUsed: number;
}) {
  if (typeof stock.stockTotal !== "number") {
    return stock;
  }
  return {
    ...stock,
    stockLocked: Math.max(0, stock.stockLocked - 1),
  };
}
