import { Body, Controller, Get, Param, Post, Query } from "@nestjs/common";

import { CurrentUser } from "../security/current-user.decorator.ts";
import { Permissions } from "../security/permissions.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { FeedService } from "./feed.service.ts";

@Controller("feed")
export class FeedController {
  constructor(private readonly feedService: FeedService) {}

  @Get("posts")
  @Permissions("feed:read")
  listPosts(
    @CurrentUser() user: RequestUser,
    @Query()
    query: {
      classId: string;
      seasonId?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    return this.feedService.listPosts(user, query);
  }

  @Post("posts")
  @Permissions("feed:write")
  createPost(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      classId: string;
      seasonId?: string;
      studentId?: string;
      postType: "CLASS_DYNAMIC" | "HOMEWORK_SHOWCASE" | "HONOR_MOMENT" | "NOTICE";
      title?: string;
      content: string;
      assetIds?: string[];
    },
  ) {
    return this.feedService.createPost(user, body);
  }

  @Post("posts/:postId/comments")
  @Permissions("feed:comment")
  createComment(
    @CurrentUser() user: RequestUser,
    @Param("postId") postId: string,
    @Body() body: { studentId?: string; content: string; parentCommentId?: string; rootCommentId?: string },
  ) {
    return this.feedService.createComment(user, postId, body);
  }

  @Post("posts/:postId/likes/toggle")
  @Permissions("feed:like")
  togglePostLike(@CurrentUser() user: RequestUser, @Param("postId") postId: string) {
    return this.feedService.togglePostLike(user, postId);
  }

  @Post("comments/:commentId/likes/toggle")
  @Permissions("feed:like")
  toggleCommentLike(@CurrentUser() user: RequestUser, @Param("commentId") commentId: string) {
    return this.feedService.toggleCommentLike(user, commentId);
  }
}
