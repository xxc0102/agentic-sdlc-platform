import { Body, Controller, Get, Post, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { RewardsService } from "./rewards.service.ts";

@Controller("rewards")
export class RewardsController {
  constructor(private readonly rewardsService: RewardsService) {}

  @Get("items")
  @Permissions("reward:read")
  listItems(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      seasonId?: string;
      classId?: string;
      rewardType?: "VIRTUAL" | "PHYSICAL" | "FAMILY_PROMISE";
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.rewardsService.listItems(user, query);
  }

  @Get("orders")
  @Permissions("reward:read")
  listOrders(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      studentId?: string;
      status?: "PENDING" | "APPROVED" | "REJECTED" | "FULFILLING" | "SHIPPED" | "COMPLETED" | "CANCELLED";
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.rewardsService.listOrders(user, query);
  }

  @Post("orders")
  @Permissions("reward:redeem")
  createOrder(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      studentId: string;
      rewardItemId: string;
      promiseNote?: string;
      shippingAddress?: Record<string, unknown>;
      remark?: string;
      idempotencyKey: string;
    },
  ) {
    return this.rewardsService.createOrder(user, body);
  }

  @Post("orders/fulfillment")
  @Permissions("reward:manage")
  updateFulfillment(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      orderId: string;
      fulfillmentStatus: "PROCESSING" | "SHIPPED" | "DELIVERED" | "CONFIRMED";
      shippingCompany?: string;
      trackingNo?: string;
      note?: string;
    },
  ) {
    return this.rewardsService.updateFulfillment(user, body);
  }
}
