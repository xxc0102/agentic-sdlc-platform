import type { AccountRole, Permission } from "../../../shared-contracts/src/index.ts";

export interface RequestUser {
  accountId: string;
  username: string;
  displayName: string;
  roles: AccountRole[];
  permissions: Permission[];
  activeChildId?: string;
  sessionId?: string;
}

export interface JwtClaims {
  sub: string;
  username: string;
  displayName: string;
  roles: AccountRole[];
  permissions: Permission[];
  activeChildId?: string;
  sessionId: string;
  type: "access" | "refresh";
}
