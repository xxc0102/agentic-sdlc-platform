import type { QueueJobPayload } from "../../../shared-contracts/src/index.ts";
import { routeEventToQueue } from "../../../api/src/domain/outbox.ts";

export interface OutboxRecordInput {
  id: string;
  eventType: QueueJobPayload["eventType"];
  aggregateId: string;
  payload: Record<string, unknown>;
}

export function buildQueueJobFromOutbox(event: OutboxRecordInput): QueueJobPayload {
  return routeEventToQueue(event.eventType, event.aggregateId, {
    ticketId: stringValue(event.payload.ticketId),
    rewardOrderId: stringValue(event.payload.rewardOrderId),
    notificationId: stringValue(event.payload.notificationId),
    studentId: stringValue(event.payload.studentId),
    classId: stringValue(event.payload.classId),
    seasonId: stringValue(event.payload.seasonId),
  });
}

function stringValue(value: unknown) {
  return typeof value === "string" ? value : undefined;
}
