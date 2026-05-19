Component({
  properties: {
    title: {
      type: String,
      value: "暂无内容",
    },
    description: {
      type: String,
      value: "当前还没有可以展示的数据。",
    },
    actionText: {
      type: String,
      value: "",
    },
  },

  methods: {
    handleAction() {
      this.triggerEvent("action");
    },
  },
});
