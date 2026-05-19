const ITEMS = [
  { key: "home", label: "首页", path: "/pages/home/index" },
  { key: "season", label: "赛季", path: "/pages/season/index" },
  { key: "feed", label: "动态", path: "/pages/feed/index" },
  { key: "rewards", label: "商城", path: "/pages/rewards/index" },
  { key: "profile", label: "我的", path: "/pages/profile/index" },
];

Component({
  properties: {
    current: {
      type: String,
      value: "home",
    },
    unread: {
      type: Number,
      value: 0,
    },
  },

  data: {
    items: ITEMS,
  },

  methods: {
    handleTap(event: any) {
      const { path } = event.currentTarget.dataset;
      wx.reLaunch({ url: path });
    },
  },
});
