import {
  CanActivate,
  ExecutionContext,
  Injectable,
  UnauthorizedException,
} from "@nestjs/common";
import { JwtService } from "@nestjs/jwt";
import { Reflector } from "@nestjs/core";

import type { JwtClaims } from "./auth-context.ts";
import { IS_PUBLIC_KEY } from "./public.decorator.ts";

@Injectable()
export class BearerAuthGuard implements CanActivate {
  constructor(
    private readonly reflector: Reflector,
    private readonly jwtService: JwtService,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const isPublic = this.reflector.getAllAndOverride<boolean>(IS_PUBLIC_KEY, [
      context.getHandler(),
      context.getClass(),
    ]);
    if (isPublic) {
      return true;
    }

    const request = context.switchToHttp().getRequest();
    const authorization = String(request.headers?.authorization ?? "");
    if (!authorization.startsWith("Bearer ")) {
      throw new UnauthorizedException("missing bearer token");
    }

    const token = authorization.slice("Bearer ".length);
    try {
      const payload = await this.jwtService.verifyAsync<JwtClaims>(token, {
        secret: process.env.JWT_ACCESS_SECRET ?? "sunny-parent-access-secret",
      });
      if (payload.type !== "access") {
        throw new UnauthorizedException("invalid token type");
      }
      request.user = {
        accountId: payload.sub,
        username: payload.username,
        displayName: payload.displayName,
        roles: payload.roles,
        permissions: payload.permissions,
        activeChildId: payload.activeChildId,
        sessionId: payload.sessionId,
      };
      return true;
    } catch (error) {
      if (error instanceof UnauthorizedException) {
        throw error;
      }
      throw new UnauthorizedException("invalid bearer token");
    }
  }
}
