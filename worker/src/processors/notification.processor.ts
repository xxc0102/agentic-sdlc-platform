import type { PrismaClient } from "@prisma/client";

export async function dispatchNotificationSideEffects(
  prisma: PrismaClient,
  input: {
    eventType: string;
    aggregateId: string;
    ticketId?: string;
    rewardOrderId?: string;
    notificationId?: string;
    studentId?: string;
  },
) {
  const relatedNotifications = await prisma.notificationMessage.findMany({
    where: {
      OR: [
        input.notificationId ? { id: BigInt(input.notificationId) } : undefined,
        input.ticketId ? { bizType: "approval_ticket", bizId: BigInt(input.ticketId) } : undefined,
        input.rewardOrderId ? { bizType: "reward_order", bizId: BigInt(input.rewardOrderId) } : undefined,
      ].filter(Boolean) as never,
    },
  });

  if (relatedNotifications.length > 0) {
    await prisma.notificationMessage.updateMany({
      where: {
        id: {
          in: relatedNotifications.map((item) => item.id),
        },
        status: "ARCHIVED",
      },
      data: {
        status: "UNREAD",
      },
    });
  }

  return {
    dispatched: relatedNotifications.length,
    eventType: input.eventType,
    aggregateId: input.aggregateId,
  };
}
