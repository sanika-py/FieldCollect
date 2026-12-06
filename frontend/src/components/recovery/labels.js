export const REASONS = {
  PAYMENT_FAILED: "A payment failed at the source",
  PAYMENT_DUPLICATE: "A payment reference was used more than once",
  AMOUNT_MISMATCH: "The source amount and the lender ledger amount differ",
  VERIFICATION_NEEDS_REVIEW: "A payment needs manual review",
  SOURCE_STALE: "The payment source data is out of date",
  PAYMENT_NOT_VERIFIED: "A payment has not been verified",
  ACCOUNT_DATA_INCOMPLETE: "The loan record is missing a reference or ledger sync time",
  PAYMENT_PENDING_CONFIRMATION: "A payment is still pending confirmation",
  RECONCILIATION_NOT_RUN: "Payments have not been reconciled with the ledger yet",
  PAYMENT_NOT_IN_LEDGER: "A verified payment is not in the lender ledger",
  OPEN_EXCEPTION: "A reconciliation exception is still open",
  PROMISE_PENDING: "The borrower has a promise to pay that is not yet due",
  ACCOUNT_CURRENT: "The account is not overdue",
  ALL_PAYMENTS_VERIFIED: "Every payment is verified",
  LEDGER_AGREES: "The lender ledger agrees with the payments",
  OVERDUE: "The account is overdue",
};
export const APPROVAL = {
  PENDING: "Waiting for manager approval", NOT_REQUIRED: "No approval needed", APPROVED: "Approved by manager", REJECTED: "Rejected by manager", OVERRIDDEN: "Overridden by manager",
};
export const reasonText = (code) => REASONS[code] || code;
