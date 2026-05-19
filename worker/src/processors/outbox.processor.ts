import type { PrismaClient } from "@prisma/client";

import { buildQueueJobFromOutbox } from "./outbox-router.ts";

async function defaultEnqueueJob(payload: ReturnType<typeof buildQueueJobFromOutbox>) {
  const { enqueueJob } = await import("../queues.ts");
  return enqueueJob(payload);
}

export async function dispatchPendingOutboxBatch(
  prisma: PrismaClient,
  limit = 50,
  enqueue = defaultEnqueueJob,
) {
  const events = await prisma.domainEventOutbox.findMany({
    where: {
      status: {
        in: ["PENDING", "FAILED"],
      },
      availableAt: {
        lte: new Date(),
      },
    },
    orderBy: [{ availableAt: "asc" }, { id: "asc" }],
    take: limit,
  });

  for (const event of events) {
    await prisma.domainEventOutbox.update({
      where: { id: event.id },
      data: {
        status: "PROCESSING",
      },
    });

    try {
      const payload = buildQueueJobFromOutbox({
        id: String(event.id),
        eventType: event.eventType as never,
        aggregateId: event.aggregateId,
        payload: (event.payloadJson as Record<string, unknown>) ?? {},
      });
      await enqueue(payload);
      await prisma.domainEventOutbox.update({
        where: { id: event.id },
        data: {
          status: "SUCCEEDED",
          processedAt: new Date(),
          retryCount: { increment: 1 },
          lastError: null,
        },
      });
    } catch (error) {
      const nextRetryCount = event.retryCount + 1;
      await prisma.domainEventOutbox.update({
        where: { id: event.id },
        data: {
          status: nextRetryCount >= 10 ? "DEAD" : "FAILED",
          retryCount: nextRetryCount,
          availableAt: new Date(Date.now() + Math.min(5 * 60_000, 2 ** nextRetryCount * 1000)),
          lastError: String(error).slice(0, 255),
        },
      });
    }
  }

  return events.length;
}
