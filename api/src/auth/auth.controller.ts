import { Body, Controller, Get, Post } from "@nestjs/common";

import { Permissions } from "../security/permissions.decorator.ts";
import { Public } from "../security/public.decorator.ts";
import { CurrentUser } from "../security/current-user.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";
import { AuthService } from "./auth.service.ts";

@Controller("auth")
export class AuthController {
  constructor(private readonly authService: AuthService) {}

  @Post("login/password")
  @Public()
  loginWithPassword(@Body() body: { username: string; password: string }) {
    return this.authService.loginWithPassword(body);
  }

  @Post("login/wechat")
  @Public()
  loginWithWechat(@Body() body: { code: string; nickName?: string; avatarUrl?: string }) {
    return this.authService.loginWithWechat(body);
  }

  @Post("bind-phone")
  @Permissions("parent:self")
  bindPhone(@CurrentUser() user: RequestUser, @Body() body: { phone: string; verificationCode: string }) {
    return this.authService.bindPhone(user, body);
  }

  @Post("refresh")
  @Public()
  refresh(@Body() body: { refreshToken: string }) {
    return this.authService.refreshToken(body);
  }

  @Post("switch-child")
  @Permissions("parent:children:switch")
  switchChild(@CurrentUser() user: RequestUser, @Body() body: { studentId: string }) {
    return this.authService.switchChild(user, body);
  }

  @Get("me")
  me(@CurrentUser() user: RequestUser) {
    return this.authService.me(user);
  }

  @Post("uploads/sign")
  createUploadSignature(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      purpose:
        | "TASK_SUBMISSION"
        | "FEED_POST"
        | "STUDENT_AVATAR"
        | "KNOWLEDGE_COVER"
        | "REWARD_COVER"
        | "COFFEE_PRODUCT";
      fileName: string;
      contentType: string;
      contentLength: number;
      studentId?: string;
    },
  ) {
    return this.authService.createUploadSignature(user, body);
  }
}
