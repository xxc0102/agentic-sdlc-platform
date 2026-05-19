function timestampFragment(date = new Date()) {
  const year = date.getUTCFullYear();
  const month = String(date.getUTCMonth() + 1).padStart(2, "0");
  const day = String(date.getUTCDate()).padStart(2, "0");
  const hours = String(date.getUTCHours()).padStart(2, "0");
  const minutes = String(date.getUTCMinutes()).padStart(2, "0");
  const seconds = String(date.getUTCSeconds()).padStart(2, "0");
  return `${year}${month}${day}${hours}${minutes}${seconds}`;
}

function randomFragment(length = 4) {
  return Math.random().toString().slice(2, 2 + length).padEnd(length, "0");
}

export function generateTicketNo(prefix = "AT") {
  return `${prefix}${timestampFragment()}${randomFragment()}`;
}

export function generateSettlementNo(prefix = "GS") {
  return `${prefix}${timestampFragment()}${randomFragment()}`;
}

export function generateRewardOrderNo(prefix = "RO") {
  return `${prefix}${timestampFragment()}${randomFragment()}`;
}

export function generateCoffeeOrderNo(prefix = "CO") {
  return `${prefix}${timestampFragment()}${randomFragment()}`;
}

export function generateCoffeeRefundNo(prefix = "CR") {
  return `${prefix}${timestampFragment()}${randomFragment()}`;
}

export function generateCoffeeTransactionNo(prefix = "CP") {
  return `${prefix}${timestampFragment()}${randomFragment(6)}`;
}
