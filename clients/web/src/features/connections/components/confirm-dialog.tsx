import AppAlertDialog from "@/shared/components/alert";

type Props = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  confirmText: string;
  onConfirm: () => void;
};

/** A destructive yes/no used by unfollow, remove follower and block. */
export function ConfirmDialog({ open, onOpenChange, title, description, confirmText, onConfirm }: Props) {
  return (
    <AppAlertDialog
      open={open}
      onOpenChange={onOpenChange}
      title={title}
      description={description ?? ""}
      variant="destructive"
      cancelText="Cancel"
      confirmText={confirmText}
      onConfirm={onConfirm}
    />
  );
}
