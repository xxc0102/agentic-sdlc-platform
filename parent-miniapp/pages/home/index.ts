import { getParentHome, switchChild } from "../../services/api";
import { childDisplayName } from "../../utils/format";
import { requireSession, updateSession } from "../../utils/session";
import { navigate, showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    loading: true,
    home: null,
    activeChildName: "",
    quickEntries: [
      { key: "season", title: "成长赛季", desc: "查看任务与进度", path: "/pages/season/index" },
      { key: "approvals", title: "待我审核", desc: "任务与奖励审批", path: "/pages/approvals/index" },
      { key: "family", title: "家庭补充任务", desc: "只给自己孩子布置", path: "/pages/family-task/index" },
      { key: "feed", title: "班级动态", desc: "点赞评论真实互动", path: "/pages/feed/index" },
      { key: "leaderboard", title: "段位榜单", desc: "查看班级排行", path: "/pages/leaderboard/index" },
      { key: "knowledge", title: "知识广场", desc: "陪伴内容与方法", path: "/pages/knowledge/index" },
      { key: "rewards", title: "成长商城", desc: "兑换虚拟与实物奖励", path: "/pages/rewards/index" },
      { key: "messages", title: "消息通知", desc: "审核与互动提醒", path: "/pages/notifications/index" },
    ],
  },

  onShow() {
    const session = requireSession();
    if (!session) {
      return;
    }
    this.loadPage(session.account.activeChildId);
  },

  async loadPage(studentId?: string) {
    try {
      const home = await withLoading("加载首页", () => getParentHome(studentId));
      const activeChild = home.children.find((item) => item.studentId === home.activeChild?.studentId) || home.children[0];
      this.setData({
        loading: false,
        home,
        activeChildName: childDisplayName(activeChild),
      });
    } catch (error) {
      this.setData({ loading: false });
      showError(error);
    }
  },

  async handleSwitchChild(event: any) {
    const { studentId } = event.detail;
    try {
      const session = await withLoading("切换孩子", () => switchChild(studentId));
      updateSession(session);
      this.loadPage(studentId);
    } catch (error) {
      showError(error);
    }
  },

  handleQuickTap(event: any) {
    navigate(event.currentTarget.dataset.path);
  },

  openApprovals() {
    navigate("/pages/approvals/index");
  },

  openNotifications() {
    navigate("/pages/notifications/index");
  },
});
