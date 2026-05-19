import { Injectable } from "@nestjs/common";
import type { Prisma } from "@prisma/client";

import type { EventType, NotificationType } from "../../../shared-contracts/src/index.ts";

type TxLike = Prisma.TransactionClient;

@Injectable()
export class DomainEventsService {
  async appendOutboxEvent(
    tx: TxLike,
    input: {
      eventType: EventType;
      aggregateType: string;
      aggregateId: string;
      payload: Record<string, unknown>;
      createdByAccountId?: bigint;
      availableAt?: Date;
    },
  ) {
    return tx.domainEventOutbox.create({
      data: {
        eventType: input.eventType,
        aggregateType: input.aggregateType,
        aggregateId: input.aggregateId,
        payloadJson: input.payload,
        status: "PENDING",
        availableAt: input.availableAt ?? new Date(),
        createdByAccountId: input.createdByAccountId,
      },
    });
  }

  async createNotification(
    tx: TxLike,
    input: {
      recipientAccountId: bigint;
      recipientStudentId?: bigint;
      type: NotificationType;
      title: string;
      content: string;
      bizType?: string;
      bizId?: bigint;
    },
  ) {
    return tx.notificationMessage.create({
      data: {
        recipientAccountId: input.recipientAccountId,
        recipientStudentId: input.recipientStudentId,
        type: input.type,
        title: input.title,
        content: input.content,
        bizType: input.bizType,
        bizId: input.bizId,
      },
    });
  }
}
