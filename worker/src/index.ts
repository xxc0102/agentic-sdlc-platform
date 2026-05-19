import { prisma } from "./prisma.ts";
import { dispatchPendingOutboxBatch } from "./processors/outbox.processor.ts";
import { startWorkers } from "./worker.ts";

async function bootstrap() {
  startWorkers();
  const intervalMs = Number(process.env.OUTBOX_POLL_INTERVAL_MS ?? 3_000);

  const tick = async () => {
    try {
      await dispatchPendingOutboxBatch(prisma);
    } catch (error) {
      console.error("[worker] outbox dispatch failed", error);
    }
  };

  await tick();
  setInterval(tick, intervalMs);
}

if (process.env.START_WORKER !== "false") {
  void bootstrap();
}
