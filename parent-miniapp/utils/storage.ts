import type { AuthTokenBundle, RuntimeConfig } from "../types/models";

const SESSION_KEY = "sunny-parent-session-v1";
const CONFIG_KEY = "sunny-parent-config-v1";

const DEFAULT_CONFIG: RuntimeConfig = {
  apiBaseUrl: "https://api-parent.sunnyking.example.com",
  useMockWechat: true,
  mockWechatSuffix: "parent_chen",
};

function isRuntimeReady() {
  return typeof wx !== "undefined" && typeof wx.getStorageSync === "function";
}

export function getRuntimeConfig(): RuntimeConfig {
  if (!isRuntimeReady()) {
    return { ...DEFAULT_CONFIG };
  }

  try {
    const saved = wx.getStorageSync(CONFIG_KEY);
    if (!saved || typeof saved !== "object") {
      return { ...DEFAULT_CONFIG };
    }
    return {
      ...DEFAULT_CONFIG,
      ...saved,
      apiBaseUrl: String(saved.apiBaseUrl || DEFAULT_CONFIG.apiBaseUrl).replace(/\/$/, ""),
    };
  } catch {
    return { ...DEFAULT_CONFIG };
  }
}

export function saveRuntimeConfig(nextConfig: Partial<RuntimeConfig>) {
  const merged = {
    ...getRuntimeConfig(),
    ...nextConfig,
  };
  merged.apiBaseUrl = merged.apiBaseUrl.replace(/\/$/, "");
  if (isRuntimeReady()) {
    wx.setStorageSync(CONFIG_KEY, merged);
  }
  const app = getApp<any>();
  if (app?.setRuntimeConfig) {
    app.setRuntimeConfig(merged);
  }
  return merged;
}

export function getSession(): AuthTokenBundle | null {
  if (!isRuntimeReady()) {
    return null;
  }

  try {
    return wx.getStorageSync(SESSION_KEY) || null;
  } catch {
    return null;
  }
}

export function saveSession(session: AuthTokenBundle | null) {
  if (isRuntimeReady()) {
    if (session) {
      wx.setStorageSync(SESSION_KEY, session);
    } else {
      wx.removeStorageSync(SESSION_KEY);
    }
  }
  const app = getApp<any>();
  if (app?.setSession) {
    app.setSession(session);
  }
}

export function clearSession() {
  saveSession(null);
}
