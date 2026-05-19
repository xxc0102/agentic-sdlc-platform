import { createComment, createPost, getParentHome, listPosts, switchChild, togglePostLike } from "../../services/api";
import { uploadImages } from "../../services/upload";
import { formatDateTime, moderationHint, postTypeLabel } from "../../utils/format";
import { chooseImages, previewImages, promptText, showError, withLoading } from "../../utils/runtime";
import { requireSession, updateSession } from "../../utils/session";

function buildPostViewModel(item: any) {
  return {
    ...item,
    typeLabel: postTypeLabel(item),
    moderationHintText: moderationHint(item.moderationStatus),
    publishedAtText: formatDateTime(item.publishedAt),
    lastInteractedAtText: formatDateTime(item.lastInteractedAt),
    latestComments: (item.latestComments || []).map((comment: any) => ({
      ...comment,
      createdAtText: formatDateTime(comment.createdAt),
    })),
  };
}

Page({
  data: {
    home: null,
    activeChildCard: null,
    posts: [],
    page: 1,
    pageSize: 10,
    hasMore: false,
    loading: true,
    loadingMore: false,
    composingTitle: "",
    composingContent: "",
    composingAssets: [],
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
      const home = await withLoading(page === 1 && !append ? "加载动态" : "加载更多", () => getParentHome(studentId));
      const activeChild = home.activeChild;
      if (!activeChild?.classId) {
        this.setData({
          home,
          posts: [],
          page: 1,
          hasMore: false,
          loading: false,
          loadingMore: false,
        });
        return;
      }

      const response = await listPosts({
        classId: activeChild.classId,
        seasonId: activeChild.seasonId,
        page,
        pageSize: this.data.pageSize,
        sortBy: "lastInteractedAt",
        sortDir: "DESC",
      });
      const nextPosts = (response.items || []).map(buildPostViewModel);
      this.setData({
        home,
        activeChildCard: (home.children || []).find((item) => item.studentId === activeChild?.studentId) || null,
        posts: append ? this.data.posts.concat(nextPosts) : nextPosts,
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

  handleComposeInput(event: any) {
    const field = event.currentTarget.dataset.field;
    this.setData({
      [field]: event.detail.value,
    });
  },

  async handleCreatePost() {
    const activeChild = this.data.home?.activeChild;
    if (!activeChild?.classId || !activeChild?.studentId) {
      wx.showToast({ title: "当前孩子还未加入班级", icon: "none" });
      return;
    }

    const content = String(this.data.composingContent || "").trim();
    if (!content && !this.data.composingAssets.length) {
      wx.showToast({ title: "请填写动态内容或上传图片", icon: "none" });
      return;
    }

    try {
      const uploadedAssets = this.data.composingAssets.length
        ? await withLoading("上传图片", () =>
            uploadImages({
              files: this.data.composingAssets,
              directory: "feed-posts",
              bizType: "FEED_POST",
            }),
          )
        : [];
      await withLoading("发布中", () =>
        createPost({
          classId: activeChild.classId,
          seasonId: activeChild.seasonId,
          studentId: activeChild.studentId,
          postType: "CLASS_DYNAMIC",
          title: String(this.data.composingTitle || "").trim() || undefined,
          content: content || "分享成长瞬间",
          assetIds: uploadedAssets.map((item) => item.assetId).filter(Boolean),
          assetUrls: uploadedAssets.map((item) => item.url),
          assets: uploadedAssets,
        }),
      );
      wx.showToast({ title: "发布成功", icon: "success" });
      this.setData({
        composingTitle: "",
        composingContent: "",
        composingAssets: [],
      });
      this.loadData(activeChild.studentId, 1, false);
    } catch (error) {
      showError(error);
    }
  },

  async handleToggleLike(event: any) {
    try {
      await togglePostLike(event.currentTarget.dataset.postId);
      this.loadData(this.data.home?.activeChild?.studentId, 1, false);
    } catch (error) {
      showError(error);
    }
  },

  async handleComment(event: any) {
    const postId = event.currentTarget.dataset.postId;
    const content = await promptText({
      title: "发表评论",
      placeholder: "输入你想说的话",
      confirmText: "提交",
    });
    if (!content) {
      return;
    }

    try {
      await withLoading("提交评论", () =>
        createComment(postId, {
          content,
        }),
      );
      wx.showToast({ title: "评论成功", icon: "success" });
      this.loadData(this.data.home?.activeChild?.studentId, 1, false);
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

  async handleChooseAssets() {
    try {
      const files = await chooseImages({
        count: Math.max(1, 6 - this.data.composingAssets.length),
      });
      if (!files.length) {
        return;
      }
      this.setData({
        composingAssets: this.data.composingAssets.concat(files).slice(0, 6),
      });
    } catch (error) {
      showError(error, "选择图片失败");
    }
  },

  handleRemoveAsset(event: any) {
    const index = Number(event.currentTarget.dataset.index);
    const nextAssets = this.data.composingAssets.slice();
    nextAssets.splice(index, 1);
    this.setData({
      composingAssets: nextAssets,
    });
  },

  handlePreviewComposingAsset(event: any) {
    const index = Number(event.currentTarget.dataset.index);
    const current = this.data.composingAssets[index]?.path;
    previewImages(
      this.data.composingAssets.map((item: any) => item.path),
      current,
    );
  },

  handlePreviewPostAssets(event: any) {
    const postIndex = Number(event.currentTarget.dataset.postIndex);
    const assetIndex = Number(event.currentTarget.dataset.assetIndex);
    const post = this.data.posts[postIndex];
    const urls = post?.assetUrls || [];
    const current = urls[assetIndex];
    previewImages(urls, current);
  },
});
