import { Body, Controller, Delete, Get, Param, Post, Query } from "@nestjs/common";

import { ok } from "../common/api-response.ts";
import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import { Public } from "../security/public.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { CoffeeService } from "./coffee.service.ts";

@Controller("coffee")
export class CoffeeController {
  constructor(private readonly coffeeService: CoffeeService) {}

  @Post("auth/login")
  @Public()
  login(@Body() body: { username: string; password: string }) {
    return this.coffeeService.login(body);
  }

  @Get("auth/me")
  @Permissions("coffee:store:read")
  me(@CurrentUser() user: RequestUser) {
    return this.coffeeService.getSession(user);
  }

  @Get("operations/overview")
  @Permissions("coffee:store:read")
  overview(@CurrentUser() user: RequestUser) {
    return this.coffeeService.getOperationsOverview(user);
  }

  @Get("cashier/catalog")
  @Permissions("coffee:store:read")
  cashierCatalog(@CurrentUser() user: RequestUser) {
    return this.coffeeService.getCashierCatalog(user);
  }

  @Post("orders/preview")
  @Permissions("coffee:order:write")
  previewOrder(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      fulfillmentType: "DINE_IN" | "TAKEAWAY";
      tableId?: string;
      customerNote?: string;
      items: Array<{
        productId: string;
        quantity: number;
        remark?: string;
        specItemIds?: string[];
      }>;
    },
  ) {
    return this.coffeeService.previewOrder(user, body);
  }

  @Post("orders")
  @Permissions("coffee:order:write")
  createOrder(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      fulfillmentType: "DINE_IN" | "TAKEAWAY";
      tableId?: string;
      customerNote?: string;
      paymentMethod?: "VIRTUAL" | "CASH" | "WECHAT" | "ALIPAY" | "CARD";
      items: Array<{
        productId: string;
        quantity: number;
        remark?: string;
        specItemIds?: string[];
      }>;
    },
  ) {
    return this.coffeeService.createOrder(user, body);
  }

  @Get("orders/queue")
  @Permissions("coffee:order:queue")
  queue(@CurrentUser() user: RequestUser, @Query() query: { keyword?: string }) {
    return this.coffeeService.listQueue(user, query);
  }

  @Get("orders")
  @Permissions("coffee:order:read")
  listOrders(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      keyword?: string;
      status?: string;
      refundStatus?: string;
      fulfillmentType?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listOrders(user, query);
  }

  @Get("orders/:orderId")
  @Permissions("coffee:order:read")
  getOrder(@CurrentUser() user: RequestUser, @Param("orderId") orderId: string) {
    return this.coffeeService.getOrder(user, orderId);
  }

  @Post("orders/status")
  @Permissions("coffee:order:queue")
  updateOrderStatus(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      orderId: string;
      status: "PREPARING" | "COMPLETED";
      note?: string;
    },
  ) {
    return this.coffeeService.updateOrderStatus(user, body);
  }

  @Post("orders/refund")
  @Permissions("coffee:refund:manage")
  refundOrder(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      orderId: string;
      refundAmount?: string;
      reason?: string;
    },
  ) {
    return this.coffeeService.refundOrder(user, body);
  }

  @Get("categories")
  @Permissions("coffee:category:manage")
  listCategories(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listCategories(user, query);
  }

  @Post("categories")
  @Permissions("coffee:category:manage")
  upsertCategory(@CurrentUser() user: RequestUser, @Body() body: Record<string, unknown>) {
    return this.coffeeService.upsertCategory(user, body as never);
  }

  @Delete("categories/:categoryId")
  @Permissions("coffee:category:manage")
  removeCategory(@CurrentUser() user: RequestUser, @Param("categoryId") categoryId: string) {
    return this.coffeeService.removeCategory(user, categoryId);
  }

  @Get("spec-groups")
  @Permissions("coffee:spec:manage")
  listSpecGroups(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listSpecGroups(user, query);
  }

  @Post("spec-groups")
  @Permissions("coffee:spec:manage")
  upsertSpecGroup(@CurrentUser() user: RequestUser, @Body() body: Record<string, unknown>) {
    return this.coffeeService.upsertSpecGroup(user, body as never);
  }

  @Delete("spec-groups/:specGroupId")
  @Permissions("coffee:spec:manage")
  removeSpecGroup(@CurrentUser() user: RequestUser, @Param("specGroupId") specGroupId: string) {
    return this.coffeeService.removeSpecGroup(user, specGroupId);
  }

  @Get("products")
  @Permissions("coffee:product:manage")
  listProducts(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      categoryId?: string;
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listProducts(user, query);
  }

  @Post("products")
  @Permissions("coffee:product:manage")
  upsertProduct(@CurrentUser() user: RequestUser, @Body() body: Record<string, unknown>) {
    return this.coffeeService.upsertProduct(user, body as never);
  }

  @Delete("products/:productId")
  @Permissions("coffee:product:manage")
  removeProduct(@CurrentUser() user: RequestUser, @Param("productId") productId: string) {
    return this.coffeeService.removeProduct(user, productId);
  }

  @Get("status-logs")
  @Permissions("coffee:order:read")
  listStatusLogs(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      orderId?: string;
      logType?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listStatusLogs(user, query);
  }
}

@Controller("api/coffee")
export class CoffeeAdminCompatController {
  constructor(private readonly coffeeService: CoffeeService) {}

  @Get("overview")
  @Permissions("coffee:store:read")
  async overview(@CurrentUser() user: RequestUser) {
    return ok(await this.coffeeService.getOperationsOverview(user));
  }

  @Get("cashier/catalog")
  @Permissions("coffee:store:read")
  cashierCatalog(@CurrentUser() user: RequestUser) {
    return this.coffeeService.getCashierCatalog(user);
  }

  @Post("orders/preview")
  @Permissions("coffee:order:write")
  previewOrder(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      fulfillmentType: "DINE_IN" | "TAKEAWAY";
      tableId?: string;
      customerNote?: string;
      items: Array<{
        productId: string;
        quantity: number;
        remark?: string;
        specItemIds?: string[];
      }>;
    },
  ) {
    return this.coffeeService.previewOrder(user, body);
  }

  @Post("orders")
  @Permissions("coffee:order:write")
  createOrder(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      fulfillmentType: "DINE_IN" | "TAKEAWAY";
      tableId?: string;
      customerNote?: string;
      paymentMethod?: "VIRTUAL" | "CASH" | "WECHAT" | "ALIPAY" | "CARD";
      items: Array<{
        productId: string;
        quantity: number;
        remark?: string;
        specItemIds?: string[];
      }>;
    },
  ) {
    return this.coffeeService.createOrder(user, body);
  }

  @Get("orders/queue")
  @Permissions("coffee:order:queue")
  queue(@CurrentUser() user: RequestUser, @Query() query: { keyword?: string }) {
    return this.coffeeService.listQueue(user, query);
  }

  @Get("orders")
  @Permissions("coffee:order:read")
  listOrders(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      keyword?: string;
      status?: string;
      refundStatus?: string;
      fulfillmentType?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listOrders(user, query);
  }

  @Get("orders/:orderId")
  @Permissions("coffee:order:read")
  getOrder(@CurrentUser() user: RequestUser, @Param("orderId") orderId: string) {
    return this.coffeeService.getOrder(user, orderId);
  }

  @Post("orders/status")
  @Permissions("coffee:order:queue")
  updateOrderStatus(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      orderId: string;
      status: "PREPARING" | "COMPLETED";
      note?: string;
    },
  ) {
    return this.coffeeService.updateOrderStatus(user, body);
  }

  @Post("orders/refund")
  @Permissions("coffee:refund:manage")
  refundOrder(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      orderId: string;
      refundAmount?: string;
      reason?: string;
    },
  ) {
    return this.coffeeService.refundOrder(user, body);
  }

  @Get("categories")
  @Permissions("coffee:category:manage")
  listCategories(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listCategories(user, query);
  }

  @Post("categories")
  @Permissions("coffee:category:manage")
  upsertCategory(@CurrentUser() user: RequestUser, @Body() body: Record<string, unknown>) {
    return this.coffeeService.upsertCategory(user, body as never);
  }

  @Delete("categories/:categoryId")
  @Permissions("coffee:category:manage")
  removeCategory(@CurrentUser() user: RequestUser, @Param("categoryId") categoryId: string) {
    return this.coffeeService.removeCategory(user, categoryId);
  }

  @Get("spec-groups")
  @Permissions("coffee:spec:manage")
  listSpecGroups(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listSpecGroups(user, query);
  }

  @Post("spec-groups")
  @Permissions("coffee:spec:manage")
  upsertSpecGroup(@CurrentUser() user: RequestUser, @Body() body: Record<string, unknown>) {
    return this.coffeeService.upsertSpecGroup(user, body as never);
  }

  @Delete("spec-groups/:specGroupId")
  @Permissions("coffee:spec:manage")
  removeSpecGroup(@CurrentUser() user: RequestUser, @Param("specGroupId") specGroupId: string) {
    return this.coffeeService.removeSpecGroup(user, specGroupId);
  }

  @Get("products")
  @Permissions("coffee:product:manage")
  listProducts(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      categoryId?: string;
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listProducts(user, query);
  }

  @Post("products")
  @Permissions("coffee:product:manage")
  upsertProduct(@CurrentUser() user: RequestUser, @Body() body: Record<string, unknown>) {
    return this.coffeeService.upsertProduct(user, body as never);
  }

  @Delete("products/:productId")
  @Permissions("coffee:product:manage")
  removeProduct(@CurrentUser() user: RequestUser, @Param("productId") productId: string) {
    return this.coffeeService.removeProduct(user, productId);
  }

  @Get("status-logs")
  @Permissions("coffee:order:read")
  listStatusLogs(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      orderId?: string;
      logType?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.coffeeService.listStatusLogs(user, query);
  }
}
