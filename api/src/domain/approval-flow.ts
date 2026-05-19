import type {
  ApprovalDecision,
  ApprovalStatus,
  ApprovalTicketType,
  RewardOrderStatus,
  TaskSubmissionStatus,
} from "../../../shared-contracts/src/index.ts";

export interface ApprovalTransitionResult {
  ticketStatus: ApprovalStatus;
  submissionStatus?: TaskSubmissionStatus;
  rewardOrderStatus?: RewardOrderStatus;
  createsSettlement: boolean;
  createsNotification: boolean;
}

export function resolveApprovalTransition(
  ticketType: ApprovalTicketType,
  decision: ApprovalDecision,
): ApprovalTransitionResult {
  if (ticketType === "TASK_SUBMISSION") {
    if (decision === "APPROVE") {
      return {
        ticketStatus: "APPROVED",
        submissionStatus: "APPROVED",
        createsSettlement: true,
        createsNotification: true,
      };
    }

    return {
      ticketStatus: "REJECTED",
      submissionStatus: "REJECTED",
      createsSettlement: false,
      createsNotification: true,
    };
  }

  if (decision === "APPROVE") {
    return {
      ticketStatus: "APPROVED",
      rewardOrderStatus: "APPROVED",
      createsSettlement: true,
      createsNotification: true,
    };
  }

  return {
    ticketStatus: "REJECTED",
    rewardOrderStatus: "REJECTED",
    createsSettlement: false,
    createsNotification: true,
  };
}
