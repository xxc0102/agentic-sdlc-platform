import { getParentHome } from "../../services/api";
import { childDisplayName, formatDate, relationLabel } from "../../utils/format";
import { restoreSession } from "../../utils/page";
import { logout } from "../../utils/session";
import { confirm, navigate, showError, withLoading } from "../../utils/runtime";
import { getRuntimeConfig } from "../../utils/storage";

Page({
  data: {
    home: null,
    account: null,
    runtimeConfig: null,
    menuItems: [
      { key: "notifications", title: "消息通知", desc: "查看审核、互动和系统消息", path: "/pages/notifications/index" },
      { key: "orders", title: "订单记录", desc: "查看奖励兑换处理进度", path: "/pages/order-records/index" },
      { key: "approvals", title: "待我审核", desc: "继续处理任务与奖励审批", path: "/pages/approvals/index" },
      { key: "knowledge", title: "知识广场", desc: "继续阅读陪伴内容", path: "/pages/knowledge/index" },
    ],
  },

  onShow() {
    const session = restoreSession();
    if (!session) {
      return;
    }
    this.setData({
      account: session.account,
      runtimeConfig: getRuntimeConfig(),
    });
    this.loadData();
  },

  async loadData() {
    try {
      const home = await withLoading("加载我的", () => getParentHome());
      const children = (home.children || []).map((item) => ({
        ...item,
        displayName: childDisplayName(item),
        relationLabelText: relationLabel(item.relation),
      }));
      this.setData({
        home: {
          ...home,
          children,
        },
      });
    } catch (error) {
      showError(error);
    }
  },

  handleMenuTap(event: any) {
    const path = event.currentTarget.dataset.path;
    if (!path) {
      return;
    }
    navigate(path);
  },

  async handleLogout() {
    const confirmed = await confirm({
      title: "退出登录",
      content: "退出后将清除当前家长账号本地登录态。",
      confirmText: "退出",
    });
    if (!confirmed) {
      return;
    }
    logout();
  },

  formatDate,
});
