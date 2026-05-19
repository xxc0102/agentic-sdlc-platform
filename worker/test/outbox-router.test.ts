import test from "node:test";
import assert from "node:assert/strict";

import { buildQueueJobFromOutbox } from "../src/processors/outbox-router.ts";

test("outbox router maps event to expected queue payload", () => {
  const payload = buildQueueJobFromOutbox({
    id: "1",
    eventType: "task.submission.approved",
    aggregateId: "8201",
    payload: {
      ticketId: "8201",
      studentId: "5001",
      seasonId: "6001",
    },
  });

  assert.deepEqual(payload, {
    queueName: "approval-followup",
    eventType: "task.submission.approved",
    aggregateId: "8201",
    ticketId: "8201",
    studentId: "5001",
    seasonId: "6001",
  });
});

test("outbox router forwards notification dispatch payload fields", () => {
  const payload = buildQueueJobFromOutbox({
    id: "9",
    eventType: "notification.dispatch.requested",
    aggregateId: "9901",
    payload: {
      notificationId: "9901",
      classId: "4201",
      seasonId: "6001",
    },
  });

  assert.deepEqual(payload, {
    queueName: "notification-dispatch",
    eventType: "notification.dispatch.requested",
    aggregateId: "9901",
    notificationId: "9901",
    classId: "4201",
    seasonId: "6001",
  });
});
