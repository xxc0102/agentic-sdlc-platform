import type { AccountRole, Permission } from "../../../shared-contracts/src/index.ts";

const rolePermissions: Record<AccountRole, Permission[]> = {
  PARENT: [
    "parent:self",
    "parent:children:read",
    "parent:children:switch",
    "task:read",
    "task:submit",
    "task:create-family",
    "approval:read",
    "approval:decide",
    "feed:read",
    "feed:write",
    "feed:comment",
    "feed:like",
    "leaderboard:read",
    "knowledge:read",
    "reward:read",
    "reward:redeem",
    "notification:read",
  ],
  TEACHER: [
    "task:read",
    "approval:read",
    "feed:read",
    "feed:write",
    "feed:comment",
    "feed:like",
    "leaderboard:read",
    "knowledge:read",
    "reward:read",
    "teacher:manage",
    "classroom:manage",
    "student:manage",
    "season:manage",
    "task:assign-school",
    "notification:write",
  ],
  ADMIN: [
    "teacher:manage",
    "classroom:manage",
    "student:manage",
    "season:manage",
    "task:assign-school",
    "reward:read",
    "reward:manage",
    "notification:write",
    "message:dispatch",
    "rbac:grant",
    "coffee:store:read",
    "coffee:table:read",
    "coffee:category:manage",
    "coffee:product:manage",
    "coffee:spec:manage",
    "coffee:order:read",
    "coffee:order:write",
    "coffee:order:queue",
    "coffee:refund:manage",
    "coffee:upload",
    "admin:all",
  ],
  STUDENT: ["task:read", "leaderboard:read", "knowledge:read"],
};

const rolePriority: AccountRole[] = ["ADMIN", "TEACHER", "PARENT", "STUDENT"];

export function resolvePermissions(roles: AccountRole[]): Permission[] {
  const merged = new Set<Permission>();
  for (const role of roles) {
    for (const permission of rolePermissions[role] ?? []) {
      merged.add(permission);
    }
  }
  if (roles.includes("ADMIN")) {
    merged.add("admin:all");
  }
  return [...merged];
}

export function resolvePrimaryRole(roles: AccountRole[]): AccountRole {
  return rolePriority.find((role) => roles.includes(role)) ?? "PARENT";
}

export function hasPermission(
  permissions: readonly Permission[],
  required: Permission | readonly Permission[],
): boolean {
  if (permissions.includes("admin:all")) {
    return true;
  }

  if (Array.isArray(required)) {
    return required.every((permission) => permissions.includes(permission));
  }

  return permissions.includes(required);
}
