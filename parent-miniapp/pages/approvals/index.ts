import { decideApproval, getParentHome, listApprovals } from "../../services/api";
import { approvalStatusTone, approvalTitle, formatDateTime } from "../../utils/format";
import { requireSession } from "../../utils/session";
import { showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    home: null,
    approvals: [],
    statusOptions: [
      { label: "全部", value: "" },
      { label: "待处理", value: "PENDING" },
      { label: "已通过", value: "APPROVED" },
      { label: "已驳回", value: "REJECTED" },
    ],
    currentStatus: "PENDING",
  },

  onShow() {
    const session = requireSession();
    if (!session) {
      return;
    }
    this.loadData();
  },

  async loadData() {
    try {
      const home = await getParentHome();
      const response = await withLoading("加载审核", () =>
        listApprovals({
          status: this.data.currentStatus,
          page: 1,
          pageSize: 50,
        }),
      );
      const approvals = (response.items || []).map((item) => ({
        ...item,
        titleText: approvalTitle(item),
        submittedAtText: formatDateTime(item.submittedAt),
        statusTone: approvalStatusTone(item.status),
        statusLabel:
          item.status === "PENDING"
            ? "待审核"
            : item.status === "APPROVED"
              ? "已通过"
              : item.status === "REJECTED"
                ? "已驳回"
                : item.status,
        ticketTypeLabel: item.ticketType === "TASK_SUBMISSION" ? "任务提交" : "奖励兑换",
      }));
      this.setData({
        home,
        approvals,
      });
    } catch (error) {
      showError(error);
    }
  },

  handleStatusTap(event: any) {
    this.setData({
      currentStatus: event.currentTarget.dataset.value,
    });
    this.loadData();
  },

  handleDecision(event: any) {
    const { ticketId, decision } = event.currentTarget.dataset;
    wx.showModal({
      title: decision === "APPROVE" ? "确认通过" : "确认驳回",
      editable: decision === "REJECT",
      placeholderText: decision === "REJECT" ? "填写驳回原因" : "可填写备注",
      success: async (result: any) => {
        if (!result.confirm) {
          return;
        }
        try {
          await withLoading(decision === "APPROVE" ? "审核通过中" : "驳回中", () =>
            decideApproval(ticketId, {
              decision,
              note: (result.content || "").trim() || undefined,
            }),
          );
          wx.showToast({ title: "处理完成", icon: "success" });
          this.loadData();
        } catch (error) {
          showError(error);
        }
      },
    });
  },
});
