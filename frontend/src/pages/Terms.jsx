import { LegalLayout } from "@/components/landing/LegalLayout";

const SECTIONS = [
  { heading: "What FieldCollect is", items: [
    "FieldCollect is a decision-support MVP for verifying payments, reconciling them with lender ledger records and suggesting a next step.",
    "It runs on synthetic sample data and is not connected to any live bank, UPI, NACH or lender system.",
    "It does not collect money, contact borrowers or replace a lender's core banking or loan management system.",
  ] },
  { heading: "Recommendations are not decisions", items: [
    "Recommendations come from fixed, versioned rules applied to the information available at the time. No AI makes financial decisions.",
    "A person must review each recommendation and remains responsible for any action taken.",
    "Nothing in FieldCollect is legal, regulatory or financial advice. You are responsible for following the lending and collection rules that apply to you.",
  ] },
  { heading: "Your account", items: [
    "Accounts are given by an administrator. Keep your password private and sign out on shared devices.",
    "Use only the screens and actions your role allows, and do not try to reach another organisation's records.",
  ] },
  { heading: "Acceptable use", items: [
    "Do not upload real borrower or personal data into this MVP.",
    "Do not misuse the demo request form, try to break the service or interfere with other users.",
  ] },
  { heading: "No guarantees", items: [
    "The MVP is provided as it is, for evaluation. It may change, contain errors or be unavailable at times.",
    "To the extent the law allows, FieldCollect is not liable for losses caused by relying on sample data or recommendations without human review.",
  ] },
  { heading: "Changes", items: [
    "These terms may be updated as the product develops. The date at the top shows the latest version.",
  ] },
];

export default function Terms() {
  return <LegalLayout testId="terms-page" title="Terms of Use" intro="These terms describe how FieldCollect may be used during this MVP stage and what it does and does not do." sections={SECTIONS} />;
}
