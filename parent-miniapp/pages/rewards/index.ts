import { createRewardOrder, getParentHome, listRewardItems, switchChild } from "../../services/api";
import {
  formatDateTime,
  rewardPriceText,
  rewardStockLabel,
  rewardTypeLabel,
} from "../../utils/format";
import { requireSession, updateSession } from "../../utils/session";
import { navigate, promptText, showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    home: null,
    activeChildCard: null,
    items: [],
    page: 1,
    pageSize: 10,
    hasMore: false,
    loading: true,
    loadingMore: false,
  },

  onShow() {
    const session = requireSession();
    if (!session) {
      return;
    }
    this.loadData(session.account.activeChildId, 1, false);
  },

  async loadData(studentId?: string, page = 1, append = false) {
    try {
      this.setData({
        loading: page === 1 && !append,
        loadingMore: append,
      });
      const home = await withLoading(page === 1 && !append ? "加载商城" : "加载更多", () => getParentHome(studentId));
      const activeChild = home.activeChild;
      const response = activeChild
        ? await listRewardItems({
            seasonId: activeChild.seasonId,
            classId: activeChild.classId,
            page,
            pageSize: this.data.pageSize,
            sortBy: "createdAt",
            sortDir: "DESC",
          })
        : { items: [], hasMore: false };

      const items = (response.items || []).map((item) => ({
        ...item,
        rewardTypeLabelText: rewardTypeLabel(item.rewardType),
        priceText: rewardPriceText(item),
        stockText: rewardStockLabel(item),
        limitText: item.perChildLimit ? `每个孩子限兑 ${item.perChildLimit} 次` : "不限次数",
      }));

      this.setData({
        home,
        activeChildCard: (home.children || []).find((item) => item.studentId === activeChild?.studentId) || null,
        items: append ? this.data.items.concat(items) : items,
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

  async handleSwitchChild(event: any) {
    try {
      const session = await withLoading("切换孩子", () => switchChild(event.detail.studentId));
      updateSession(session);
      this.loadData(event.detail.studentId, 1, false);
    } catch (error) {
      showError(error);
    }
  },

  async handleCreateOrder(event: any) {
    const rewardIndex = Number(event.currentTarget.dataset.index);
    const rewardItem = this.data.items[rewardIndex];
    const activeChild = this.data.home?.activeChild;
    if (!rewardItem?.rewardItemId || !activeChild?.studentId) {
      return;
    }

    try {
      const payload: Record<string, any> = {
        rewardItemId: rewardItem.rewardItemId,
        studentId: activeChild.studentId,
        seasonId: activeChild.seasonId,
      };

      if (rewardItem.requiresPromiseNote) {
        const promiseNote = await promptText({
          title: "填写家庭承诺",
          placeholder: "例如：周末一起去科技馆",
          confirmText: "继续",
        });
        if (promiseNote === null) {
          return;
        }
        payload.promiseNote = promiseNote;
      }

      if (rewardItem.requiresShipping) {
        const consignee = await promptText({
          title: "收货人",
          placeholder: "请输入收货人姓名",
          confirmText: "继续",
        });
        if (consignee === null) {
          return;
        }
        const mobile = await promptText({
          title: "联系电话",
          placeholder: "请输入联系电话",
          confirmText: "继续",
        });
        if (mobile === null) {
          return;
        }
        const address = await promptText({
          title: "收货地址",
          placeholder: "请输入详细地址",
          confirmText: "提交",
        });
        if (address === null) {
          return;
        }
        payload.shippingAddress = {
          consignee,
          mobile,
          address,
        };
      }

      const order = await withLoading("提交兑换", () => createRewardOrder(payload));
      wx.showToast({
        title: "兑换申请已提交",
        icon: "success",
      });
      navigate("/pages/order-records/index", {
        highlightOrderId: order.orderId,
      });
    } catch (error) {
      showError(error);
    }
  },

  handleLoadMore() {
    if (!this.data.hasMore || this.data.loadingMore) {
      return;
    }
    this.loadData(this.data.home?.activeChild?.studentId, this.data.page + 1, true);
  },

  handleOpenOrders() {
    navigate("/pages/order-records/index");
  },

  formatDateTime,
});
