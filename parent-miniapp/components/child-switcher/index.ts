Component({
  properties: {
    children: {
      type: Array,
      value: [],
    },
    activeChildId: {
      type: String,
      value: "",
    },
  },

  methods: {
    handleTap(event: any) {
      const { studentId } = event.currentTarget.dataset;
      if (!studentId || studentId === this.data.activeChildId) {
        return;
      }
      this.triggerEvent("switch", { studentId });
    },
  },
});
