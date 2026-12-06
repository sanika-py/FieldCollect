import { AlertDialog, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog";
import { PillButton } from "@/components/common/PillButton";
import { CONFIRM } from "@/constants/testIds";

export const ConfirmDialog = ({ open, title, description, confirmLabel, pending, onConfirm, onCancel }) => (
  <AlertDialog open={open} onOpenChange={(next) => !next && onCancel()}>
    <AlertDialogContent data-testid={CONFIRM.dialog}>
      <AlertDialogHeader>
        <AlertDialogTitle data-testid={CONFIRM.title} className="text-h3 text-ink">{title}</AlertDialogTitle>
        <AlertDialogDescription className="text-small text-mute">{description}</AlertDialogDescription>
      </AlertDialogHeader>
      <AlertDialogFooter className="gap-3">
        <PillButton data-testid={CONFIRM.cancel} variant="secondary" onClick={onCancel}>Go back</PillButton>
        <PillButton data-testid={CONFIRM.ok} disabled={pending} onClick={onConfirm}>{pending ? "Saving…" : confirmLabel}</PillButton>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
);
