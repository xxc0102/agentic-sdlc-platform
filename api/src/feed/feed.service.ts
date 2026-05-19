import {
  BadRequestException,
  Injectable,
  NotFoundException,
} from "@nestjs/common";

import type {
  FeedCommentSummary,
  FeedPostSummary,
} from "../../../shared-contracts/src/index.ts";
import { assetUrlFromRecord, fromIdString, requiredIdString } from "../common/serializers.ts";
import { resolvePagination, toPagedResponse } from "../domain/pagination.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";
import { DomainEventsService } from "../support/domain-events.service.ts";

@Injectable()
export class FeedService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly accountScopeService: AccountScopeService,
    private readonly domainEventsService: DomainEventsService,
  ) {}

  async listPosts(
    user: RequestUser,
    query: {
      classId: string;
      seasonId?: string;
      page?: number;
      pageSize?: number;
      sortBy?: string;
      sortDir?: "ASC" | "DESC";
    },
  ) {
    await this.accountScopeService.assertCanAccessClass(user, query.classId);
    const pagination = resolvePagination(query, {
      allowedSortBy: ["publishedAt", "lastInteractedAt"],
    });

    const where = {
      classId: fromIdString(query.classId),
      seasonId: query.seasonId ? fromIdString(query.seasonId) : undefined,
      deletedAt: null,
      moderationStatus: {
        in: ["APPROVED", "PENDING"],
      },
    };

    const [items, total] = await this.prisma.$transaction([
      this.prisma.feedPost.findMany({
        where,
        include: {
          authorAccount: true,
          assets: {
            include: {
              asset: true,
            },
            orderBy: [{ sortOrder: "asc" }],
          },
          likes: {
            where: {
              accountId: fromIdString(user.accountId),
            },
            take: 1,
          },
          comments: {
            where: {
              deletedAt: null,
              moderationStatus: {
                in: ["APPROVED", "PENDING"],
              },
              parentCommentId: null,
            },
            include: {
              authorAccount: true,
              likes: {
                where: {
                  accountId: fromIdString(user.accountId),
                },
                take: 1,
              },
            },
            orderBy: [{ createdAt: "desc" }],
            take: 2,
          },
        },
        orderBy: pagination.sortBy
          ? [{ [pagination.sortBy]: pagination.sortDir.toLowerCase() }, { id: "desc" }]
          : [{ isPinned: "desc" }, { lastInteractedAt: "desc" }, { id: "desc" }],
        skip: pagination.skip,
        take: pagination.take,
      }),
      this.prisma.feedPost.count({ where }),
    ]);

    return toPagedResponse(
      pagination,
      total,
      items.map((item) => this.toFeedPostSummary(item)),
    );
  }

  async createPost(
    user: RequestUser,
    input: {
      classId: string;
      seasonId?: string;
      studentId?: string;
      postType: "CLASS_DYNAMIC" | "HOMEWORK_SHOWCASE" | "HONOR_MOMENT" | "NOTICE";
      title?: string;
      content: string;
      assetIds?: string[];
    },
  ) {
    await this.accountScopeService.assertCanAccessClass(user, input.classId);
    if (input.studentId && user.roles.includes("PARENT")) {
      await this.accountScopeService.assertParentOwnsStudent(user.accountId, input.studentId);
    }

    const post = await this.prisma.$transaction(async (tx) => {
      const created = await tx.feedPost.create({
        data: {
          classId: fromIdString(input.classId),
          seasonId: input.seasonId ? fromIdString(input.seasonId) : undefined,
          authorAccountId: fromIdString(user.accountId),
          authorStudentId: input.studentId ? fromIdString(input.studentId) : undefined,
          postType: input.postType,
          title: input.title,
          content: input.content,
          visibility: "CLASS_ONLY",
          moderationStatus: user.roles.includes("ADMIN") || user.roles.includes("TEACHER") ? "APPROVED" : "PENDING",
          publishedAt: new Date(),
        },
      });

      if (input.assetIds?.length) {
        await tx.feedPostAsset.createMany({
          data: input.assetIds.map((assetId, index) => ({
            postId: created.id,
            assetId: fromIdString(assetId),
            sortOrder: index + 1,
          })),
        });
      }

      return tx.feedPost.findUniqueOrThrow({
        where: { id: created.id },
        include: {
          authorAccount: true,
          assets: {
            include: {
              asset: true,
            },
          },
          likes: true,
          comments: {
            include: {
              authorAccount: true,
              likes: true,
            },
          },
        },
      });
    });

    return this.toFeedPostSummary(post, user.accountId);
  }

  async createComment(
    user: RequestUser,
    postId: string,
    input: {
      studentId?: string;
      content: string;
      parentCommentId?: string;
      rootCommentId?: string;
    },
  ) {
    const post = await this.prisma.feedPost.findUnique({
      where: { id: fromIdString(postId) },
    });
    if (!post || post.deletedAt) {
      throw new NotFoundException("post not found");
    }
    await this.accountScopeService.assertCanAccessClass(user, requiredIdString(post.classId));
    if (input.studentId && user.roles.includes("PARENT")) {
      await this.accountScopeService.assertParentOwnsStudent(user.accountId, input.studentId);
    }

    const moderationEnabled = await this.isCommentModerationEnabled();
    const comment = await this.prisma.$transaction(async (tx) => {
      const created = await tx.feedComment.create({
        data: {
          postId: post.id,
          classId: post.classId,
          parentCommentId: input.parentCommentId ? fromIdString(input.parentCommentId) : undefined,
          rootCommentId: input.rootCommentId ? fromIdString(input.rootCommentId) : undefined,
          authorAccountId: fromIdString(user.accountId),
          authorStudentId: input.studentId ? fromIdString(input.studentId) : undefined,
          moderationStatus: moderationEnabled ? "PENDING" : "APPROVED",
          content: input.content,
        },
        include: {
          authorAccount: true,
          likes: {
            where: {
              accountId: fromIdString(user.accountId),
            },
            take: 1,
          },
        },
      });

      await tx.feedPost.update({
        where: { id: post.id },
        data: {
          commentCount: { increment: 1 },
          lastInteractedAt: new Date(),
        },
      });

      if (input.parentCommentId) {
        await tx.feedComment.update({
          where: { id: fromIdString(input.parentCommentId) },
          data: {
            replyCount: { increment: 1 },
          },
        });
      }

      if (requiredIdString(post.authorAccountId) !== user.accountId) {
        await this.domainEventsService.createNotification(tx, {
          recipientAccountId: post.authorAccountId,
          type: "SOCIAL",
          title: "班级动态有新评论",
          content: "你的班级动态收到了新的评论。",
          bizType: "feed_post",
          bizId: post.id,
        });
      }

      return created;
    });

    return this.toFeedCommentSummary(comment);
  }

  async togglePostLike(user: RequestUser, postId: string) {
    const post = await this.prisma.feedPost.findUnique({
      where: { id: fromIdString(postId) },
    });
    if (!post || post.deletedAt) {
      throw new NotFoundException("post not found");
    }
    await this.accountScopeService.assertCanAccessClass(user, requiredIdString(post.classId));

    const existing = await this.prisma.postLike.findFirst({
      where: {
        postId: post.id,
        accountId: fromIdString(user.accountId),
      },
    });

    if (existing) {
      await this.prisma.$transaction([
        this.prisma.postLike.delete({
          where: { id: existing.id },
        }),
        this.prisma.feedPost.update({
          where: { id: post.id },
          data: { likeCount: { decrement: 1 } },
        }),
      ]);
      return { liked: false };
    }

    await this.prisma.$transaction([
      this.prisma.postLike.create({
        data: {
          postId: post.id,
          accountId: fromIdString(user.accountId),
          studentId: user.activeChildId ? fromIdString(user.activeChildId) : undefined,
        },
      }),
      this.prisma.feedPost.update({
        where: { id: post.id },
        data: { likeCount: { increment: 1 } },
      }),
    ]);
    return { liked: true };
  }

  async toggleCommentLike(user: RequestUser, commentId: string) {
    const comment = await this.prisma.feedComment.findUnique({
      where: { id: fromIdString(commentId) },
    });
    if (!comment || comment.deletedAt) {
      throw new NotFoundException("comment not found");
    }
    await this.accountScopeService.assertCanAccessClass(user, requiredIdString(comment.classId));

    const existing = await this.prisma.commentLike.findFirst({
      where: {
        commentId: comment.id,
        accountId: fromIdString(user.accountId),
      },
    });

    if (existing) {
      await this.prisma.$transaction([
        this.prisma.commentLike.delete({
          where: { id: existing.id },
        }),
        this.prisma.feedComment.update({
          where: { id: comment.id },
          data: { likeCount: { decrement: 1 } },
        }),
      ]);
      return { liked: false };
    }

    await this.prisma.$transaction([
      this.prisma.commentLike.create({
        data: {
          commentId: comment.id,
          accountId: fromIdString(user.accountId),
          studentId: user.activeChildId ? fromIdString(user.activeChildId) : undefined,
        },
      }),
      this.prisma.feedComment.update({
        where: { id: comment.id },
        data: { likeCount: { increment: 1 } },
      }),
    ]);
    return { liked: true };
  }

  private async isCommentModerationEnabled() {
    const setting = await this.prisma.systemSetting.findUnique({
      where: {
        settingKey: "social.comment.moderation_enabled",
      },
    });
    return setting?.valueJson === true || setting?.valueJson === "true";
  }

  private toFeedCommentSummary(item: {
    id: bigint;
    postId: bigint;
    authorAccountId: bigint;
    authorStudentId: bigint | null;
    content: string;
    moderationStatus: "NONE" | "PENDING" | "APPROVED" | "REJECTED" | "HIDDEN";
    likeCount: number;
    replyCount: number;
    createdAt: Date;
    parentCommentId: bigint | null;
    rootCommentId: bigint | null;
    authorAccount: { displayName: string };
    likes?: Array<unknown>;
  }): FeedCommentSummary {
    return {
      commentId: requiredIdString(item.id),
      postId: requiredIdString(item.postId),
      authorAccountId: requiredIdString(item.authorAccountId),
      authorName: item.authorAccount.displayName,
      authorStudentId: item.authorStudentId ? requiredIdString(item.authorStudentId) : undefined,
      content: item.content,
      moderationStatus: item.moderationStatus,
      likeCount: item.likeCount,
      replyCount: item.replyCount,
      createdAt: item.createdAt.toISOString(),
      parentCommentId: item.parentCommentId ? requiredIdString(item.parentCommentId) : undefined,
      rootCommentId: item.rootCommentId ? requiredIdString(item.rootCommentId) : undefined,
      likedByCurrentUser: Boolean(item.likes?.length),
    };
  }

  private toFeedPostSummary(
    item: {
      id: bigint;
      classId: bigint;
      seasonId: bigint | null;
      postType: "CLASS_DYNAMIC" | "HOMEWORK_SHOWCASE" | "HONOR_MOMENT" | "NOTICE";
      title: string | null;
      content: string;
      authorAccountId: bigint;
      authorStudentId: bigint | null;
      moderationStatus: "NONE" | "PENDING" | "APPROVED" | "REJECTED" | "HIDDEN";
      likeCount: number;
      commentCount: number;
      publishedAt: Date;
      lastInteractedAt: Date;
      isPinned: boolean;
      authorAccount: { displayName: string };
      assets: Array<{ asset: { bucket: string; objectKey: string } }>;
      likes?: Array<unknown>;
      comments?: Array<{
        id: bigint;
        postId: bigint;
        authorAccountId: bigint;
        authorStudentId: bigint | null;
        content: string;
        moderationStatus: "NONE" | "PENDING" | "APPROVED" | "REJECTED" | "HIDDEN";
        likeCount: number;
        replyCount: number;
        createdAt: Date;
        parentCommentId: bigint | null;
        rootCommentId: bigint | null;
        authorAccount: { displayName: string };
        likes?: Array<unknown>;
      }>;
    },
    _currentAccountId?: string,
  ): FeedPostSummary {
    return {
      postId: requiredIdString(item.id),
      classId: requiredIdString(item.classId),
      seasonId: item.seasonId ? requiredIdString(item.seasonId) : undefined,
      postType: item.postType,
      title: item.title ?? undefined,
      content: item.content,
      authorAccountId: requiredIdString(item.authorAccountId),
      authorName: item.authorAccount.displayName,
      authorStudentId: item.authorStudentId ? requiredIdString(item.authorStudentId) : undefined,
      moderationStatus: item.moderationStatus,
      likeCount: item.likeCount,
      commentCount: item.commentCount,
      publishedAt: item.publishedAt.toISOString(),
      lastInteractedAt: item.lastInteractedAt.toISOString(),
      isPinned: item.isPinned,
      likedByCurrentUser: Boolean(item.likes?.length),
      assetUrls: item.assets.map((asset) => assetUrlFromRecord(asset.asset)).filter(Boolean) as string[],
      latestComments: item.comments?.map((comment) => this.toFeedCommentSummary(comment)),
    };
  }
}
