import { Injectable, NotFoundException } from "@nestjs/common";

import { assetUrlFromRecord, fromIdString, jsonObject, requiredIdString, toIsoString } from "../common/serializers.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { PrismaService } from "../prisma/prisma.service.ts";

@Injectable()
export class KnowledgeService {
  constructor(private readonly prisma: PrismaService) {}

  async listCategories() {
    const categories = await this.prisma.knowledgeCategory.findMany({
      where: {
        isEnabled: true,
      },
      orderBy: [{ sortOrder: "asc" }, { id: "asc" }],
    });

    return categories.map((category) => ({
      categoryId: requiredIdString(category.id),
      code: category.code,
      name: category.name,
      sortOrder: category.sortOrder,
    }));
  }

  async listContents(query: {
    categoryId?: string;
    featuredOnly?: boolean;
    page?: number;
    pageSize?: number;
    sortBy?: string;
    sortDir?: "ASC" | "DESC";
  }) {
    const pagination = resolvePagination(query, {
      allowedSortBy: ["publishedAt", "sortOrder"],
    });
    const where = {
      categoryId: query.categoryId ? fromIdString(query.categoryId) : undefined,
      isFeatured: query.featuredOnly ? true : undefined,
      status: "PUBLISHED" as const,
    };

    const [items, total] = await this.prisma.$transaction([
      this.prisma.knowledgeContent.findMany({
        where,
        include: {
          coverAsset: true,
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ isFeatured: "desc" }, { sortOrder: "asc" }, { id: "asc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.knowledgeContent.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => ({
        contentId: requiredIdString(item.id),
        categoryId: requiredIdString(item.categoryId),
        title: item.title,
        summary: item.summary ?? undefined,
        coverUrl: assetUrlFromRecord(item.coverAsset),
        isFeatured: item.isFeatured,
        publishedAt: toIsoString(item.publishedAt),
        bodyJson: jsonObject(item.bodyJson) ?? {},
      })),
    );
  }

  async getContent(contentId: string) {
    const content = await this.prisma.knowledgeContent.findFirst({
      where: {
        id: fromIdString(contentId),
        status: "PUBLISHED",
      },
      include: {
        coverAsset: true,
      },
    });
    if (!content) {
      throw new NotFoundException("knowledge content not found");
    }

    return {
      contentId: requiredIdString(content.id),
      categoryId: requiredIdString(content.categoryId),
      title: content.title,
      summary: content.summary ?? undefined,
      coverUrl: assetUrlFromRecord(content.coverAsset),
      isFeatured: content.isFeatured,
      publishedAt: toIsoString(content.publishedAt),
      bodyJson: jsonObject(content.bodyJson) ?? {},
    };
  }
}
