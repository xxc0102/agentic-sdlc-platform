import test from "node:test";
import assert from "node:assert/strict";

import { buildOpenApiDocument } from "../src/openapi.ts";

test("openapi document exposes parent platform core paths", () => {
  const document = buildOpenApiDocument() as { paths: Record<string, unknown>; components: { schemas: Record<string, unknown> } };

  for (const path of [
    "/api/auth/login",
    "/auth/login/wechat",
    "/auth/refresh",
    "/auth/uploads/sign",
    "/uploads/policy",
    "/home",
    "/parent/home",
    "/tutors",
    "/tutors/{tutorId}",
    "/needs",
    "/tasks",
    "/approvals/{ticketId}/decision",
    "/feed/posts",
    "/leaderboards/latest",
    "/knowledge/contents",
    "/orders",
    "/orders/{orderId}",
    "/orders/{orderId}/reviews",
    "/rewards/orders",
    "/rewards/orders/fulfillment",
    "/tutor-applications/me",
    "/notifications",
    "/notifications/dispatch",
    "/admin/outbox",
    "/coffee/auth/login",
    "/coffee/cashier/catalog",
    "/coffee/orders",
    "/coffee/orders/queue",
    "/coffee/orders/refund",
    "/coffee/products",
  ]) {
    assert.ok(document.paths[path], `missing path ${path}`);
  }

  assert.ok(document.components.schemas.AuthTokenBundle);
  assert.ok(document.components.schemas.ApprovalDecisionResponse);
  assert.ok(document.components.schemas.PagedRewardOrderSummary);
  assert.ok(document.components.schemas.CoffeeOrderSummary);
  assert.ok(document.components.schemas.PagedCoffeeCategorySummary);
});
