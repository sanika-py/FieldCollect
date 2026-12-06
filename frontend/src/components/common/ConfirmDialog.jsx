import { useEffect, useRef } from "react";
import { AlertDialog, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "@/components/ui/alert-dialog";
import { PillButton } from "@/components/common/PillButton";
import { CONFIRM } from "@/constants/testIds";

export const ConfirmDialog = ({ open, title, description, confirmLabel, pending, onConfirm, onCancel }) => {
  const opener = useRef(null);
  useEffect(() => { if (open) opener.current = document.activeElement; }, [open]);
  return (
    <AlertDialog open={open} onOpenChange={(next) => !next && onCancel()}>
      <AlertDialogContent data-testid={CONFIRM.dialog} onCloseAutoFocus={(e) => { e.preventDefault(); opener.current?.focus?.(); }}>
        <AlertDialogHeader>
          <AlertDialogTitle data-testid={CONFIRM.title} className="text-h3 text-ink">{title}</AlertDialogTitle>
          <AlertDialogDescription className="text-small text-mute">{description}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter className="gap-3">
          <AlertDialogCancel asChild><PillButton data-testid={CONFIRM.cancel} variant="secondary" onClick={onCancel}>Go back</PillButton></AlertDialogCancel>
          <PillButton data-testid={CONFIRM.ok} disabled={pending} onClick={onConfirm}>{pending ? "Saving…" : confirmLabel}</PillButton>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
};
