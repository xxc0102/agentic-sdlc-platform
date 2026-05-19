import { Injectable, UnauthorizedException } from "@nestjs/common";

import { assetUrlFromRecord, requiredIdString } from "../common/serializers.ts";
import { AuthService } from "../auth/auth.service.ts";
import { parentOpsRoutes } from "./admin-menu.seed.ts";
import type { RequestUser } from "../security/auth-context.ts";

@Injectable()
export class AdminCompatService {
  constructor(private readonly authService: AuthService) {}

  async login(input: { userName?: string; password?: string }) {
    const bundle = await this.authService.loginWithPassword({
      username: String(input.userName ?? ""),
      password: String(input.password ?? ""),
    });
    return {
      token: `Bearer ${bundle.accessToken}`,
      refreshToken: bundle.refreshToken,
    };
  }

  async getUserInfo(user: RequestUser) {
    const bundle = await this.authService.me(user);
    const account = bundle.account;
    const adminRoles = account.roles.includes("ADMIN")
      ? ["R_SUPER", "R_ADMIN"]
      : account.roles.includes("TEACHER")
        ? ["R_ADMIN"]
        : ["R_USER"];
    const buttons = [
      "view",
      "sync",
      "edit",
      "unbind",
      "assign",
      "archive",
      "create",
      "publish",
      "close",
      "approve",
      "reject",
      "settle",
      "pin",
      "delete",
      "export",
      "reset",
      "offline",
      "deliver",
      "refund",
      "revoke",
      "refresh",
      "recover",
      "pay",
      "start",
      "complete",
      "detail",
      "stock",
    ];
    return {
      buttons,
      roles: adminRoles,
      userId: Number(account.id),
      userName: account.displayName,
      email: "",
      avatar: "",
    };
  }

  async getMenuList(user: RequestUser) {
    const info = await this.getUserInfo(user);
    const roles = new Set(info.roles);
    return parentOpsRoutes.filter((route) => {
      if (route.path !== "/coffee-ops") {
        return false;
      }
      const routeRoles = Array.isArray(route.meta?.roles) ? route.meta.roles : [];
      return routeRoles.length === 0 || routeRoles.some((role) => roles.has(role));
    });
  }
}
