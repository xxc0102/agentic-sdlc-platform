import type { AuthTokenBundle, ParentChildCard } from "../types/models";
import { clearSession, getSession, saveSession } from "./storage";

export function requireSession(): AuthTokenBundle | null {
  const session = getSession();
  if (!session) {
    wx.reLaunch({
      url: "/pages/login/index",
    });
    return null;
  }
  return session;
}

export function getActiveChild(session?: AuthTokenBundle | null): ParentChildCard | undefined {
  const current = session || getSession();
  if (!current) {
    return undefined;
  }
  const activeChildId = current.account.activeChildId || current.children.find((item) => item.isDefault)?.studentId;
  return current.children.find((item) => item.studentId === activeChildId) || current.children[0];
}

export function updateSession(session: AuthTokenBundle) {
  saveSession(session);
  return session;
}

export function logout() {
  clearSession();
  wx.reLaunch({
    url: "/pages/login/index",
  });
}
