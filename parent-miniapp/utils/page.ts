import { requireSession } from "./session";
import { reLaunch } from "./runtime";

export function ensureSessionAndRedirectHome() {
  const session = requireSession();
  if (!session) {
    return null;
  }
  return session;
}

export function restoreSession(options?: { allowLoginPage?: boolean }) {
  const pages = getCurrentPages();
  const currentRoute = pages.length ? `/${pages[pages.length - 1].route}` : "";
  const session = requireSession();

  if (!session) {
    return null;
  }

  if (!options?.allowLoginPage && currentRoute === "/pages/login/index") {
    reLaunch("/pages/home/index");
  }

  return session;
}

export function nextPageState<T>(response: { hasMore?: boolean; page?: number }, items: T[], append = false, previous: T[] = []) {
  const list = append ? previous.concat(items) : items;
  return {
    list,
    hasMore: Boolean(response?.hasMore),
    page: Number(response?.page || 1),
  };
}
