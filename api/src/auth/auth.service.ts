import {
  BadRequestException,
  ForbiddenException,
  Injectable,
  NotFoundException,
  UnauthorizedException,
} from "@nestjs/common";
import { JwtService } from "@nestjs/jwt";
import { createHmac } from "node:crypto";
import { AccountStatus } from "@prisma/client";

import type {
  AuthTokenBundle,
  BindPhoneRequest,
  ChildSeasonOverview,
  CreateUploadSignatureRequest,
  RefreshTokenRequest,
  ParentChildCard,
  PasswordLoginRequest,
  SwitchChildRequest,
  UploadSignatureSummary,
  WechatLoginRequest,
} from "../../../shared-contracts/src/index.ts";
import { resolvePermissions, resolvePrimaryRole } from "../domain/rbac.ts";
import { verifyPassword } from "../domain/password.ts";
import { assetUrlFromRecord, requiredIdString, toIsoString } from "../common/serializers.ts";
import { PrismaService } from "../prisma/prisma.service.ts";
import { RedisService } from "../cache/redis.service.ts";
import type { JwtClaims, RequestUser } from "../security/auth-context.ts";
import { AccountScopeService } from "../support/account-scope.service.ts";

type ParentBindingWithRelations = Awaited<ReturnType<AuthService["loadParentBindings"]>>;

@Injectable()
export class AuthService {
  constructor(
    private readonly prisma: PrismaService,
    private readonly jwtService: JwtService,
    private readonly redis: RedisService,
    private readonly accountScopeService: AccountScopeService,
  ) {}

  async loginWithPassword(input: PasswordLoginRequest): Promise<AuthTokenBundle> {
    const account = await this.prisma.account.findUnique({
      where: {
        username: input.username,
      },
      include: {
        roleAssignments: true,
      },
    });

    if (!account) {
      throw new UnauthorizedException("invalid username or password");
    }

    const verified = await verifyPassword(input.password, account.passwordHash);
    if (!verified) {
      throw new UnauthorizedException("invalid username or password");
    }

    this.ensureActiveAccount(account.status);

    await this.prisma.account.update({
      where: { id: account.id },
      data: { lastLoginAt: new Date() },
    });

    return this.buildAuthBundle(account.id);
  }

  async loginWithWechat(input: WechatLoginRequest): Promise<AuthTokenBundle> {
    const session = await this.exchangeWechatCode(input.code);

    let account = await this.prisma.account.findFirst({
      where: {
        OR: [
          { wechatOpenId: session.openId },
          ...(session.unionId ? [{ wechatUnionId: session.unionId }] : []),
        ],
      },
      include: {
        roleAssignments: true,
      },
    });

    if (!account) {
      account = await this.prisma.account.create({
        data: {
          username: `wx_${session.openId.slice(0, 18)}`,
          displayName: input.nickName?.trim() || "微信家长",
          wechatOpenId: session.openId,
          wechatUnionId: session.unionId,
          status: "ACTIVE",
          roleAssignments: {
            create: {
              role: "PARENT",
              isPrimary: true,
            },
          },
          parentProfile: {
            create: {
              relationLabel: "微信家长",
            },
          },
        },
        include: {
          roleAssignments: true,
        },
      });
    } else {
      this.ensureActiveAccount(account.status);
      account = await this.prisma.account.update({
        where: { id: account.id },
        data: {
          displayName: input.nickName?.trim() || account.displayName,
          wechatUnionId: session.unionId ?? account.wechatUnionId,
          lastLoginAt: new Date(),
        },
        include: {
          roleAssignments: true,
        },
      });
    }

    return this.buildAuthBundle(account.id);
  }

  async bindPhone(user: RequestUser, input: BindPhoneRequest) {
    this.ensureVerificationCode(input.verificationCode);

    await this.prisma.account.update({
      where: {
        id: BigInt(user.accountId),
      },
      data: {
        phone: input.phone,
        isPhoneVerified: true,
      },
    });

    return { success: true };
  }

  async refreshToken(input: RefreshTokenRequest): Promise<AuthTokenBundle> {
    const claims = await this.verifyRefreshToken(input.refreshToken);
    const accountId = BigInt(claims.sub);

    const sessionKey = this.refreshSessionKey(claims.sessionId);
    const storedToken = await this.redis.getString(sessionKey);
    if (process.env.REDIS_URL && (!storedToken || storedToken !== input.refreshToken)) {
      throw new UnauthorizedException("refresh token expired or rotated");
    }

    const nextBundle = await this.buildAuthBundle(accountId, claims.activeChildId, claims.sessionId);
    await this.storeRefreshSession(
      claims.sessionId,
      nextBundle.refreshToken,
      this.jwtTtlSeconds("refresh"),
    );
    return nextBundle;
  }

  async switchChild(user: RequestUser, input: SwitchChildRequest): Promise<AuthTokenBundle> {
    await this.accountScopeService.assertParentOwnsStudent(user.accountId, input.studentId);
    return this.buildAuthBundle(BigInt(user.accountId), input.studentId, user.sessionId);
  }

  async me(user: RequestUser) {
    return this.buildAuthBundle(BigInt(user.accountId), user.activeChildId, user.sessionId);
  }

  async createUploadSignature(
    user: RequestUser,
    input: CreateUploadSignatureRequest,
  ): Promise<UploadSignatureSummary> {
    const normalizedFileName = input.fileName.trim();
    if (!normalizedFileName) {
      throw new BadRequestException("fileName is required");
    }
    if (!input.contentType.includes("/")) {
      throw new BadRequestException("contentType is invalid");
    }
    if (!Number.isFinite(input.contentLength) || input.contentLength <= 0) {
      throw new BadRequestException("contentLength is invalid");
    }

    if (input.studentId) {
      await this.accountScopeService.assertCanAccessStudentSeason(user, input.studentId);
    }

    this.assertUploadPurposePermission(user, input.purpose);

    const uploadBucket = process.env.OSS_BUCKET ?? "sunny-parent";
    const publicBaseUrl = (process.env.OSS_PUBLIC_BASE_URL || process.env.OSS_ENDPOINT || "").replace(/\/$/, "");
    const method = (process.env.OSS_UPLOAD_METHOD === "POST" ? "POST" : "PUT") as "POST" | "PUT";
    const expiresInSeconds = Math.min(900, Math.max(60, Number(process.env.OSS_UPLOAD_EXPIRES_SECONDS ?? 600)));
    const now = new Date();
    const expiresAt = new Date(now.getTime() + expiresInSeconds * 1000);
    const objectKey = this.buildObjectKey(input.purpose, normalizedFileName, user.accountId, input.studentId);
    const uploadKey = `${uploadBucket}:${objectKey}`;
    const mediaAsset = await this.prisma.mediaAsset.create({
      data: {
        bucket: uploadBucket,
        objectKey,
        fileName: normalizedFileName,
        mimeType: input.contentType,
        fileSize: input.contentLength,
        purpose: this.toAssetPurpose(input.purpose),
      },
    });
    const token = this.signUploadToken({
      assetId: requiredIdString(mediaAsset.id),
      uploadKey,
      bucket: uploadBucket,
      objectKey,
      contentType: input.contentType,
      contentLength: input.contentLength,
      accountId: user.accountId,
      studentId: input.studentId,
      exp: Math.floor(expiresAt.getTime() / 1000),
    });

    const headers: Record<string, string> = {
      "content-type": input.contentType,
      "x-sunny-upload-token": token,
      "x-sunny-upload-purpose": input.purpose,
    };

    return {
      assetId: requiredIdString(mediaAsset.id),
      uploadKey,
      bucket: uploadBucket,
      objectKey,
      publicUrl: publicBaseUrl ? `${publicBaseUrl}/${objectKey}` : undefined,
      expiresAt: expiresAt.toISOString(),
      headers,
      method,
      uploadUrl: publicBaseUrl ? `${publicBaseUrl}/${objectKey}` : `oss://${uploadBucket}/${objectKey}`,
    };
  }

  async getParentChildren(user: RequestUser) {
    const bindings = await this.loadParentBindings(BigInt(user.accountId));
    return this.mapChildren(bindings);
  }

  async getParentHome(user: RequestUser, requestedStudentId?: string) {
    const bindings = await this.loadParentBindings(BigInt(user.accountId));
    const children = this.mapChildren(bindings);
    const activeChildId = requestedStudentId || user.activeChildId || children.find((item) => item.isDefault)?.studentId || children[0]?.studentId;

    let activeChild: ChildSeasonOverview | undefined;
    if (activeChildId) {
      const studentSeason = await this.prisma.studentSeason.findFirst({
        where: {
          studentId: BigInt(activeChildId),
          season: {
            status: {
              in: ["ACTIVE", "PUBLISHED"],
            },
          },
        },
        include: {
          season: true,
          classroom: true,
          student: true,
        },
        orderBy: [{ season: { startsAt: "desc" } }],
      });
      if (studentSeason) {
        const unreadNotificationCount = await this.prisma.notificationMessage.count({
          where: {
            recipientAccountId: BigInt(user.accountId),
            recipientStudentId: studentSeason.studentId,
            status: "UNREAD",
          },
        });
        activeChild = {
          studentId: requiredIdString(studentSeason.studentId),
          seasonId: requiredIdString(studentSeason.seasonId),
          seasonName: studentSeason.season.name,
          seasonStatus: studentSeason.season.status,
          classId: studentSeason.classId ? requiredIdString(studentSeason.classId) : undefined,
          className: studentSeason.classroom?.name,
          starBalance: studentSeason.currentStarBalance,
          lotteryTicketBalance: studentSeason.currentLotteryTicketBalance,
          growthValueBalance: studentSeason.currentGrowthValueBalance,
          rankScore: studentSeason.currentRankScore,
          pendingReviewCount: studentSeason.pendingReviewCount,
          taskAssignedCount: studentSeason.taskAssignedCount,
          taskApprovedCount: studentSeason.taskApprovedCount,
          taskRejectedCount: studentSeason.taskRejectedCount,
          unreadNotificationCount,
        };
      }
    }

    return {
      accountId: user.accountId,
      displayName: user.displayName,
      defaultChildId: children.find((item) => item.isDefault)?.studentId,
      children,
      activeChild,
    };
  }

  async buildAuthBundle(
    accountId: bigint,
    requestedChildId?: string,
    sessionId?: string,
  ): Promise<AuthTokenBundle> {
    const account = await this.prisma.account.findUnique({
      where: { id: accountId },
      include: {
        roleAssignments: true,
      },
    });
    if (!account) {
      throw new NotFoundException("account not found");
    }

    this.ensureActiveAccount(account.status);

    const bindings = await this.loadParentBindings(account.id);
    const children = this.mapChildren(bindings);
    const activeChildId =
      requestedChildId ||
      children.find((item) => item.isDefault)?.studentId ||
      children[0]?.studentId;

    const roles = account.roleAssignments.map((assignment) => assignment.role);
    const permissions = resolvePermissions(roles);
    const primaryRole = resolvePrimaryRole(roles);
    const claims: JwtClaims = {
      sub: requiredIdString(account.id),
      username: account.username,
      displayName: account.displayName,
      roles,
      permissions,
      activeChildId,
      sessionId: sessionId ?? this.generateSessionId(account.id),
      type: "access",
    };

    const accessTtlSeconds = this.jwtTtlSeconds("access");
    const refreshTtlSeconds = this.jwtTtlSeconds("refresh");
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

    await this.storeRefreshSession(claims.sessionId, refreshToken, refreshTtlSeconds);

    return {
      accessToken,
      accessTokenExpiresAt: new Date(Date.now() + accessTtlSeconds * 1000).toISOString(),
      refreshToken,
      refreshTokenExpiresAt: new Date(Date.now() + refreshTtlSeconds * 1000).toISOString(),
      account: {
        id: requiredIdString(account.id),
        username: account.username,
        displayName: account.displayName,
        status: account.status,
        primaryRole,
        roles,
        permissions,
        activeChildId,
      },
      children,
    };
  }

  private jwtTtlSeconds(type: "access" | "refresh") {
    return Number(
      type === "access"
        ? process.env.JWT_ACCESS_TTL_SECONDS ?? 60 * 60 * 12
        : process.env.JWT_REFRESH_TTL_SECONDS ?? 60 * 60 * 24 * 30,
    );
  }

  private async verifyRefreshToken(refreshToken: string) {
    try {
      const payload = await this.jwtService.verifyAsync<JwtClaims>(refreshToken, {
        secret: process.env.JWT_REFRESH_SECRET ?? "sunny-parent-refresh-secret",
      });
      if (payload.type !== "refresh") {
        throw new UnauthorizedException("invalid token type");
      }
      if (!payload.sessionId) {
        throw new UnauthorizedException("refresh token session missing");
      }
      return payload;
    } catch (error) {
      if (error instanceof UnauthorizedException) {
        throw error;
      }
      throw new UnauthorizedException("invalid refresh token");
    }
  }

  private generateSessionId(accountId: bigint) {
    return `${accountId}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  }

  private refreshSessionKey(sessionId: string) {
    return `auth:refresh:${sessionId}`;
  }

  private async storeRefreshSession(sessionId: string, token: string, ttlSeconds: number) {
    await this.redis.setString(this.refreshSessionKey(sessionId), token, ttlSeconds);
  }

  private buildObjectKey(
    purpose: CreateUploadSignatureRequest["purpose"],
    fileName: string,
    accountId: string,
    studentId?: string,
  ) {
    const safeName = fileName.replace(/[^a-zA-Z0-9._-]/g, "_");
    const date = new Date().toISOString().slice(0, 10).replace(/-/g, "");
    const studentFragment = studentId ? `/student-${studentId}` : "";
    const uniqueFragment = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    return `${purpose.toLowerCase()}/account-${accountId}${studentFragment}/${date}/${uniqueFragment}-${safeName}`;
  }

  private assertUploadPurposePermission(
    user: RequestUser,
    purpose: CreateUploadSignatureRequest["purpose"],
  ) {
    if (purpose === "TASK_SUBMISSION" && !user.permissions.includes("task:submit")) {
      throw new ForbiddenException("upload purpose requires task submission permission");
    }
    if (purpose === "FEED_POST" && !user.permissions.includes("feed:write")) {
      throw new ForbiddenException("upload purpose requires feed write permission");
    }
    if (
      (purpose === "STUDENT_AVATAR" || purpose === "KNOWLEDGE_COVER" || purpose === "REWARD_COVER") &&
      !(user.roles.includes("TEACHER") || user.roles.includes("ADMIN"))
    ) {
      throw new ForbiddenException("upload purpose is outside current account scope");
    }
    if (purpose === "COFFEE_PRODUCT" && !user.permissions.includes("coffee:upload")) {
      throw new ForbiddenException("upload purpose requires coffee upload permission");
    }
  }

  private toAssetPurpose(purpose: CreateUploadSignatureRequest["purpose"]) {
    switch (purpose) {
      case "TASK_SUBMISSION":
        return "TASK_PROOF" as const;
      case "FEED_POST":
        return "POST" as const;
      case "STUDENT_AVATAR":
        return "AVATAR" as const;
      case "KNOWLEDGE_COVER":
        return "KNOWLEDGE" as const;
      case "REWARD_COVER":
        return "REWARD" as const;
      case "COFFEE_PRODUCT":
        return "ICON" as const;
      default:
        return "OTHER" as const;
    }
  }

  private signUploadToken(payload: Record<string, unknown>) {
    const secret = process.env.OSS_UPLOAD_SECRET ?? process.env.JWT_ACCESS_SECRET ?? "sunny-parent-upload-secret";
    const body = JSON.stringify(payload);
    const sig = createHmac("sha256", secret).update(body).digest("base64url");
    return Buffer.from(JSON.stringify({ payload, sig })).toString("base64url");
  }

  private async loadParentBindings(accountId: bigint) {
    return this.prisma.parentChildBinding.findMany({
      where: {
        parentAccountId: accountId,
        status: "ACTIVE",
      },
      include: {
        student: {
          include: {
            avatarAsset: true,
            classMemberships: {
              where: {
                status: "ACTIVE",
                leftAt: null,
              },
              orderBy: [{ joinedAt: "desc" }],
              take: 1,
              include: {
                classroom: {
                  include: {
                    school: true,
                  },
                },
              },
            },
            seasons: {
              where: {
                season: {
                  status: {
                    in: ["ACTIVE", "PUBLISHED"],
                  },
                },
              },
              orderBy: [{ season: { startsAt: "desc" } }],
              take: 1,
              include: {
                season: true,
              },
            },
          },
        },
      },
      orderBy: [{ isDefault: "desc" }, { boundAt: "asc" }],
    });
  }

  private mapChildren(bindings: ParentBindingWithRelations): ParentChildCard[] {
    return bindings.map((binding) => {
      const classMembership = binding.student.classMemberships[0];
      const season = binding.student.seasons[0];
      return {
        bindingId: requiredIdString(binding.id),
        studentId: requiredIdString(binding.studentId),
        studentName: binding.student.realName,
        studentNo: binding.student.studentNo,
        relation: binding.relation,
        status: binding.status,
        isDefault: binding.isDefault,
        classId: classMembership?.classId ? requiredIdString(classMembership.classId) : undefined,
        className: classMembership?.classroom.name,
        schoolName: classMembership?.classroom.school.name,
        seasonId: season?.seasonId ? requiredIdString(season.seasonId) : undefined,
        seasonName: season?.season.name,
        avatarUrl: assetUrlFromRecord(binding.student.avatarAsset),
      };
    });
  }

  private ensureActiveAccount(status: AccountStatus) {
    if (status !== "ACTIVE") {
      throw new UnauthorizedException("account is not active");
    }
  }

  private ensureVerificationCode(verificationCode: string) {
    const bypassCode = process.env.PHONE_VERIFICATION_BYPASS_CODE ?? "123456";
    if (verificationCode !== bypassCode) {
      throw new BadRequestException("invalid phone verification code");
    }
  }

  private async exchangeWechatCode(code: string) {
    const appId = process.env.WECHAT_APP_ID;
    const secret = process.env.WECHAT_APP_SECRET;
    const useMock = !appId || !secret || code.startsWith("mock:");

    if (useMock) {
      const suffix = code.replace(/^mock:/, "") || "local-parent";
      return {
        openId: `wx_open_${suffix}`,
        unionId: `wx_union_${suffix}`,
      };
    }

    const url = new URL("https://api.weixin.qq.com/sns/jscode2session");
    url.searchParams.set("appid", appId);
    url.searchParams.set("secret", secret);
    url.searchParams.set("js_code", code);
    url.searchParams.set("grant_type", "authorization_code");

    const response = await fetch(url);
    if (!response.ok) {
      throw new UnauthorizedException("wechat login request failed");
    }
    const payload = (await response.json()) as {
      openid?: string;
      unionid?: string;
      errcode?: number;
      errmsg?: string;
    };
    if (!payload.openid) {
      throw new UnauthorizedException(payload.errmsg ?? "wechat login failed");
    }

    return {
      openId: payload.openid,
      unionId: payload.unionid,
    };
  }
}
