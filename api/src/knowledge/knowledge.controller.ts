import { Controller, Get, Param, Query } from "@nestjs/common";

import { Permissions } from "../security/permissions.decorator.ts";
import { KnowledgeService } from "./knowledge.service.ts";

@Controller("knowledge")
export class KnowledgeController {
  constructor(private readonly knowledgeService: KnowledgeService) {}

  @Get("categories")
  @Permissions("knowledge:read")
  listCategories() {
    return this.knowledgeService.listCategories();
  }

  @Get("contents")
  @Permissions("knowledge:read")
  listContents(
    @Query()
    query: {
      categoryId?: string;
      featuredOnly?: boolean;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.knowledgeService.listContents(query);
  }

  @Get("contents/:contentId")
  @Permissions("knowledge:read")
  getContent(@Param("contentId") contentId: string) {
    return this.knowledgeService.getContent(contentId);
  }
}
