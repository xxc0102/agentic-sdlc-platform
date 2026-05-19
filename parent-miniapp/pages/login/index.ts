import { loginWithWechat } from "../../services/api";
import { updateSession } from "../../utils/session";
import { reLaunch, showError, withLoading } from "../../utils/runtime";
import { getRuntimeConfig, getSession, saveRuntimeConfig } from "../../utils/storage";

Page({
  data: {
    apiBaseUrl: "",
    mockWechatSuffix: "",
    displayName: "陈女士",
    useMockWechat: true,
    loggingIn: false,
  },

  onLoad() {
    if (getSession()) {
      reLaunch("/pages/home/index");
      return;
    }
    const config = getRuntimeConfig();
    this.setData({
      apiBaseUrl: config.apiBaseUrl,
      mockWechatSuffix: config.mockWechatSuffix,
      useMockWechat: config.useMockWechat,
    });
  },

  handleApiInput(event: any) {
    this.setData({ apiBaseUrl: event.detail.value });
  },

  handleSuffixInput(event: any) {
    this.setData({ mockWechatSuffix: event.detail.value });
  },

  handleNameInput(event: any) {
    this.setData({ displayName: event.detail.value });
  },

  handleToggleMock(event: any) {
    this.setData({
      useMockWechat: Boolean(event.detail.value.length),
    });
  },

  async handleLogin() {
    if (this.data.loggingIn) {
      return;
    }

    const apiBaseUrl = String(this.data.apiBaseUrl || "").trim().replace(/\/$/, "");
    if (!apiBaseUrl) {
      wx.showToast({ title: "请先填写接口地址", icon: "none" });
      return;
    }

    const runtimeConfig = saveRuntimeConfig({
      apiBaseUrl,
      useMockWechat: this.data.useMockWechat,
      mockWechatSuffix: String(this.data.mockWechatSuffix || "parent_chen").trim() || "parent_chen",
    });

    this.setData({ loggingIn: true });
    try {
      const code = runtimeConfig.useMockWechat
        ? `mock:${runtimeConfig.mockWechatSuffix}`
        : await this.fetchWechatCode();
      const session = await withLoading("登录中", () =>
        loginWithWechat({
          code,
          nickName: this.data.displayName || "微信家长",
        }),
      );
      updateSession(session);
      reLaunch("/pages/home/index");
    } catch (error) {
      showError(error, "登录失败，请检查后端是否可用");
    } finally {
      this.setData({ loggingIn: false });
    }
  },

  fetchWechatCode(): Promise<string> {
    return new Promise((resolve, reject) => {
      wx.login({
        success: (result: any) => {
          if (!result.code) {
            reject(new Error("未获取到微信登录 code"));
            return;
          }
          resolve(result.code);
        },
        fail: reject,
      });
    });
  },
});
