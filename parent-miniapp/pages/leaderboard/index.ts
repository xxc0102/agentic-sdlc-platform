import { getLatestLeaderboard, getParentHome, switchChild } from "../../services/api";
import { formatDateTime, scoreLabelForBoard } from "../../utils/format";
import { requireSession, updateSession } from "../../utils/session";
import { showError, withLoading } from "../../utils/runtime";

Page({
  data: {
    home: null,
    activeChildCard: null,
    snapshot: null,
    topEntries: [],
    remainingEntries: [],
    currentStudentEntry: null,
    currentBoardType: "CLASS_SEASON_RANK_SCORE",
    boardTypes: [
      { value: "CLASS_SEASON_RANK_SCORE", label: "段位榜" },
      { value: "CLASS_SEASON_STAR", label: "星星榜" },
      { value: "CLASS_SEASON_GROWTH", label: "成长榜" },
    ],
    scoreUnit: "段位分",
    snapshotAtText: "",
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
      const home = await withLoading("加载榜单", () => getParentHome(studentId));
      const activeChild = home.activeChild;
      if (!activeChild?.classId || !activeChild?.seasonId) {
        this.setData({
          home,
          snapshot: null,
          topEntries: [],
          remainingEntries: [],
          currentStudentEntry: null,
          snapshotAtText: "",
          scoreUnit: scoreLabelForBoard(this.data.currentBoardType),
        });
        return;
      }

      const snapshot = await getLatestLeaderboard({
        classId: activeChild.classId,
        seasonId: activeChild.seasonId,
        boardType: this.data.currentBoardType,
      });

      const entries = (snapshot.entries || []).map((item) => ({
        ...item,
        isCurrentStudent: item.studentId === activeChild.studentId,
        deltaText:
          item.deltaRank === undefined || item.deltaRank === null
            ? "排名稳定"
            : item.deltaRank > 0
              ? `较上次上升 ${item.deltaRank} 名`
              : item.deltaRank < 0
                ? `较上次下降 ${Math.abs(item.deltaRank)} 名`
                : "排名稳定",
      }));

      this.setData({
        home,
        activeChildCard: (home.children || []).find((item) => item.studentId === activeChild?.studentId) || null,
        snapshot,
        topEntries: entries.slice(0, 3),
        remainingEntries: entries.slice(3),
        currentStudentEntry: entries.find((item) => item.isCurrentStudent) || null,
        snapshotAtText: formatDateTime(snapshot.snapshotAt),
        scoreUnit: scoreLabelForBoard(snapshot.boardType),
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

  handleBoardTypeTap(event: any) {
    const boardType = event.currentTarget.dataset.value;
    if (!boardType || boardType === this.data.currentBoardType) {
      return;
    }
    this.setData({
      currentBoardType: boardType,
    });
    this.loadData(this.data.home?.activeChild?.studentId);
  },
});
