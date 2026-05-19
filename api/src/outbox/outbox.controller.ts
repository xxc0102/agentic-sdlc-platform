import { Controller, Get, Query } from "@nestjs/common";

import { Permissions } from "../security/permissions.decorator.ts";
import { OutboxService } from "./outbox.service.ts";

@Controller("admin/outbox")
export class OutboxController {
  constructor(private readonly outboxService: OutboxService) {}

  @Get()
  @Permissions("message:dispatch")
  list(
    @Query()
    query: {
      status?: "PENDING" | "PROCESSING" | "SUCCEEDED" | "FAILED" | "DEAD";
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.outboxService.list(query);
  }
}
