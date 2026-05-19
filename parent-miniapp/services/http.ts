import { clearSession, getRuntimeConfig, getSession } from "../utils/storage";
import { extractErrorMessage } from "../utils/runtime";

interface RequestOptions {
  url: string;
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  data?: Record<string, any>;
  auth?: boolean;
}

export function request<T>(options: RequestOptions): Promise<T> {
  const config = getRuntimeConfig();
  const session = getSession();

  return new Promise((resolve, reject) => {
    wx.request({
      url: `${config.apiBaseUrl}${options.url}`,
      method: options.method || "GET",
      data: options.data,
      timeout: 15000,
      header: {
        "content-type": "application/json",
        ...(options.auth === false || !session
          ? {}
          : {
              Authorization: `Bearer ${session.accessToken}`,
            }),
      },
      success: (response: any) => {
        if (response.statusCode >= 200 && response.statusCode < 300) {
          resolve(response.data as T);
          return;
        }

        if (response.statusCode === 401) {
          clearSession();
          redirectToLogin();
        }

        reject(normalizeError(response.data, response.statusCode));
      },
      fail: (error: any) => {
        reject(normalizeError(error));
      },
    });
  });
}

function normalizeError(payload: any, statusCode?: number) {
  const message = extractErrorMessage(payload) || `请求失败${statusCode ? ` (${statusCode})` : ""}`;
  return {
    message,
    statusCode,
    payload,
  };
}

function redirectToLogin() {
  const pages = typeof getCurrentPages === "function" ? getCurrentPages() : [];
  const current = pages.length ? pages[pages.length - 1] : null;
  if (current?.route === "pages/login/index") {
    return;
  }
  wx.reLaunch({
    url: "/pages/login/index",
  });
}
