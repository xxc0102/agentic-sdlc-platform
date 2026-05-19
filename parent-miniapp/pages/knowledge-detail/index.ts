import { getKnowledgeContent } from "../../services/api";
import { extractKnowledgeSections, formatDateTime } from "../../utils/format";
import { restoreSession } from "../../utils/page";
import { navigate, showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    contentId: "",
    detail: null,
    sections: [],
    publishedAtText: "",
    loading: true,
  },

  onLoad(query: any) {
    this.setData({
      contentId: query?.contentId || "",
    });
  },

  onShow() {
    const session = restoreSession();
    if (!session) {
      return;
    }
    if (!this.data.contentId) {
      showError(new Error("缺少内容 ID"), "未找到要查看的知识内容");
      navigate("/pages/knowledge/index");
      return;
    }
    this.loadDetail();
  },

  async loadDetail() {
    try {
      this.setData({ loading: true });
      const detail = await withLoading("加载详情", () => getKnowledgeContent(this.data.contentId));
      this.setData({
        detail,
        sections: extractKnowledgeSections(detail.bodyJson),
        publishedAtText: formatDateTime(detail.publishedAt),
        loading: false,
      });
    } catch (error) {
      this.setData({ loading: false });
      showError(error);
    }
  },
});
