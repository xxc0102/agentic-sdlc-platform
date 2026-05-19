import type { EventType, QueueJobPayload, QueueName } from "../../../shared-contracts/src/index.ts";

const queueRouteMap: Record<EventType, QueueName> = {
  "task.submission.pending_review": "notification-dispatch",
  "task.submission.approved": "approval-followup",
  "task.submission.rejected": "notification-dispatch",
  "reward.order.pending_review": "notification-dispatch",
  "reward.order.approved": "approval-followup",
  "reward.order.rejected": "notification-dispatch",
  "leaderboard.rebuild.requested": "leaderboard-rebuild",
  "notification.dispatch.requested": "notification-dispatch",
};

export function routeEventToQueue(
  eventType: EventType,
  aggregateId: string,
  payload: Omit<QueueJobPayload, "queueName" | "eventType" | "aggregateId">,
): QueueJobPayload {
  return compactUndefined({
    queueName: queueRouteMap[eventType],
    eventType,
    aggregateId,
    ...payload,
  }) as QueueJobPayload;
}

function compactUndefined<T extends Record<string, unknown>>(value: T) {
  return Object.fromEntries(Object.entries(value).filter(([, entry]) => entry !== undefined));
}
