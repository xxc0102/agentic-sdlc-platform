import test from "node:test";
import assert from "node:assert/strict";

import {
  accountRoleValues,
  approvalDecisionValues,
  coffeeOrderStatusValues,
  pagedSchema,
  sharedComponentSchemas,
} from "../src/index.ts";

test("core enums expose expected values", () => {
  assert.deepEqual(accountRoleValues, ["PARENT", "TEACHER", "ADMIN", "STUDENT"]);
  assert.deepEqual(approvalDecisionValues, ["APPROVE", "REJECT"]);
  assert.deepEqual(coffeeOrderStatusValues, [
    "WAITING_PREPARATION",
    "PREPARING",
    "COMPLETED",
    "CANCELLED",
    "REFUNDED",
  ]);
});

test("paged schema contains unified pagination envelope", () => {
  const schema = pagedSchema("#/components/schemas/TaskAssignmentSummary") as {
    required: string[];
    properties: Record<string, unknown>;
  };

  assert.deepEqual(schema.required, ["page", "pageSize", "total", "hasMore", "items"]);
  assert.ok(schema.properties.items);
});

test("shared component schemas include auth and reward contracts", () => {
  assert.ok(sharedComponentSchemas.AuthTokenBundle);
  assert.ok(sharedComponentSchemas.CreateRewardOrderRequest);
  assert.ok(sharedComponentSchemas.PagedNotificationSummary);
  assert.ok(sharedComponentSchemas.CoffeeOrderSummary);
  assert.ok(sharedComponentSchemas.PagedCoffeeProductSummary);
});
