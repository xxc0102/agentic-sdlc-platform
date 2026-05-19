import { Worker } from "bullmq";

import type { QueueJobPayload, QueueName } from "../../shared-contracts/src/index.ts";
import { deleteByPattern, getRedis } from "./redis.ts";
import { prisma } from "./prisma.ts";
import { rebuildLeaderboardsForScope } from "./processors/leaderboard.processor.ts";
import { dispatchNotificationSideEffects } from "./processors/notification.processor.ts";
import { processApprovalFollowup } from "./processors/approval-followup.processor.ts";

function createWorker(name: QueueName, handler: (payload: QueueJobPayload) => Promise<unknown>) {
  const connection = getRedis();
  if (!connection) {
    throw new Error("REDIS_URL is required for worker startup");
  }
  return new Worker<QueueJobPayload>(
    name,
    async (job) => handler(job.data),
    {
      connection,
      concurrency: Number(process.env.WORKER_CONCURRENCY ?? 5),
    },
  );
}

async function handleApprovalFollowup(payload: QueueJobPayload) {
  const result = await processApprovalFollowup(prisma, payload);
  if (result.needsLeaderboardRebuild && result.classId && payload.seasonId) {
    await deleteByPattern(`leaderboard:${result.classId}:${payload.seasonId}:*`);
    await rebuildLeaderboardsForScope(prisma, {
      classId: BigInt(result.classId),
      seasonId: BigInt(payload.seasonId),
      periodKey: new Date().toISOString().slice(0, 10),
    });
  }
  return result;
}

async function handleLeaderboardRebuild(payload: QueueJobPayload) {
  if (!payload.classId || !payload.seasonId) {
    return { skipped: true };
  }
  await deleteByPattern(`leaderboard:${payload.classId}:${payload.seasonId}:*`);
  await rebuildLeaderboardsForScope(prisma, {
    classId: BigInt(payload.classId),
    seasonId: BigInt(payload.seasonId),
    periodKey: new Date().toISOString().slice(0, 10),
  });
  return { rebuilt: true };
}

async function handleNotificationDispatch(payload: QueueJobPayload) {
  return dispatchNotificationSideEffects(prisma, payload);
}

export function startWorkers() {
  return [
    createWorker("approval-followup", handleApprovalFollowup),
    createWorker("leaderboard-rebuild", handleLeaderboardRebuild),
    createWorker("notification-dispatch", handleNotificationDispatch),
  ];
}

if (process.env.START_WORKER === "true") {
  startWorkers();
}
