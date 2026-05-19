import { CanActivate, ExecutionContext, ForbiddenException, Injectable } from "@nestjs/common";
import { Reflector } from "@nestjs/core";

import { hasPermission } from "../domain/rbac.ts";
import type { RequestUser } from "./auth-context.ts";
import { PERMISSIONS_KEY } from "./permissions.decorator.ts";
import { IS_PUBLIC_KEY } from "./public.decorator.ts";

@Injectable()
export class PermissionsGuard implements CanActivate {
  constructor(private readonly reflector: Reflector) {}

  canActivate(context: ExecutionContext): boolean {
    const isPublic = this.reflector.getAllAndOverride<boolean>(IS_PUBLIC_KEY, [
      context.getHandler(),
      context.getClass(),
    ]);
    if (isPublic) {
      return true;
    }

    const required = this.reflector.getAllAndOverride<string[]>(PERMISSIONS_KEY, [
      context.getHandler(),
      context.getClass(),
    ]);
    if (!required?.length) {
      return true;
    }

    const request = context.switchToHttp().getRequest();
    const user = request.user as RequestUser | undefined;
    if (!user || !hasPermission(user.permissions, required as never)) {
      throw new ForbiddenException("missing required permission");
    }
    return true;
  }
}
