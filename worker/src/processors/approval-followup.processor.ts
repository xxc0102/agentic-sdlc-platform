import type { PrismaClient } from "@prisma/client";

export async function processApprovalFollowup(
  prisma: PrismaClient,
  input: {
    eventType: string;
    ticketId?: string;
    rewardOrderId?: string;
    studentId?: string;
    seasonId?: string;
  },
) {
  if (input.studentId && input.seasonId) {
    const studentSeason = await prisma.studentSeason.findFirst({
      where: {
        studentId: BigInt(input.studentId),
        seasonId: BigInt(input.seasonId),
      },
      select: {
        classId: true,
      },
    });
    return {
      needsLeaderboardRebuild: Boolean(studentSeason?.classId),
      classId: studentSeason?.classId ? String(studentSeason.classId) : undefined,
    };
  }

  return {
    needsLeaderboardRebuild: false,
  };
}
