import { Body, Controller, Post } from "@nestjs/common";

import { AuthService } from "./auth.service.ts";
import { CurrentUser } from "../security/current-user.decorator.ts";
import type { RequestUser } from "../security/auth-context.ts";

@Controller("uploads")
export class UploadsController {
  constructor(private readonly authService: AuthService) {}

  @Post("policy")
  createUploadPolicyCompat(
    @CurrentUser() user: RequestUser,
    @Body()
    body: {
      fileName: string;
      mimeType?: string;
      contentType?: string;
      contentLength?: number;
      directory?: string;
      bizType?:
        | "TASK_SUBMISSION"
        | "FEED_POST"
        | "STUDENT_AVATAR"
        | "KNOWLEDGE_COVER"
        | "REWARD_COVER"
        | "COFFEE_PRODUCT";
      purpose?:
        | "TASK_SUBMISSION"
        | "FEED_POST"
        | "STUDENT_AVATAR"
        | "KNOWLEDGE_COVER"
        | "REWARD_COVER"
        | "COFFEE_PRODUCT";
      studentId?: string;
    },
  ) {
    const contentType = body.contentType || body.mimeType || "image/jpeg";
    const contentLength = Math.max(1, Number(body.contentLength ?? 1024));
    return this.authService.createUploadSignature(user, {
      purpose: body.purpose || body.bizType || "TASK_SUBMISSION",
      fileName: body.fileName,
      contentType,
      contentLength,
      studentId: body.studentId,
    }).then((result) => ({
      ...result,
      fileUrl: result.publicUrl,
      publicUrl: result.publicUrl,
      fileFieldName: "file",
    }));
  }
}
