import test from "node:test";
import assert from "node:assert/strict";

import { dispatchPendingOutboxBatch } from "../src/processors/outbox.processor.ts";

test("outbox processor retries failed events and reschedules on enqueue error", async () => {
  const updates: Array<Record<string, unknown>> = [];
  const prisma = {
    domainEventOutbox: {
      findMany: async () => [
        {
          id: 1n,
          eventType: "notification.dispatch.requested",
          aggregateId: "9101",
          payloadJson: {
            notificationId: "9101",
          },
          status: "FAILED",
          availableAt: new Date(Date.now() - 1000),
          retryCount: 2,
        },
      ],
      update: async ({ data }: { data: Record<string, unknown> }) => {
        updates.push(data);
        return {};
      },
    },
  };

  const originalRedisUrl = process.env.REDIS_URL;
  delete process.env.REDIS_URL;

  try {
    const processed = await dispatchPendingOutboxBatch(
      prisma as never,
      10,
      async () => {
        throw new Error("enqueue unavailable");
      },
    );
    assert.equal(processed, 1);
    assert.equal(updates[0]?.status, "PROCESSING");
    assert.equal(updates[1]?.status, "FAILED");
    assert.equal(updates[1]?.retryCount, 3);
    assert.ok(updates[1]?.availableAt instanceof Date);
  } finally {
    if (originalRedisUrl) {
      process.env.REDIS_URL = originalRedisUrl;
    }
  }
});
