import { Queue } from "bullmq";

import type { QueueJobPayload, QueueName } from "../../shared-contracts/src/index.ts";
import { getRedis } from "./redis.ts";

const queues = new Map<QueueName, Queue<QueueJobPayload>>();

export function getQueue(name: QueueName) {
  const existing = queues.get(name);
  if (existing) {
    return existing;
  }
  const connection = getRedis();
  if (!connection) {
    throw new Error("REDIS_URL is required for BullMQ queue usage");
  }
  const queue = new Queue<QueueJobPayload>(name, { connection });
  queues.set(name, queue);
  return queue;
}

export async function enqueueJob(payload: QueueJobPayload) {
  const queue = getQueue(payload.queueName);
  return queue.add(
    `${payload.eventType}:${payload.aggregateId}`,
    payload,
    {
      removeOnComplete: 500,
      removeOnFail: 1000,
      attempts: 5,
      backoff: {
        type: "exponential",
        delay: 1_000,
      },
    },
  );
}
