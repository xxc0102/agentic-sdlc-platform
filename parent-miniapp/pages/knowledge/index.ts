import { listKnowledgeCategories, listKnowledgeContents } from "../../services/api";
import { formatDateTime } from "../../utils/format";
import { restoreSession } from "../../utils/page";
import { navigate, showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    categories: [],
    currentCategoryId: "",
    contents: [],
    page: 1,
    pageSize: 10,
    hasMore: false,
    loading: true,
    loadingMore: false,
  },

  onShow() {
    const session = restoreSession();
    if (!session) {
      return;
    }
    this.bootstrap();
  },

  async bootstrap() {
    try {
      const categories = await withLoading("加载分类", () => listKnowledgeCategories());
      const nextCategories = [{ categoryId: "", name: "全部", code: "all", sortOrder: -1 }].concat(categories || []);
      this.setData({
        categories: nextCategories,
      });
      this.loadContents(1, false, this.data.currentCategoryId);
    } catch (error) {
      this.setData({ loading: false });
      showError(error);
    }
  },

  async loadContents(page = 1, append = false, categoryId?: string) {
    try {
      this.setData({
        loading: page === 1 && !append,
        loadingMore: append,
      });
      const response = await withLoading(page === 1 && !append ? "加载内容" : "加载更多", () =>
        listKnowledgeContents({
          categoryId: categoryId || undefined,
          page,
          pageSize: this.data.pageSize,
          sortBy: "publishedAt",
          sortDir: "DESC",
        }),
      );
      const items = (response.items || []).map((item) => ({
        ...item,
        publishedAtText: formatDateTime(item.publishedAt),
      }));
      this.setData({
        contents: append ? this.data.contents.concat(items) : items,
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

  handleCategoryTap(event: any) {
    const categoryId = event.currentTarget.dataset.categoryId || "";
    if (categoryId === this.data.currentCategoryId) {
      return;
    }
    this.setData({
      currentCategoryId: categoryId,
    });
    this.loadContents(1, false, categoryId);
  },

  handleOpenDetail(event: any) {
    const contentId = event.currentTarget.dataset.contentId;
    if (!contentId) {
      return;
    }
    navigate("/pages/knowledge-detail/index", {
      contentId,
    });
  },

  handleLoadMore() {
    if (!this.data.hasMore || this.data.loadingMore) {
      return;
    }
    this.loadContents(this.data.page + 1, true, this.data.currentCategoryId);
  },
});
