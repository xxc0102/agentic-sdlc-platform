import { getParentHome, listTasks, submitTask, switchChild } from "../../services/api";
import { uploadImages } from "../../services/upload";
import { formatDateTime, taskProgress, taskSourceLabel } from "../../utils/format";
import { requireSession, updateSession } from "../../utils/session";
import { chooseImages, previewImages, showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    loading: true,
    home: null,
    tasks: [],
    submittingAssignmentId: "",
  },

  onShow() {
    const session = requireSession();
    if (!session) {
      return;
    }
    this.loadData(session.account.activeChildId);
  },

  async loadData(studentId?: string) {
    this.setData({ loading: true });
    try {
      const home = await getParentHome(studentId);
      const activeStudentId = studentId || home.activeChild?.studentId;
      const tasksResponse = activeStudentId
        ? await listTasks({
            studentId: activeStudentId,
            seasonId: home.activeChild?.seasonId,
            page: 1,
            pageSize: 50,
          })
        : { items: [] };
      const tasks = (tasksResponse.items || []).map((item) => {
        const progress = taskProgress(item);
        const proofAssetUrls =
          item.latestSubmissionStatus && Array.isArray((item as any).proofAssetUrls)
            ? (item as any).proofAssetUrls
            : Array.isArray((item as any).snapshot?.proofAssetUrls)
              ? (item as any).snapshot.proofAssetUrls
              : [];
        return {
          ...item,
          dueAtText: formatDateTime(item.dueAt),
          sourceLabel: taskSourceLabel(item.source),
          progressLabel: progress.label,
          progressTone: progress.tone,
          proofAssetUrls,
        };
      });
      this.setData({
        loading: false,
        home,
        tasks,
      });
    } catch (error) {
      this.setData({ loading: false });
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

  async handleSubmitTask(event: any) {
    const assignmentId = event.currentTarget.dataset.assignmentId;
    const activeChild = this.data.home?.activeChild;
    if (!assignmentId || !activeChild?.studentId) {
      return;
    }
    const chosenFiles = await chooseImages({
      count: 3,
    });
    wx.showModal({
      title: "提交任务",
      editable: true,
      placeholderText: chosenFiles.length ? "填写完成说明，图片将一起提交" : "填写完成说明，如：已完成并上传照片",
      success: async (result: any) => {
        if (!result.confirm) {
          return;
        }
        try {
          this.setData({
            submittingAssignmentId: assignmentId,
          });
          const uploadedAssets = chosenFiles.length
            ? await withLoading("上传凭证", () =>
                uploadImages({
                  files: chosenFiles,
                  directory: "task-submissions",
                  bizType: "TASK_SUBMISSION",
                }),
              )
            : [];
          await withLoading("提交中", () =>
            submitTask(assignmentId, {
              studentId: activeChild.studentId,
              proofText: (result.content || "").trim() || "已完成任务",
              assetIds: uploadedAssets.map((item) => item.assetId).filter(Boolean),
              proofAssets: uploadedAssets,
              proofAssetUrls: uploadedAssets.map((item) => item.url),
            }),
          );
          wx.showToast({ title: "提交成功", icon: "success" });
          this.loadData(activeChild.studentId);
        } catch (error) {
          showError(error);
        } finally {
          this.setData({
            submittingAssignmentId: "",
          });
        }
      },
    });
  },

  handlePreviewTaskAssets(event: any) {
    const index = Number(event.currentTarget.dataset.index);
    const urls = this.data.tasks[index]?.proofAssetUrls || [];
    previewImages(urls);
  },
});
