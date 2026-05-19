import {
  BadRequestException,
  Injectable,
  NotFoundException,
  UnauthorizedException,
} from "@nestjs/common";
import type { Prisma } from "@prisma/client";
import { JwtService } from "@nestjs/jwt";

import type {
  CoffeeAdminSession,
  CoffeeCashierCatalogSummary,
  CoffeeOperationsOverview,
  CoffeeOrderPricePreview,
  CoffeeOrderSummary,
  CoffeeQueueSummary,
  CoffeeStatusLogSummary,
  CoffeeCategorySummary,
  CoffeeProductSummary,
  CoffeeSpecGroupSummary,
  CoffeeStoreSummary,
  CoffeeStoreTableSummary,
  UpsertCoffeeCategoryRequest,
  UpsertCoffeeProductRequest,
  UpsertCoffeeSpecGroupRequest,
} from "../../../shared-contracts/src/index.ts";
import { generateCoffeeOrderNo, generateCoffeeRefundNo, generateCoffeeTransactionNo } from "../common/codes.ts";
import { assetUrlFromRecord, fromIdString, jsonObject, requiredIdString, toIsoString } from "../common/serializers.ts";
import {
  buildCoffeePricingSummary,
  centsToMoney,
  moneyToCents,
  resolveCoffeeOrderTransition,
  resolveCoffeeRefundState,
} from "../domain/coffee.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { resolvePermissions, resolvePrimaryRole } from "../domain/rbac.ts";
import { verifyPassword } from "../domain/password.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { JwtClaims, RequestUser } from "../security/auth-context.ts";

type StoreContext = {
  storeId: bigint;
  store: {
    id: bigint;
    code: string;
    name: string;
    phone: string | null;
    address: string;
    status: "ACTIVE" | "INACTIVE";
    currencyCode: string;
    businessHoursJson: unknown;
    pickupPrefix: string;
    pickupSequencePadding: number;
    createdAt: Date;
    updatedAt: Date;
  };
  admin: {
    id: bigint;
    employeeCode: string;
  };
};

type CoffeeOrderWithRelations = Prisma.CoffeeOrderGetPayload<{
  include: {
    table: true;
    items: {
      include: {
        specSnapshots: true;
      };
    };
    paymentRecords: true;
    refundRecords: true;
  };
}>;

@Injectable()
export class CoffeeService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jwtService: JwtService,
  ) {}

  async login(input: { username: string; password: string }): Promise<CoffeeAdminSession> {
    const account = await this.prisma.account.findUnique({
      where: {
        username: input.username,
      },
      include: {
        roleAssignments: true,
        coffeeStoreAdministrators: {
          where: {
            isActive: true,
          },
          include: {
            store: true,
          },
          take: 1,
        },
      },
    });

    if (!account?.passwordHash) {
      throw new UnauthorizedException("invalid username or password");
    }

    const verified = await verifyPassword(input.password, account.passwordHash);
    if (!verified) {
      throw new UnauthorizedException("invalid username or password");
    }

    const storeAdmin = account.coffeeStoreAdministrators[0];
    if (!storeAdmin || storeAdmin.store.status !== "ACTIVE") {
      throw new UnauthorizedException("coffee store administrator not found");
    }

    const roles = account.roleAssignments.map((assignment) => assignment.role);
    const permissions = resolvePermissions(roles);
    const claims: JwtClaims = {
      sub: requiredIdString(account.id),
      username: account.username,
      displayName: account.displayName,
      roles,
      permissions,
      sessionId: `${account.id}-${Date.now()}-coffee`,
      type: "access",
    };
    const accessTtlSeconds = Number(process.env.JWT_ACCESS_TTL_SECONDS ?? 60 * 60 * 12);
    const refreshTtlSeconds = Number(process.env.JWT_REFRESH_TTL_SECONDS ?? 60 * 60 * 24 * 30);
    const accessToken = await this.jwtService.signAsync(claims, {
      secret: process.env.JWT_ACCESS_SECRET ?? "sunny-parent-access-secret",
      expiresIn: accessTtlSeconds,
    });
    const refreshToken = await this.jwtService.signAsync(
      { ...claims, type: "refresh" as const },
      {
        secret: process.env.JWT_REFRESH_SECRET ?? "sunny-parent-refresh-secret",
        expiresIn: refreshTtlSeconds,
      },
    );

    return {
      accessToken,
      accessTokenExpiresAt: new Date(Date.now() + accessTtlSeconds * 1000).toISOString(),
      refreshToken,
      refreshTokenExpiresAt: new Date(Date.now() + refreshTtlSeconds * 1000).toISOString(),
      account: {
        id: requiredIdString(account.id),
        username: account.username,
        displayName: account.displayName,
        primaryRole: resolvePrimaryRole(roles),
        roles,
        permissions,
      },
      store: this.toStoreSummary(storeAdmin.store),
    };
  }

  async getStoreContext(user: RequestUser): Promise<StoreContext> {
    const admin = await this.prisma.coffeeStoreAdministrator.findFirst({
      where: {
        accountId: fromIdString(user.accountId),
        isActive: true,
      },
      include: {
        store: true,
      },
    });

    if (!admin || admin.store.status !== "ACTIVE") {
      throw new UnauthorizedException("coffee store administrator not found");
    }

    return {
      storeId: admin.storeId,
      store: admin.store,
      admin: {
        id: admin.id,
        employeeCode: admin.employeeCode,
      },
    };
  }

  async getSession(user: RequestUser): Promise<CoffeeAdminSession> {
    const context = await this.getStoreContext(user);
    return {
      accessToken: "",
      accessTokenExpiresAt: new Date().toISOString(),
      refreshToken: "",
      refreshTokenExpiresAt: new Date().toISOString(),
      account: {
        id: user.accountId,
        username: user.username,
        displayName: user.displayName,
        primaryRole: resolvePrimaryRole(user.roles),
        roles: user.roles,
        permissions: user.permissions,
      },
      store: this.toStoreSummary(context.store),
    };
  }

  async getOperationsOverview(user: RequestUser): Promise<CoffeeOperationsOverview> {
    const context = await this.getStoreContext(user);
    const todayStart = this.businessDateStart();
    const tomorrowStart = new Date(todayStart.getTime() + 24 * 60 * 60 * 1000);

    const [
      totalCategories,
      enabledCategories,
      totalProducts,
      activeProducts,
      soldOutProducts,
      waitingOrders,
      preparingOrders,
      completedOrders,
      refundingOrders,
      todayRevenue,
    ] = await this.prisma.$transaction([
      this.prisma.coffeeCategory.count({ where: { storeId: context.storeId } }),
      this.prisma.coffeeCategory.count({ where: { storeId: context.storeId, isEnabled: true } }),
      this.prisma.coffeeProduct.count({ where: { storeId: context.storeId } }),
      this.prisma.coffeeProduct.count({ where: { storeId: context.storeId, status: "ACTIVE" } }),
      this.prisma.coffeeProduct.count({ where: { storeId: context.storeId, status: "SOLD_OUT" } }),
      this.prisma.coffeeOrder.count({ where: { storeId: context.storeId, status: "WAITING_PREPARATION" } }),
      this.prisma.coffeeOrder.count({ where: { storeId: context.storeId, status: "PREPARING" } }),
      this.prisma.coffeeOrder.count({ where: { storeId: context.storeId, status: "COMPLETED" } }),
      this.prisma.coffeeOrder.count({
        where: {
          storeId: context.storeId,
          refundStatus: {
            in: ["PARTIAL", "FULL"],
          },
        },
      }),
      this.prisma.coffeeOrder.aggregate({
        where: {
          storeId: context.storeId,
          paymentStatus: {
            in: ["PAID", "PARTIALLY_REFUNDED", "REFUNDED"],
          },
          placedAt: {
            gte: todayStart,
            lt: tomorrowStart,
          },
        },
        _sum: {
          paidAmount: true,
        },
      }),
    ]);

    return {
      totalCategories,
      enabledCategories,
      totalProducts,
      activeProducts,
      soldOutProducts,
      waitingOrders,
      preparingOrders,
      completedOrders,
      refundingOrders,
      todayRevenue: todayRevenue._sum.paidAmount?.toString() ?? "0.00",
    };
  }

  async getCashierCatalog(user: RequestUser): Promise<CoffeeCashierCatalogSummary> {
    const context = await this.getStoreContext(user);
    const [categories, tables, products] = await this.prisma.$transaction([
      this.prisma.coffeeCategory.findMany({
        where: {
          storeId: context.storeId,
          isEnabled: true,
        },
        include: {
          _count: {
            select: {
              products: true,
            },
          },
        },
        orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
      }),
      this.prisma.coffeeStoreTable.findMany({
        where: {
          storeId: context.storeId,
          isActive: true,
        },
        orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
      }),
      this.prisma.coffeeProduct.findMany({
        where: {
          storeId: context.storeId,
          status: {
            in: ["ACTIVE", "SOLD_OUT"],
          },
          category: {
            isEnabled: true,
          },
        },
        include: {
          category: true,
          imageAsset: true,
          specBindings: {
            include: {
              specGroup: {
                include: {
                  items: {
                    where: {
                      isEnabled: true,
                    },
                    orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
                  },
                },
              },
            },
            orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
          },
        },
        orderBy: [{ isRecommend: "desc" }, { sortOrder: "asc" }, { id: "asc" }],
      }),
    ]);

    return {
      store: this.toStoreSummary(context.store),
      categories: categories.map((item) => this.toCategorySummary(item)),
      tables: tables.map((item) => this.toTableSummary(item)),
      products: products.map((item) => this.toProductSummary(item)),
    };
  }

  async listCategories(
    user: RequestUser,
    query: {
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    const context = await this.getStoreContext(user);
    const pagination = resolvePagination(query, {
      allowedSortBy: ["sortOrder", "updatedAt", "createdAt"],
    });
    const where: Prisma.CoffeeCategoryWhereInput = {
      storeId: context.storeId,
      isEnabled:
        query.status == null || query.status === ""
          ? undefined
          : query.status.toLowerCase() === "enabled" || query.status.toLowerCase() === "active",
      OR: query.keyword
        ? [
            { code: { contains: query.keyword } },
            { name: { contains: query.keyword } },
          ]
        : undefined,
    };

    const [items, total] = await this.prisma.$transaction([
      this.prisma.coffeeCategory.findMany({
        where,
        include: {
          _count: {
            select: {
              products: true,
            },
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "asc" }]
          : [{ sortOrder: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.coffeeCategory.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toCategorySummary(item)),
    );
  }

  async upsertCategory(user: RequestUser, input: UpsertCoffeeCategoryRequest): Promise<CoffeeCategorySummary> {
    const context = await this.getStoreContext(user);
    const data = {
      code: input.code.trim(),
      name: input.name.trim(),
      sortOrder: input.sortOrder ?? 0,
      isEnabled: input.isEnabled ?? true,
      storeId: context.storeId,
    };
    if (!data.code || !data.name) {
      throw new BadRequestException("category code and name are required");
    }

    const result = input.categoryId
      ? await this.prisma.coffeeCategory.update({
          where: { id: fromIdString(input.categoryId) },
          data,
          include: { _count: { select: { products: true } } },
        })
      : await this.prisma.coffeeCategory.create({
          data,
          include: { _count: { select: { products: true } } },
        });

    return this.toCategorySummary(result);
  }

  async removeCategory(user: RequestUser, categoryId: string) {
    const context = await this.getStoreContext(user);
    const existing = await this.prisma.coffeeCategory.findFirst({
      where: {
        id: fromIdString(categoryId),
        storeId: context.storeId,
      },
      include: {
        _count: {
          select: {
            products: true,
          },
        },
      },
    });
    if (!existing) {
      throw new NotFoundException("coffee category not found");
    }
    if (existing._count.products > 0) {
      throw new BadRequestException("coffee category still has products");
    }
    await this.prisma.coffeeCategory.delete({
      where: {
        id: existing.id,
      },
    });
    return {
      categoryId,
      deleted: true,
    };
  }

  async listSpecGroups(
    user: RequestUser,
    query: {
      keyword?: string;
      status?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    const context = await this.getStoreContext(user);
    const pagination = resolvePagination(query, {
      allowedSortBy: ["sortOrder", "updatedAt", "createdAt"],
    });
    const where: Prisma.CoffeeSpecGroupWhereInput = {
      storeId: context.storeId,
      isEnabled:
        query.status == null || query.status === ""
          ? undefined
          : query.status.toLowerCase() === "enabled" || query.status.toLowerCase() === "active",
      OR: query.keyword
        ? [
            { code: { contains: query.keyword } },
            { name: { contains: query.keyword } },
          ]
        : undefined,
    };
    const [items, total] = await this.prisma.$transaction([
      this.prisma.coffeeSpecGroup.findMany({
        where,
        include: {
          items: {
            orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "asc" }]
          : [{ sortOrder: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.coffeeSpecGroup.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toSpecGroupSummary(item)),
    );
  }

  async upsertSpecGroup(user: RequestUser, input: UpsertCoffeeSpecGroupRequest): Promise<CoffeeSpecGroupSummary> {
    const context = await this.getStoreContext(user);
    if (!input.items.length) {
      throw new BadRequestException("coffee spec items are required");
    }

    const result = await this.prisma.$transaction(async (tx) => {
      const group = input.specGroupId
        ? await tx.coffeeSpecGroup.update({
            where: { id: fromIdString(input.specGroupId) },
            data: {
              code: input.code.trim(),
              name: input.name.trim(),
              selectionMode: input.selectionMode,
              description: input.description?.trim() || null,
              isEnabled: input.isEnabled ?? true,
              sortOrder: input.sortOrder ?? 0,
            },
          })
        : await tx.coffeeSpecGroup.create({
            data: {
              storeId: context.storeId,
              code: input.code.trim(),
              name: input.name.trim(),
              selectionMode: input.selectionMode,
              description: input.description?.trim() || null,
              isEnabled: input.isEnabled ?? true,
              sortOrder: input.sortOrder ?? 0,
            },
          });

      const retainedIds = new Set<string>();
      for (const item of input.items) {
        const data = {
          code: item.code.trim(),
          name: item.name.trim(),
          priceDelta: item.priceDelta ?? "0.00",
          isDefault: item.isDefault ?? false,
          isEnabled: item.isEnabled ?? true,
          sortOrder: item.sortOrder ?? 0,
          groupId: group.id,
        };
        const row = item.itemId
          ? await tx.coffeeSpecItem.update({
              where: { id: fromIdString(item.itemId) },
              data,
            })
          : await tx.coffeeSpecItem.create({ data });
        retainedIds.add(requiredIdString(row.id));
      }

      if (input.specGroupId) {
        const currentItems = await tx.coffeeSpecItem.findMany({
          where: {
            groupId: group.id,
          },
          select: {
            id: true,
          },
        });
        const deleteIds = currentItems
          .map((item) => item.id)
          .filter((item) => !retainedIds.has(requiredIdString(item)));
        if (deleteIds.length > 0) {
          await tx.coffeeSpecItem.deleteMany({
            where: {
              id: {
                in: deleteIds,
              },
            },
          });
        }
      }

      return tx.coffeeSpecGroup.findUniqueOrThrow({
        where: {
          id: group.id,
        },
        include: {
          items: {
            orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
          },
        },
      });
    });

    return this.toSpecGroupSummary(result);
  }

  async removeSpecGroup(user: RequestUser, specGroupId: string) {
    const context = await this.getStoreContext(user);
    const existing = await this.prisma.coffeeSpecGroup.findFirst({
      where: {
        id: fromIdString(specGroupId),
        storeId: context.storeId,
      },
      include: {
        _count: {
          select: {
            productBindings: true,
          },
        },
      },
    });
    if (!existing) {
      throw new NotFoundException("coffee spec group not found");
    }
    if (existing._count.productBindings > 0) {
      throw new BadRequestException("coffee spec group still bound to products");
    }
    await this.prisma.coffeeSpecGroup.delete({
      where: {
        id: existing.id,
      },
    });
    return {
      specGroupId,
      deleted: true,
    };
  }

  async listProducts(
    user: RequestUser,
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
    const context = await this.getStoreContext(user);
    const pagination = resolvePagination(query, {
      allowedSortBy: ["sortOrder", "updatedAt", "createdAt", "soldCount", "stockQuantity", "basePrice"],
    });
    const where: Prisma.CoffeeProductWhereInput = {
      storeId: context.storeId,
      categoryId: query.categoryId ? fromIdString(query.categoryId) : undefined,
      status: query.status ? (query.status.toUpperCase() as Prisma.CoffeeProductStatus) : undefined,
      OR: query.keyword
        ? [
            { code: { contains: query.keyword } },
            { name: { contains: query.keyword } },
          ]
        : undefined,
    };
    const [items, total] = await this.prisma.$transaction([
      this.prisma.coffeeProduct.findMany({
        where,
        include: {
          category: true,
          imageAsset: true,
          specBindings: {
            include: {
              specGroup: {
                include: {
                  items: {
                    orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
                  },
                },
              },
            },
            orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "asc" }]
          : [{ sortOrder: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.coffeeProduct.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toProductSummary(item)),
    );
  }

  async upsertProduct(user: RequestUser, input: UpsertCoffeeProductRequest): Promise<CoffeeProductSummary> {
    const context = await this.getStoreContext(user);
    const category = await this.prisma.coffeeCategory.findFirst({
      where: {
        id: fromIdString(input.categoryId),
        storeId: context.storeId,
      },
    });
    if (!category) {
      throw new NotFoundException("coffee category not found");
    }

    const result = await this.prisma.$transaction(async (tx) => {
      const baseData = {
        storeId: context.storeId,
        categoryId: category.id,
        imageAssetId: input.imageAssetId ? fromIdString(input.imageAssetId) : null,
        code: input.code.trim(),
        name: input.name.trim(),
        description: input.description?.trim() || null,
        status: input.status ?? "ACTIVE",
        basePrice: input.basePrice,
        stockQuantity: input.stockQuantity ?? 0,
        sortOrder: input.sortOrder ?? 0,
        isRecommend: input.isRecommend ?? false,
      };

      const product = input.productId
        ? await tx.coffeeProduct.update({
            where: {
              id: fromIdString(input.productId),
            },
            data: baseData,
          })
        : await tx.coffeeProduct.create({
            data: baseData,
          });

      if (Array.isArray(input.specBindings)) {
        await tx.coffeeProductSpecBinding.deleteMany({
          where: {
            productId: product.id,
          },
        });

        for (const binding of input.specBindings) {
          await tx.coffeeProductSpecBinding.create({
            data: {
              productId: product.id,
              specGroupId: fromIdString(binding.specGroupId),
              isRequired: binding.isRequired ?? false,
              minSelections: binding.minSelections ?? 0,
              maxSelections: binding.maxSelections ?? 1,
              sortOrder: binding.sortOrder ?? 0,
            },
          });
        }
      }

      return tx.coffeeProduct.findUniqueOrThrow({
        where: {
          id: product.id,
        },
        include: {
          category: true,
          imageAsset: true,
          specBindings: {
            include: {
              specGroup: {
                include: {
                  items: {
                    orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
                  },
                },
              },
            },
            orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
          },
        },
      });
    });

    return this.toProductSummary(result);
  }

  async removeProduct(user: RequestUser, productId: string) {
    const context = await this.getStoreContext(user);
    const existing = await this.prisma.coffeeProduct.findFirst({
      where: {
        id: fromIdString(productId),
        storeId: context.storeId,
      },
    });
    if (!existing) {
      throw new NotFoundException("coffee product not found");
    }
    await this.prisma.coffeeProduct.delete({
      where: {
        id: existing.id,
      },
    });
    return {
      productId,
      deleted: true,
    };
  }

  async previewOrder(
    user: RequestUser,
    input: {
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
  ): Promise<CoffeeOrderPricePreview> {
    const context = await this.getStoreContext(user);
    return this.buildOrderPreview(context, input);
  }

  async createOrder(
    user: RequestUser,
    input: {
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
  ): Promise<CoffeeOrderSummary> {
    const context = await this.getStoreContext(user);
    const preview = await this.buildOrderPreview(context, input);
    const paymentMethod = input.paymentMethod ?? "VIRTUAL";
    const businessDate = this.businessDateStart();

    const order = await this.prisma.$transaction(async (tx) => {
      const pickupSequence = await this.nextPickupSequence(tx, context.storeId, businessDate);
      const pickupCode = `${context.store.pickupPrefix}${String(pickupSequence).padStart(context.store.pickupSequencePadding, "0")}`;
      const orderNo = generateCoffeeOrderNo();
      const paymentRecord = {
        operatedByAccount: {
          connect: {
            id: fromIdString(user.accountId),
          },
        },
        paymentMethod,
        status: "PAID" as const,
        amount: preview.totalAmount,
        transactionNo: paymentMethod === "VIRTUAL" ? generateCoffeeTransactionNo() : null,
        channelReference: paymentMethod === "VIRTUAL" ? "VIRTUAL_DEMO_PAYMENT" : null,
        paidAt: new Date(),
        remark: paymentMethod === "VIRTUAL" ? "虚拟支付完成" : null,
      };

      const created = await tx.coffeeOrder.create({
        data: {
          orderNo,
          storeId: context.storeId,
          tableId: input.fulfillmentType === "DINE_IN" && input.tableId ? fromIdString(input.tableId) : null,
          createdByAccountId: fromIdString(user.accountId),
          fulfillmentType: input.fulfillmentType,
          status: "WAITING_PREPARATION",
          paymentStatus: "PAID",
          refundStatus: "NONE",
          businessDate,
          pickupSequence,
          pickupCode,
          tableNoSnapshot: input.fulfillmentType === "DINE_IN" ? preview.tableNoSnapshot ?? null : null,
          customerNote: input.customerNote?.trim() || null,
          itemCount: preview.itemCount,
          subtotalAmount: preview.subtotalAmount,
          specAmount: preview.specAmount,
          totalAmount: preview.totalAmount,
          paidAmount: preview.totalAmount,
          refundedAmount: "0.00",
          paymentRecords: {
            create: paymentRecord,
          },
          items: {
            create: preview.items.map((item) => ({
              productId: fromIdString(item.productId),
              productCodeSnapshot: item.productCode,
              productNameSnapshot: item.productName,
              basePriceSnapshot: item.basePrice,
              quantity: item.quantity,
              specPriceSnapshot: item.specAmount,
              unitPriceSnapshot: item.unitPrice,
              lineTotalAmount: item.lineTotalAmount,
              remark: item.remark ?? null,
              specSnapshots: {
                create: item.selections.map((selection, index) => ({
                  specGroupId: fromIdString(selection.specGroupId),
                  specItemId: fromIdString(selection.itemId),
                  groupNameSnapshot: selection.specGroupName,
                  itemNameSnapshot: selection.itemName,
                  priceDeltaSnapshot: selection.priceDelta,
                  sortOrder: index,
                })),
              },
            })),
          },
        },
        include: {
          table: true,
          items: {
            include: {
              specSnapshots: true,
            },
          },
          paymentRecords: true,
          refundRecords: true,
        },
      });

      for (const item of preview.items) {
        await tx.coffeeProduct.update({
          where: {
            id: fromIdString(item.productId),
          },
          data: {
            stockQuantity: {
              decrement: item.quantity,
            },
            soldCount: {
              increment: item.quantity,
            },
          },
        });
      }

      await tx.coffeeStatusLog.create({
        data: {
          orderId: created.id,
          actorAccountId: fromIdString(user.accountId),
          logType: "ORDER",
          toStatus: "WAITING_PREPARATION",
          note: "order placed",
          payloadJson: {
            paymentMethod,
            pickupCode,
          },
        },
      });

      const createdPayment = created.paymentRecords[0];
      await tx.coffeeStatusLog.create({
        data: {
          orderId: created.id,
          paymentRecordId: createdPayment.id,
          actorAccountId: fromIdString(user.accountId),
          logType: "PAYMENT",
          toStatus: "PAID",
          note: "virtual payment succeeded",
          payloadJson: {
            paymentMethod,
            amount: preview.totalAmount,
          },
        },
      });

      return created;
    });

    return this.toOrderSummary(order);
  }

  async listQueue(user: RequestUser, query: { keyword?: string }): Promise<CoffeeQueueSummary> {
    const context = await this.getStoreContext(user);
    const items = await this.prisma.coffeeOrder.findMany({
      where: {
        storeId: context.storeId,
        status: {
          in: ["WAITING_PREPARATION", "PREPARING", "COMPLETED"],
        },
        OR: query.keyword
          ? [
              { pickupCode: { contains: query.keyword } },
              { orderNo: { contains: query.keyword } },
            ]
          : undefined,
      },
      include: {
        table: true,
        items: {
          include: {
            specSnapshots: true,
          },
        },
        paymentRecords: true,
        refundRecords: true,
      },
      orderBy: [{ placedAt: "asc" }, { id: "asc" }],
      take: 120,
    });

    const mapped = items.map((item) => this.toOrderSummary(item));
    return {
      waiting: mapped.filter((item) => item.status === "WAITING_PREPARATION"),
      preparing: mapped.filter((item) => item.status === "PREPARING"),
      completed: mapped.filter((item) => item.status === "COMPLETED"),
    };
  }

  async listOrders(
    user: RequestUser,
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
    const context = await this.getStoreContext(user);
    const pagination = resolvePagination(query, {
      allowedSortBy: ["placedAt", "updatedAt", "pickupSequence", "totalAmount"],
    });
    const where: Prisma.CoffeeOrderWhereInput = {
      storeId: context.storeId,
      status: query.status ? (query.status.toUpperCase() as Prisma.CoffeeOrderStatus) : undefined,
      refundStatus: query.refundStatus
        ? (query.refundStatus.toUpperCase() as Prisma.CoffeeOrderRefundStatus)
        : undefined,
      fulfillmentType: query.fulfillmentType
        ? (query.fulfillmentType.toUpperCase() as Prisma.CoffeeOrderFulfillmentType)
        : undefined,
      OR: query.keyword
        ? [
            { pickupCode: { contains: query.keyword } },
            { orderNo: { contains: query.keyword } },
          ]
        : undefined,
    };
    const [items, total] = await this.prisma.$transaction([
      this.prisma.coffeeOrder.findMany({
        where,
        include: {
          table: true,
          items: {
            include: {
              specSnapshots: true,
            },
          },
          paymentRecords: true,
          refundRecords: true,
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ placedAt: "desc" }, { id: "desc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.coffeeOrder.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toOrderSummary(item)),
    );
  }

  async getOrder(user: RequestUser, orderId: string): Promise<CoffeeOrderSummary> {
    const context = await this.getStoreContext(user);
    const item = await this.prisma.coffeeOrder.findFirst({
      where: {
        id: fromIdString(orderId),
        storeId: context.storeId,
      },
      include: {
        table: true,
        items: {
          include: {
            specSnapshots: true,
          },
        },
        paymentRecords: true,
        refundRecords: true,
      },
    });
    if (!item) {
      throw new NotFoundException("coffee order not found");
    }
    return this.toOrderSummary(item);
  }

  async updateOrderStatus(
    user: RequestUser,
    input: {
      orderId: string;
      status: "PREPARING" | "COMPLETED";
      note?: string;
    },
  ): Promise<CoffeeOrderSummary> {
    const context = await this.getStoreContext(user);
    const current = await this.prisma.coffeeOrder.findFirst({
      where: {
        id: fromIdString(input.orderId),
        storeId: context.storeId,
      },
      include: {
        table: true,
        items: {
          include: {
            specSnapshots: true,
          },
        },
        paymentRecords: true,
        refundRecords: true,
      },
    });
    if (!current) {
      throw new NotFoundException("coffee order not found");
    }

    try {
      resolveCoffeeOrderTransition(current.status, input.status);
    } catch (error) {
      throw new BadRequestException(error instanceof Error ? error.message : "invalid order status transition");
    }

    const updated = await this.prisma.$transaction(async (tx) => {
      const row = await tx.coffeeOrder.update({
        where: {
          id: current.id,
        },
        data: {
          status: input.status,
          startedPreparingAt: input.status === "PREPARING" ? new Date() : current.startedPreparingAt,
          completedAt: input.status === "COMPLETED" ? new Date() : current.completedAt,
        },
      });

      await tx.coffeeStatusLog.create({
        data: {
          orderId: row.id,
          actorAccountId: fromIdString(user.accountId),
          logType: "ORDER",
          fromStatus: current.status,
          toStatus: row.status,
          note: input.note ?? `order status -> ${input.status}`,
        },
      });

      return tx.coffeeOrder.findUniqueOrThrow({
        where: {
          id: row.id,
        },
        include: {
          table: true,
          items: {
            include: {
              specSnapshots: true,
            },
          },
          paymentRecords: true,
          refundRecords: true,
        },
      });
    });

    return this.toOrderSummary(updated);
  }

  async refundOrder(
    user: RequestUser,
    input: {
      orderId: string;
      refundAmount?: string;
      reason?: string;
    },
  ): Promise<CoffeeOrderSummary> {
    const context = await this.getStoreContext(user);
    const current = await this.prisma.coffeeOrder.findFirst({
      where: {
        id: fromIdString(input.orderId),
        storeId: context.storeId,
      },
      include: {
        table: true,
        items: {
          include: {
            specSnapshots: true,
          },
        },
        paymentRecords: {
          orderBy: [{ createdAt: "desc" }],
        },
        refundRecords: true,
      },
    });
    if (!current) {
      throw new NotFoundException("coffee order not found");
    }
    if (!current.paymentRecords[0]) {
      throw new BadRequestException("payment record not found");
    }
    if (current.paymentStatus === "REFUNDED") {
      throw new BadRequestException("order already fully refunded");
    }

    const paidAmountCents = moneyToCents(current.paidAmount.toString());
    const refundedAmountCents = moneyToCents(current.refundedAmount.toString());
    const refundAmountCents = moneyToCents(input.refundAmount ?? current.paidAmount.minus(current.refundedAmount).toString());

    let refundState;
    try {
      refundState = resolveCoffeeRefundState({
        paidAmountCents,
        refundedAmountCents,
        currentOrderStatus: current.status,
        refundAmountCents,
      });
    } catch (error) {
      throw new BadRequestException(error instanceof Error ? error.message : "invalid refund request");
    }

    const updated = await this.prisma.$transaction(async (tx) => {
      const refundRecord = await tx.coffeeRefundRecord.create({
        data: {
          orderId: current.id,
          paymentRecordId: current.paymentRecords[0].id,
          operatedByAccountId: fromIdString(user.accountId),
          refundNo: generateCoffeeRefundNo(),
          status: "SUCCEEDED",
          refundAmount: centsToMoney(refundAmountCents),
          reason: input.reason?.trim() || "虚拟退款",
          requestedAt: new Date(),
          processedAt: new Date(),
        },
      });

      await tx.coffeePaymentRecord.update({
        where: {
          id: current.paymentRecords[0].id,
        },
        data: {
          status: refundState.paymentStatus,
        },
      });

      const row = await tx.coffeeOrder.update({
        where: {
          id: current.id,
        },
        data: {
          status: refundState.orderStatus,
          paymentStatus: refundState.paymentStatus,
          refundStatus: refundState.refundStatus,
          refundedAmount: centsToMoney(refundState.nextRefundedAmountCents),
          refundedAt: refundState.fullyRefunded ? new Date() : current.refundedAt,
        },
      });

      await tx.coffeeStatusLog.create({
        data: {
          orderId: row.id,
          refundRecordId: refundRecord.id,
          actorAccountId: fromIdString(user.accountId),
          logType: "REFUND",
          fromStatus: current.refundStatus,
          toStatus: refundRecord.status,
          note: input.reason?.trim() || "virtual refund",
          payloadJson: {
            refundAmount: centsToMoney(refundAmountCents),
            paymentStatus: refundState.paymentStatus,
            refundStatus: refundState.refundStatus,
          },
        },
      });

      await tx.coffeeStatusLog.create({
        data: {
          orderId: row.id,
          actorAccountId: fromIdString(user.accountId),
          logType: "ORDER",
          fromStatus: current.status,
          toStatus: row.status,
          note: refundState.fullyRefunded ? "order fully refunded" : "order partially refunded",
        },
      });

      return tx.coffeeOrder.findUniqueOrThrow({
        where: {
          id: row.id,
        },
        include: {
          table: true,
          items: {
            include: {
              specSnapshots: true,
            },
          },
          paymentRecords: true,
          refundRecords: true,
        },
      });
    });

    return this.toOrderSummary(updated);
  }

  async listStatusLogs(
    user: RequestUser,
    query: {
      orderId?: string;
      logType?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    const context = await this.getStoreContext(user);
    const pagination = resolvePagination(query, {
      allowedSortBy: ["createdAt"],
    });
    const where: Prisma.CoffeeStatusLogWhereInput = {
      order: {
        storeId: context.storeId,
      },
      orderId: query.orderId ? fromIdString(query.orderId) : undefined,
      logType: query.logType ? (query.logType.toUpperCase() as Prisma.CoffeeStatusLogType) : undefined,
    };
    const [items, total] = await this.prisma.$transaction([
      this.prisma.coffeeStatusLog.findMany({
        where,
        include: {
          actorAccount: true,
        },
        orderBy: [{ createdAt: pagination.sortDir.toLowerCase() }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.coffeeStatusLog.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toStatusLogSummary(item)),
    );
  }

  private async buildOrderPreview(
    context: StoreContext,
    input: {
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
  ): Promise<
    CoffeeOrderPricePreview & {
      items: Array<{
        productId: string;
        productCode: string;
        productName: string;
        quantity: number;
        basePrice: string;
        specAmount: string;
        unitPrice: string;
        lineTotalAmount: string;
        remark?: string;
        selections: Array<{
          specGroupId: string;
          specGroupName: string;
          itemId: string;
          itemName: string;
          priceDelta: string;
        }>;
      }>;
      totalAmount: string;
      subtotalAmount: string;
      specAmount: string;
      tableNoSnapshot?: string;
    }
  > {
    if (!input.items.length) {
      throw new BadRequestException("coffee order items are required");
    }
    if (input.fulfillmentType === "DINE_IN" && !input.tableId) {
      throw new BadRequestException("dine in order requires tableId");
    }
    if (input.fulfillmentType === "TAKEAWAY" && input.tableId) {
      throw new BadRequestException("takeaway order does not allow tableId");
    }

    const productIds = [...new Set(input.items.map((item) => item.productId))];
    const products = await this.prisma.coffeeProduct.findMany({
      where: {
        id: {
          in: productIds.map((item) => fromIdString(item)),
        },
        storeId: context.storeId,
        status: "ACTIVE",
      },
      include: {
        category: true,
        specBindings: {
          include: {
            specGroup: {
              include: {
                items: {
                  where: {
                    isEnabled: true,
                  },
                  orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
                },
              },
            },
          },
        },
      },
    });
    if (products.length !== productIds.length) {
      throw new NotFoundException("coffee product not found or unavailable");
    }

    let tableNoSnapshot: string | undefined;
    if (input.fulfillmentType === "DINE_IN" && input.tableId) {
      const table = await this.prisma.coffeeStoreTable.findFirst({
        where: {
          id: fromIdString(input.tableId),
          storeId: context.storeId,
          isActive: true,
        },
      });
      if (!table) {
        throw new NotFoundException("coffee table not found");
      }
      tableNoSnapshot = table.code;
    }

    const productMap = new Map(products.map((item) => [requiredIdString(item.id), item]));

    const previewItems = input.items.map((item) => {
      const product = productMap.get(item.productId);
      if (!product) {
        throw new NotFoundException("coffee product not found");
      }
      if (!Number.isInteger(item.quantity) || item.quantity <= 0) {
        throw new BadRequestException("coffee item quantity must be positive");
      }
      if (product.stockQuantity < item.quantity) {
        throw new BadRequestException(`insufficient stock for product ${product.name}`);
      }

      const bindingByGroup = new Map(product.specBindings.map((binding) => [requiredIdString(binding.specGroupId), binding]));
      const allSelectedIds = item.specItemIds ?? [];
      const selections = allSelectedIds.map((specItemId) => {
        for (const binding of product.specBindings) {
          const matched = binding.specGroup.items.find((candidate) => requiredIdString(candidate.id) === specItemId);
          if (matched) {
            return {
              specGroupId: requiredIdString(binding.specGroup.id),
              specGroupName: binding.specGroup.name,
              itemId: requiredIdString(matched.id),
              itemName: matched.name,
              priceDelta: matched.priceDelta.toString(),
            };
          }
        }
        throw new BadRequestException("coffee spec selection not found");
      });

      const selectionCountByGroup = new Map<string, number>();
      for (const selection of selections) {
        selectionCountByGroup.set(
          selection.specGroupId,
          (selectionCountByGroup.get(selection.specGroupId) ?? 0) + 1,
        );
      }

      for (const [groupId, binding] of bindingByGroup.entries()) {
        const count = selectionCountByGroup.get(groupId) ?? 0;
        if (binding.isRequired && count < binding.minSelections) {
          throw new BadRequestException(`spec group ${binding.specGroup.name} requires selection`);
        }
        if (count > binding.maxSelections) {
          throw new BadRequestException(`spec group ${binding.specGroup.name} exceeds max selections`);
        }
        if (binding.specGroup.selectionMode === "SINGLE" && count > 1) {
          throw new BadRequestException(`spec group ${binding.specGroup.name} only allows single selection`);
        }
      }

      const specAmountCents = selections.reduce((sum, selection) => sum + moneyToCents(selection.priceDelta), 0);
      const basePriceCents = moneyToCents(product.basePrice.toString());
      const unitPriceCents = basePriceCents + specAmountCents;

      return {
        productId: requiredIdString(product.id),
        productCode: product.code,
        productName: product.name,
        quantity: item.quantity,
        basePrice: product.basePrice.toString(),
        specAmount: centsToMoney(specAmountCents),
        unitPrice: centsToMoney(unitPriceCents),
        lineTotalAmount: centsToMoney(unitPriceCents * item.quantity),
        remark: item.remark?.trim() || undefined,
        selections,
        basePriceCents,
        specPriceCents: selections.map((selection) => moneyToCents(selection.priceDelta)),
      };
    });

    const summary = buildCoffeePricingSummary(
      previewItems.map((item) => ({
        quantity: item.quantity,
        basePriceCents: item.basePriceCents,
        selectionPriceCents: item.specPriceCents,
      })),
    );

    return {
      itemCount: summary.itemCount,
      subtotalAmount: centsToMoney(summary.subtotalAmountCents),
      specAmount: centsToMoney(summary.specAmountCents),
      totalAmount: centsToMoney(summary.totalAmountCents),
      items: previewItems.map(({ basePriceCents: _base, specPriceCents: _spec, ...rest }) => rest),
      tableNoSnapshot,
    };
  }

  private async nextPickupSequence(tx: Prisma.TransactionClient, storeId: bigint, businessDate: Date) {
    const existing = await tx.coffeeDailySequence.findUnique({
      where: {
        storeId_sequenceType_businessDate: {
          storeId,
          sequenceType: "PICKUP_NUMBER",
          businessDate,
        },
      },
    });

    if (!existing) {
      const created = await tx.coffeeDailySequence.create({
        data: {
          storeId,
          sequenceType: "PICKUP_NUMBER",
          businessDate,
          currentValue: 1,
        },
      });
      return created.currentValue;
    }

    const updated = await tx.coffeeDailySequence.update({
      where: {
        id: existing.id,
      },
      data: {
        currentValue: {
          increment: 1,
        },
      },
    });
    return updated.currentValue;
  }

  private businessDateStart() {
    const now = new Date();
    return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
  }

  private toStoreSummary(store: StoreContext["store"]): CoffeeStoreSummary {
    return {
      storeId: requiredIdString(store.id),
      code: store.code,
      name: store.name,
      phone: store.phone ?? undefined,
      address: store.address,
      status: store.status,
      currencyCode: store.currencyCode,
      pickupPrefix: store.pickupPrefix,
      pickupSequencePadding: store.pickupSequencePadding,
      businessHours: jsonObject(store.businessHoursJson),
      createdAt: store.createdAt.toISOString(),
      updatedAt: store.updatedAt.toISOString(),
    };
  }

  private toTableSummary(table: {
    id: bigint;
    storeId: bigint;
    code: string;
    name: string;
    areaLabel: string | null;
    capacity: number | null;
    sortOrder: number;
    isDefault: boolean;
    isActive: boolean;
    createdAt: Date;
    updatedAt: Date;
  }): CoffeeStoreTableSummary {
    return {
      tableId: requiredIdString(table.id),
      storeId: requiredIdString(table.storeId),
      code: table.code,
      name: table.name,
      areaLabel: table.areaLabel ?? undefined,
      capacity: table.capacity ?? undefined,
      sortOrder: table.sortOrder,
      isDefault: table.isDefault,
      isActive: table.isActive,
      createdAt: table.createdAt.toISOString(),
      updatedAt: table.updatedAt.toISOString(),
    };
  }

  private toCategorySummary(category: {
    id: bigint;
    storeId: bigint;
    code: string;
    name: string;
    sortOrder: number;
    isEnabled: boolean;
    createdAt: Date;
    updatedAt: Date;
    _count?: {
      products: number;
    };
  }): CoffeeCategorySummary {
    return {
      categoryId: requiredIdString(category.id),
      storeId: requiredIdString(category.storeId),
      code: category.code,
      name: category.name,
      sortOrder: category.sortOrder,
      isEnabled: category.isEnabled,
      productCount: category._count?.products ?? 0,
      createdAt: category.createdAt.toISOString(),
      updatedAt: category.updatedAt.toISOString(),
    };
  }

  private toSpecGroupSummary(group: {
    id: bigint;
    storeId: bigint;
    code: string;
    name: string;
    selectionMode: "SINGLE" | "MULTIPLE";
    description: string | null;
    isEnabled: boolean;
    sortOrder: number;
    createdAt: Date;
    updatedAt: Date;
    items: Array<{
      id: bigint;
      code: string;
      name: string;
      priceDelta: { toString(): string };
      isDefault: boolean;
      isEnabled: boolean;
      sortOrder: number;
    }>;
  }): CoffeeSpecGroupSummary {
    return {
      specGroupId: requiredIdString(group.id),
      storeId: requiredIdString(group.storeId),
      code: group.code,
      name: group.name,
      selectionMode: group.selectionMode,
      description: group.description ?? undefined,
      isEnabled: group.isEnabled,
      sortOrder: group.sortOrder,
      items: group.items.map((item) => ({
        itemId: requiredIdString(item.id),
        code: item.code,
        name: item.name,
        priceDelta: item.priceDelta.toString(),
        isDefault: item.isDefault,
        isEnabled: item.isEnabled,
        sortOrder: item.sortOrder,
      })),
      createdAt: group.createdAt.toISOString(),
      updatedAt: group.updatedAt.toISOString(),
    };
  }

  private toProductSummary(product: {
    id: bigint;
    storeId: bigint;
    categoryId: bigint;
    code: string;
    name: string;
    description: string | null;
    status: "ACTIVE" | "OFF_SHELF" | "SOLD_OUT";
    basePrice: { toString(): string };
    stockQuantity: number;
    soldCount: number;
    sortOrder: number;
    isRecommend: boolean;
    createdAt: Date;
    updatedAt: Date;
    category: {
      name: string;
    };
    imageAsset: {
      bucket?: string | null;
      objectKey?: string | null;
    } | null;
    imageAssetId?: bigint | null;
    specBindings: Array<{
      id: bigint;
      specGroupId: bigint;
      isRequired: boolean;
      minSelections: number;
      maxSelections: number;
      sortOrder: number;
      specGroup: {
        id: bigint;
        storeId: bigint;
        code: string;
        name: string;
        selectionMode: "SINGLE" | "MULTIPLE";
        description: string | null;
        isEnabled: boolean;
        sortOrder: number;
        createdAt: Date;
        updatedAt: Date;
        items: Array<{
          id: bigint;
          code: string;
          name: string;
          priceDelta: { toString(): string };
          isDefault: boolean;
          isEnabled: boolean;
          sortOrder: number;
        }>;
      };
    }>;
  }): CoffeeProductSummary {
    return {
      productId: requiredIdString(product.id),
      storeId: requiredIdString(product.storeId),
      categoryId: requiredIdString(product.categoryId),
      categoryName: product.category.name,
      imageAssetId: product.imageAssetId ? requiredIdString(product.imageAssetId) : undefined,
      imageUrl: assetUrlFromRecord(product.imageAsset),
      code: product.code,
      name: product.name,
      description: product.description ?? undefined,
      status: product.status,
      basePrice: product.basePrice.toString(),
      stockQuantity: product.stockQuantity,
      soldCount: product.soldCount,
      sortOrder: product.sortOrder,
      isRecommend: product.isRecommend,
      specBindings: product.specBindings.map((binding) => ({
        bindingId: requiredIdString(binding.id),
        specGroupId: requiredIdString(binding.specGroupId),
        isRequired: binding.isRequired,
        minSelections: binding.minSelections,
        maxSelections: binding.maxSelections,
        sortOrder: binding.sortOrder,
        specGroup: this.toSpecGroupSummary(binding.specGroup),
      })),
      createdAt: product.createdAt.toISOString(),
      updatedAt: product.updatedAt.toISOString(),
    };
  }

  private toOrderSummary(order: CoffeeOrderWithRelations): CoffeeOrderSummary {
    return {
      orderId: requiredIdString(order.id),
      orderNo: order.orderNo,
      storeId: requiredIdString(order.storeId),
      tableId: order.tableId ? requiredIdString(order.tableId) : undefined,
      tableName: order.table?.name,
      tableNo: order.tableNoSnapshot ?? undefined,
      fulfillmentType: order.fulfillmentType,
      status: order.status,
      paymentStatus: order.paymentStatus,
      refundStatus: order.refundStatus,
      businessDate: order.businessDate.toISOString(),
      pickupSequence: order.pickupSequence,
      pickupCode: order.pickupCode,
      customerNote: order.customerNote ?? undefined,
      itemCount: order.itemCount,
      subtotalAmount: order.subtotalAmount.toString(),
      specAmount: order.specAmount.toString(),
      totalAmount: order.totalAmount.toString(),
      paidAmount: order.paidAmount.toString(),
      refundedAmount: order.refundedAmount.toString(),
      placedAt: order.placedAt.toISOString(),
      startedPreparingAt: toIsoString(order.startedPreparingAt),
      completedAt: toIsoString(order.completedAt),
      cancelledAt: toIsoString(order.cancelledAt),
      refundedAt: toIsoString(order.refundedAt),
      createdAt: order.createdAt.toISOString(),
      updatedAt: order.updatedAt.toISOString(),
      items: order.items.map((item) => ({
        orderItemId: requiredIdString(item.id),
        productId: item.productId ? requiredIdString(item.productId) : undefined,
        productCode: item.productCodeSnapshot,
        productName: item.productNameSnapshot,
        basePrice: item.basePriceSnapshot.toString(),
        quantity: item.quantity,
        specPrice: item.specPriceSnapshot.toString(),
        unitPrice: item.unitPriceSnapshot.toString(),
        lineTotalAmount: item.lineTotalAmount.toString(),
        remark: item.remark ?? undefined,
        specSelections: item.specSnapshots.map((selection) => ({
          specGroupId: selection.specGroupId ? requiredIdString(selection.specGroupId) : undefined,
          specItemId: selection.specItemId ? requiredIdString(selection.specItemId) : undefined,
          groupName: selection.groupNameSnapshot,
          itemName: selection.itemNameSnapshot,
          priceDelta: selection.priceDeltaSnapshot.toString(),
          sortOrder: selection.sortOrder,
        })),
      })),
      paymentRecords: order.paymentRecords.map((item) => ({
        paymentRecordId: requiredIdString(item.id),
        orderId: requiredIdString(item.orderId),
        paymentMethod: item.paymentMethod,
        status: item.status,
        amount: item.amount.toString(),
        transactionNo: item.transactionNo ?? undefined,
        channelReference: item.channelReference ?? undefined,
        paidAt: toIsoString(item.paidAt),
        remark: item.remark ?? undefined,
        createdAt: item.createdAt.toISOString(),
        updatedAt: item.updatedAt.toISOString(),
      })),
      refundRecords: order.refundRecords.map((item) => ({
        refundRecordId: requiredIdString(item.id),
        orderId: requiredIdString(item.orderId),
        paymentRecordId: item.paymentRecordId ? requiredIdString(item.paymentRecordId) : undefined,
        refundNo: item.refundNo,
        status: item.status,
        refundAmount: item.refundAmount.toString(),
        reason: item.reason ?? undefined,
        requestedAt: item.requestedAt.toISOString(),
        processedAt: toIsoString(item.processedAt),
        createdAt: item.createdAt.toISOString(),
        updatedAt: item.updatedAt.toISOString(),
      })),
    };
  }

  private toStatusLogSummary(item: {
    id: bigint;
    orderId: bigint | null;
    paymentRecordId: bigint | null;
    refundRecordId: bigint | null;
    actorAccountId: bigint;
    logType: "ORDER" | "PAYMENT" | "REFUND";
    fromStatus: string | null;
    toStatus: string;
    note: string | null;
    payloadJson: unknown;
    createdAt: Date;
    actorAccount: {
      displayName: string;
    };
  }): CoffeeStatusLogSummary {
    return {
      logId: requiredIdString(item.id),
      orderId: item.orderId ? requiredIdString(item.orderId) : undefined,
      paymentRecordId: item.paymentRecordId ? requiredIdString(item.paymentRecordId) : undefined,
      refundRecordId: item.refundRecordId ? requiredIdString(item.refundRecordId) : undefined,
      actorAccountId: requiredIdString(item.actorAccountId),
      actorName: item.actorAccount.displayName,
      logType: item.logType,
      fromStatus: item.fromStatus ?? undefined,
      toStatus: item.toStatus,
      note: item.note ?? undefined,
      payload: jsonObject(item.payloadJson),
      createdAt: item.createdAt.toISOString(),
    };
  }
}
