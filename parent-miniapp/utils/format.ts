import type {
  ApprovalTicketSummary,
  FeedPostSummary,
  NotificationSummary,
  ParentChildCard,
  RewardItemSummary,
  RewardOrderSummary,
  TaskAssignmentSummary,
} from "../types/models";

export function formatDateTime(value?: string) {
  if (!value) {
    return "未设置";
  }
  const date = new Date(value);
  const month = `${date.getMonth() + 1}`.padStart(2, "0");
  const day = `${date.getDate()}`.padStart(2, "0");
  const hours = `${date.getHours()}`.padStart(2, "0");
  const minutes = `${date.getMinutes()}`.padStart(2, "0");
  return `${month}-${day} ${hours}:${minutes}`;
}

export function formatShortDate(value?: string) {
  if (!value) {
    return "未设置";
  }
  const date = new Date(value);
  const month = `${date.getMonth() + 1}`.padStart(2, "0");
  const day = `${date.getDate()}`.padStart(2, "0");
  return `${month}-${day}`;
}

export function formatDate(value?: string) {
  if (!value) {
    return "未设置";
  }
  const date = new Date(value);
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, "0");
  const day = `${date.getDate()}`.padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function relationLabel(value?: string) {
  return (
    {
      FATHER: "爸爸",
      MOTHER: "妈妈",
      GRANDFATHER: "爷爷",
      GRANDMOTHER: "奶奶",
      GUARDIAN: "监护人",
      OTHER: "家人",
    }[value || ""] || "家长"
  );
}

export function childDisplayName(child?: ParentChildCard) {
  if (!child) {
    return "未绑定孩子";
  }
  return `${child.studentName} · ${relationLabel(child.relation)}`;
}

export function taskProgress(task: TaskAssignmentSummary) {
  if (task.latestSubmissionStatus === "PENDING_REVIEW") {
    return { label: "待家长审核", tone: "orange" };
  }
  if (task.latestSubmissionStatus === "APPROVED") {
    return { label: "已通过", tone: "green" };
  }
  if (task.latestSubmissionStatus === "REJECTED") {
    return { label: "已驳回", tone: "red" };
  }
  return { label: "待提交", tone: "blue" };
}

export function taskSourceLabel(source: string) {
  return source === "FAMILY" ? "家庭补充任务" : "班级任务";
}

export function approvalTitle(item: ApprovalTicketSummary) {
  if (item.ticketType === "TASK_SUBMISSION") {
    return item.snapshot?.taskTitle || "任务审核";
  }
  return item.snapshot?.rewardTitle || "奖励兑换审核";
}

export function approvalStatusTone(status: string) {
  return (
    {
      PENDING: "orange",
      APPROVED: "green",
      REJECTED: "red",
      CANCELLED: "red",
      REVOKED: "blue",
    }[status] || "blue"
  );
}

export function rewardTypeLabel(type: string) {
  return (
    {
      VIRTUAL: "虚拟奖励",
      PHYSICAL: "实物奖励",
      FAMILY_PROMISE: "家庭承诺",
    }[type] || type
  );
}

export function rewardPriceText(item: RewardItemSummary) {
  const parts: string[] = [];
  if (item.priceStar) {
    parts.push(`${item.priceStar} 星星`);
  }
  if (item.priceLotteryTicket) {
    parts.push(`${item.priceLotteryTicket} 抽奖券`);
  }
  if (item.priceGrowthValue) {
    parts.push(`${item.priceGrowthValue} 成长值`);
  }
  return parts.join(" + ") || "免费";
}

export function rewardOrderStatusLabel(item: RewardOrderSummary) {
  return (
    {
      PENDING: "待审核",
      APPROVED: "已通过",
      REJECTED: "已驳回",
      FULFILLING: "发放中",
      SHIPPED: "已发货",
      COMPLETED: "已完成",
      CANCELLED: "已取消",
    }[item.status] || item.status
  );
}

export function rewardFulfillmentLabel(item: RewardOrderSummary) {
  return (
    {
      PENDING: "待处理",
      PROCESSING: "处理中",
      FULFILLING: "处理中",
      SHIPPED: "已发货",
      COMPLETED: "已完成",
      REJECTED: "已驳回",
    }[item.fulfillmentStatus] || item.fulfillmentStatus || "待处理"
  );
}

export function rewardStockLabel(item: RewardItemSummary) {
  if (item.stockTotal === undefined || item.stockTotal === null) {
    return "库存不限";
  }
  const remain = Math.max(item.stockTotal - item.stockLocked - item.stockUsed, 0);
  return `剩余 ${remain}/${item.stockTotal}`;
}

export function notificationTypeLabel(item: NotificationSummary) {
  return (
    {
      AUDIT: "审核消息",
      REWARD: "奖励消息",
      SOCIAL: "互动消息",
      SEASON: "赛季消息",
      SYSTEM: "系统消息",
    }[item.type] || item.type
  );
}

export function notificationStatusLabel(status: string) {
  return (
    {
      UNREAD: "未读",
      READ: "已读",
      ARCHIVED: "已归档",
    }[status] || status
  );
}

export function boardTypeLabel(value: string) {
  return (
    {
      CLASS_SEASON_STAR: "星星榜",
      CLASS_SEASON_GROWTH: "成长榜",
      CLASS_SEASON_RANK_SCORE: "段位榜",
    }[value] || value
  );
}

export function scoreLabelForBoard(value: string) {
  return (
    {
      CLASS_SEASON_STAR: "星星",
      CLASS_SEASON_GROWTH: "成长值",
      CLASS_SEASON_RANK_SCORE: "段位分",
    }[value] || "分值"
  );
}

export function postTypeLabel(post: FeedPostSummary) {
  return (
    {
      CLASS_DYNAMIC: "班级动态",
      HOMEWORK_SHOWCASE: "作业展示",
      HONOR_MOMENT: "荣誉时刻",
      NOTICE: "班级通知",
    }[post.postType] || post.postType
  );
}

export function moderationHint(status?: string) {
  if (status === "PENDING") {
    return "待展示";
  }
  if (status === "APPROVED") {
    return "已展示";
  }
  if (status === "REJECTED") {
    return "未通过";
  }
  return "已提交";
}

export function extractKnowledgeSections(bodyJson: Record<string, any> | undefined) {
  const sections: Array<{ heading: string; content: string }> = [];

  if (!bodyJson) {
    return sections;
  }

  if (Array.isArray(bodyJson)) {
    bodyJson.forEach((item, index) => {
      const content = extractKnowledgeText(item);
      if (content) {
        sections.push({
          heading: item?.title || item?.heading || `内容 ${index + 1}`,
          content,
        });
      }
    });
    return sections;
  }

  if (Array.isArray(bodyJson.blocks)) {
    bodyJson.blocks.forEach((block: any, index: number) => {
      const content = extractKnowledgeText(block);
      if (content) {
        sections.push({
          heading: block?.title || block?.heading || block?.type || `段落 ${index + 1}`,
          content,
        });
      }
    });
  }

  if (sections.length) {
    return sections;
  }

  const content = extractKnowledgeText(bodyJson);
  if (content) {
    sections.push({
      heading: bodyJson.title || bodyJson.heading || "正文",
      content,
    });
  }
  return sections;
}

function extractKnowledgeText(input: any): string {
  if (!input) {
    return "";
  }
  if (typeof input === "string") {
    return input.trim();
  }
  if (Array.isArray(input)) {
    return input
      .map((item) => extractKnowledgeText(item))
      .filter(Boolean)
      .join("\n");
  }

  const fields = [
    input.summary,
    input.description,
    input.content,
    input.text,
    input.body,
    input.paragraph,
  ]
    .map((item) => extractKnowledgeText(item))
    .filter(Boolean);

  if (fields.length) {
    return fields.join("\n");
  }

  if (Array.isArray(input.children)) {
    return input.children
      .map((item: any) => extractKnowledgeText(item))
      .filter(Boolean)
      .join("\n");
  }

  return "";
}
