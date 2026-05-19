import { Injectable } from "@nestjs/common";

import { jsonObject, requiredIdString, toIsoString } from "../common/serializers.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { PrismaService } from "../prisma/prisma.service.ts";

@Injectable()
export class OutboxService {
  constructor(private readonly prisma: PrismaService) {}

  async list(query: {
    status?: "PENDING" | "PROCESSING" | "SUCCEEDED" | "FAILED" | "DEAD";
    page?: number;
    pageSize?: number;
    sortBy?: string;
    sortDir?: "ASC" | "DESC";
  }) {
    const pagination = resolvePagination(query, {
      allowedSortBy: ["availableAt", "createdAt"],
    });
    const where = {
      status: query.status,
    };

    const [items, total] = await this.prisma.$transaction([
      this.prisma.domainEventOutbox.findMany({
        where,
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ availableAt: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.domainEventOutbox.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => ({
        outboxId: requiredIdString(item.id),
        eventType: item.eventType,
        aggregateType: item.aggregateType,
        aggregateId: item.aggregateId,
        status: item.status,
        retryCount: item.retryCount,
        availableAt: item.availableAt.toISOString(),
        processedAt: toIsoString(item.processedAt),
        payload: jsonObject(item.payloadJson) ?? {},
      })),
    );
  }
}
