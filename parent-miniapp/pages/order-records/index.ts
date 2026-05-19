import { listRewardOrders } from "../../services/api";
import {
  formatDateTime,
  rewardFulfillmentLabel,
  rewardOrderStatusLabel,
  rewardTypeLabel,
} from "../../utils/format";
import { restoreSession } from "../../utils/page";
import { showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    orders: [],
    page: 1,
    pageSize: 10,
    hasMore: false,
    loading: true,
    loadingMore: false,
    highlightOrderId: "",
    currentStatus: "",
    statusOptions: [
      { label: "全部", value: "" },
      { label: "待审核", value: "PENDING" },
      { label: "已通过", value: "APPROVED" },
      { label: "已完成", value: "COMPLETED" },
      { label: "已驳回", value: "REJECTED" },
    ],
  },

  onLoad(query: any) {
    this.setData({
      highlightOrderId: query?.highlightOrderId || "",
    });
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
      const response = await withLoading(page === 1 && !append ? "加载订单" : "加载更多", () =>
        listRewardOrders({
          status: this.data.currentStatus || undefined,
          page,
          pageSize: this.data.pageSize,
          sortBy: "createdAt",
          sortDir: "DESC",
        }),
      );
      const orders = (response.items || []).map((item) => ({
        ...item,
        rewardTypeLabelText: rewardTypeLabel(item.rewardType),
        statusLabel: rewardOrderStatusLabel(item),
        fulfillmentLabel: rewardFulfillmentLabel(item),
        createdAtText: formatDateTime(item.createdAt),
        highlight: item.orderId === this.data.highlightOrderId,
      }));
      this.setData({
        orders: append ? this.data.orders.concat(orders) : orders,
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

  handleLoadMore() {
    if (!this.data.hasMore || this.data.loadingMore) {
      return;
    }
    this.loadData(this.data.page + 1, true);
  },
});
