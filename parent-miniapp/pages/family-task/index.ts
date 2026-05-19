import { createFamilyTask, getParentHome, listTasks, switchChild } from "../../services/api";
import { formatDate, formatDateTime, taskProgress } from "../../utils/format";
import { requireSession, updateSession } from "../../utils/session";
import { showError, withLoading } from "../../utils/runtime";

function buildTaskViewModel(item: any) {
  const progress = taskProgress(item);
  return {
    ...item,
    dueAtText: formatDateTime(item.dueAt),
    progressLabel: progress.label,
    progressTone: progress.tone,
  };
}

Page({
  data: {
    home: null,
    activeChildCard: null,
    tasks: [],
    todayText: formatDate(new Date().toISOString()),
    form: {
      title: "",
      description: "",
      rewardStar: "3",
      rewardGrowthValue: "5",
      rewardLotteryTicket: "0",
      rewardRankScore: "2",
      dueAt: "",
    },
  },

  onShow() {
    const session = requireSession();
    if (!session) {
      return;
    }
    this.loadData(session.account.activeChildId);
  },

  async loadData(studentId?: string) {
    try {
      const home = await withLoading("加载任务", () => getParentHome(studentId));
      const activeStudentId = studentId || home.activeChild?.studentId;
      const response = activeStudentId
        ? await listTasks({
            studentId: activeStudentId,
            source: "FAMILY",
            page: 1,
            pageSize: 20,
            sortBy: "dueAt",
            sortDir: "DESC",
          })
        : { items: [] };
      this.setData({
        home,
        activeChildCard: (home.children || []).find((item) => item.studentId === home.activeChild?.studentId) || null,
        tasks: (response.items || []).map(buildTaskViewModel),
      });
    } catch (error) {
      showError(error);
    }
  },

  async handleSwitchChild(event: any) {
    try {
      const session = await withLoading("切换孩子", () => switchChild(event.detail.studentId));
      updateSession(session);
      this.loadData(event.detail.studentId);
    } catch (error) {
      showError(error);
    }
  },

  handleFieldInput(event: any) {
    const field = event.currentTarget.dataset.field;
    this.setData({
      [`form.${field}`]: event.detail.value,
    });
  },

  handleDateChange(event: any) {
    this.setData({
      "form.dueAt": event.detail.value,
    });
  },

  async handleCreateTask() {
    const activeChild = this.data.home?.activeChild;
    if (!activeChild?.studentId) {
      wx.showToast({ title: "请先选择孩子", icon: "none" });
      return;
    }

    const title = String(this.data.form.title || "").trim();
    if (!title) {
      wx.showToast({ title: "请填写任务标题", icon: "none" });
      return;
    }

    try {
      await withLoading("创建中", () =>
        createFamilyTask({
          studentId: activeChild.studentId,
          seasonId: activeChild.seasonId,
          title,
          description: String(this.data.form.description || "").trim(),
          rewardStar: Number(this.data.form.rewardStar || 0),
          rewardGrowthValue: Number(this.data.form.rewardGrowthValue || 0),
          rewardLotteryTicket: Number(this.data.form.rewardLotteryTicket || 0),
          rewardRankScore: Number(this.data.form.rewardRankScore || 0),
          dueAt: this.data.form.dueAt ? `${this.data.form.dueAt}T23:59:59` : undefined,
          requiresProof: true,
        }),
      );
      wx.showToast({ title: "布置成功", icon: "success" });
      this.setData({
        form: {
          title: "",
          description: "",
          rewardStar: "3",
          rewardGrowthValue: "5",
          rewardLotteryTicket: "0",
          rewardRankScore: "2",
          dueAt: "",
        },
      });
      this.loadData(activeChild.studentId);
    } catch (error) {
      showError(error);
    }
  },
});
