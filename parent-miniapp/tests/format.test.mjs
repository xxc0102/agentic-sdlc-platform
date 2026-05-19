import test from "node:test";
import assert from "node:assert/strict";
import {
  extractKnowledgeSections,
  rewardPriceText,
  rewardStockLabel,
  taskProgress,
} from "../utils/format.ts";

test("extractKnowledgeSections parses blocks and arrays", () => {
  const sections = extractKnowledgeSections({
    blocks: [
      { title: "第一部分", content: "先倾听孩子" },
      { heading: "第二部分", children: [{ text: "再给建议" }] },
    ],
  });

  assert.equal(sections.length, 2);
  assert.equal(sections[0].heading, "第一部分");
  assert.equal(sections[0].content, "先倾听孩子");
  assert.equal(sections[1].heading, "第二部分");
  assert.equal(sections[1].content, "再给建议");
});

test("reward helpers format mixed prices and stock", () => {
  const price = rewardPriceText({
    priceStar: 12,
    priceLotteryTicket: 2,
    priceGrowthValue: 8,
  });
  const stock = rewardStockLabel({
    stockTotal: 100,
    stockLocked: 3,
    stockUsed: 9,
  });

  assert.equal(price, "12 星星 + 2 抽奖券 + 8 成长值");
  assert.equal(stock, "剩余 88/100");
});

test("taskProgress reflects submission status", () => {
  assert.deepEqual(taskProgress({ latestSubmissionStatus: "PENDING_REVIEW" }), {
    label: "待家长审核",
    tone: "orange",
  });
  assert.deepEqual(taskProgress({ latestSubmissionStatus: "APPROVED" }), {
    label: "已通过",
    tone: "green",
  });
  assert.deepEqual(taskProgress({ latestSubmissionStatus: "REJECTED" }), {
    label: "已驳回",
    tone: "red",
  });
  assert.deepEqual(taskProgress({ latestSubmissionStatus: undefined }), {
    label: "待提交",
    tone: "blue",
  });
});
