import { listNotifications, markNotificationRead } from "../../services/api";
import {
  formatDateTime,
  notificationStatusLabel,
  notificationTypeLabel,
} from "../../utils/format";
import { restoreSession } from "../../utils/page";
import { navigate, showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    notifications: [],
    page: 1,
    pageSize: 10,
    hasMore: false,
    loading: true,
    loadingMore: false,
    currentStatus: "UNREAD",
    statusOptions: [
      { label: "未读", value: "UNREAD" },
      { label: "全部", value: "" },
      { label: "已读", value: "READ" },
    ],
  },

  onShow() {
    const session = restoreSession();
    if (!session) {
      return;
    }
    this.loadData(1, false);
  },

  async loadData(page = 1, append = false) {
    try {
      this.setData({
        loading: page === 1 && !append,
        loadingMore: append,
      });
      const response = await withLoading(page === 1 && !append ? "加载通知" : "加载更多", () =>
        listNotifications({
          status: this.data.currentStatus || undefined,
          page,
          pageSize: this.data.pageSize,
          sortBy: "createdAt",
          sortDir: "DESC",
        }),
      );
      const notifications = (response.items || []).map((item) => ({
        ...item,
        typeLabel: notificationTypeLabel(item),
        statusLabel: notificationStatusLabel(item.status),
        createdAtText: formatDateTime(item.createdAt),
      }));
      this.setData({
        notifications: append ? this.data.notifications.concat(notifications) : notifications,
        page,
        hasMore: Boolean(response.hasMore),
        loading: false,
        loadingMore: false,
      });
    } catch (error) {
      this.setData({
        loading: false,
        loadingMore: false,
      });
      showError(error);
    }
  },

  handleStatusTap(event: any) {
    const currentStatus = event.currentTarget.dataset.value || "";
    if (currentStatus === this.data.currentStatus) {
      return;
    }
    this.setData({
      currentStatus,
    });
    this.loadData(1, false);
  },

  async handleRead(event: any) {
    const index = Number(event.currentTarget.dataset.index);
    const notification = this.data.notifications[index];
    if (!notification?.notificationId || notification.status === "READ") {
      this.handleJumpByNotification(notification);
      return;
    }
    try {
      await withLoading("处理中", () => markNotificationRead(notification.notificationId));
      this.handleJumpByNotification(notification);
      this.loadData(1, false);
    } catch (error) {
      showError(error);
    }
  },

  handleLoadMore() {
    if (!this.data.hasMore || this.data.loadingMore) {
      return;
    }
    this.loadData(this.data.page + 1, true);
  },

  handleJumpByNotification(notification: any) {
    if (!notification) {
      return;
    }
    if (notification.bizType === "REWARD_ORDER" || notification.type === "REWARD") {
      navigate("/pages/order-records/index", {
        highlightOrderId: notification.bizId,
      });
      return;
    }
    if (notification.bizType === "KNOWLEDGE_CONTENT" && notification.bizId) {
      navigate("/pages/knowledge-detail/index", {
        contentId: notification.bizId,
      });
      return;
    }
    if (notification.type === "SOCIAL") {
      navigate("/pages/feed/index");
      return;
    }
    if (notification.type === "AUDIT") {
      navigate("/pages/approvals/index");
      return;
    }
    navigate("/pages/home/index");
  },
});
