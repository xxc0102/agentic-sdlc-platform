import type {
  CoffeeOrderRefundStatus,
  CoffeeOrderStatus,
  CoffeePaymentStatus,
} from "../../../shared-contracts/src/index.ts";

function normalizeMoneyString(value: string) {
  const trimmed = value.trim();
  if (!/^-?\d+(\.\d{1,2})?$/.test(trimmed)) {
    throw new Error(`invalid money value: ${value}`);
  }
  return trimmed;
}

export function moneyToCents(value: string | number | { toString(): string }) {
  const normalized = normalizeMoneyString(String(value));
  const negative = normalized.startsWith("-");
  const [whole, fraction = ""] = normalized.replace("-", "").split(".");
  const cents = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  return negative ? -cents : cents;
}

export function centsToMoney(cents: number) {
  const negative = cents < 0 ? "-" : "";
  const absolute = Math.abs(cents);
  const whole = Math.trunc(absolute / 100);
  const fraction = String(absolute % 100).padStart(2, "0");
  return `${negative}${whole}.${fraction}`;
}

export function buildCoffeePricingSummary(
  items: Array<{
    quantity: number;
    basePriceCents: number;
    selectionPriceCents: number[];
  }>,
) {
  let itemCount = 0;
  let subtotalAmountCents = 0;
  let specAmountCents = 0;

  for (const item of items) {
    itemCount += item.quantity;
    subtotalAmountCents += item.basePriceCents * item.quantity;
    specAmountCents += item.selectionPriceCents.reduce((sum, current) => sum + current, 0) * item.quantity;
  }

  return {
    itemCount,
    subtotalAmountCents,
    specAmountCents,
    totalAmountCents: subtotalAmountCents + specAmountCents,
  };
}

export function resolveCoffeeOrderTransition(
  currentStatus: CoffeeOrderStatus,
  nextStatus: "PREPARING" | "COMPLETED",
) {
  if (nextStatus === "PREPARING" && currentStatus !== "WAITING_PREPARATION") {
    throw new Error("order cannot enter preparing from current status");
  }
  if (nextStatus === "COMPLETED" && currentStatus !== "PREPARING") {
    throw new Error("order cannot complete from current status");
  }
}

export function resolveCoffeeRefundState(input: {
  paidAmountCents: number;
  refundedAmountCents: number;
  currentOrderStatus: CoffeeOrderStatus;
  refundAmountCents: number;
}) {
  const nextRefundedAmountCents = input.refundedAmountCents + input.refundAmountCents;
  if (input.refundAmountCents <= 0) {
    throw new Error("refund amount must be positive");
  }
  if (nextRefundedAmountCents > input.paidAmountCents) {
    throw new Error("refund amount exceeds paid amount");
  }

  const fullyRefunded = nextRefundedAmountCents === input.paidAmountCents;
  const paymentStatus: CoffeePaymentStatus = fullyRefunded ? "REFUNDED" : "PARTIALLY_REFUNDED";
  const refundStatus: CoffeeOrderRefundStatus = fullyRefunded ? "FULL" : "PARTIAL";
  const orderStatus: CoffeeOrderStatus = fullyRefunded ? "REFUNDED" : input.currentOrderStatus;

  return {
    nextRefundedAmountCents,
    paymentStatus,
    refundStatus,
    orderStatus,
    fullyRefunded,
  };
}
