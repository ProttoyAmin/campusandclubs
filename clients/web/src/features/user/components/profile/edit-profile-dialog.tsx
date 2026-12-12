import React from "react";
import type { UserProfile } from "@campus/api";
import ProfileUpdateForm, { type ProfileUpdateValues } from "@/components/forms/user/profile-update";
import type { DialogProps } from "@/shared/components/app-dialog";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { useDirtyGuard } from "@/shared/hooks/use-form-dialog";
import { errorMessage } from "@/shared/lib/error-message";
import { toast } from "design/components/ui/toast";
import { useUpdateProfileMutation, useUploadAvatarMutation } from "../../mutations";
import { AvatarUpload } from "./avatar-upload";

type EditProfileDialogProps = Omit<DialogProps, "children"> & {
  data: UserProfile;
};

/**
 * Edit my photo, name, gender and bio. Picking a photo or typing only
 * changes local state; Done uploads the photo and saves the fields, then
 * closes. Closing with unsaved changes asks first.
 */
export function EditProfileDialog({ trigger, title, description, data }: EditProfileDialogProps) {
  const [open, setOpen] = React.useState(false);

  return (
    <ResponsiveDialog trigger={trigger} title={title} description={description} open={open} onOpenChange={setOpen}>
      <EditProfileBody data={data} onDone={() => setOpen(false)} />
    </ResponsiveDialog>
  );
}

/** Lives inside the dialog, so its dirty guards belong to the dialog's scope. */
function EditProfileBody({ data, onDone }: { data: UserProfile; onDone: () => void }) {
  const [avatar, setAvatar] = React.useState<File | null>(null);
  const uploadAvatar = useUploadAvatarMutation();
  const updateProfile = useUpdateProfileMutation();
  const isPending = uploadAvatar.isPending || updateProfile.isPending;

  useDirtyGuard(avatar !== null, "edit-profile-avatar");

  /** Resolves true when everything saved (the form then resets itself). */
  const save = async (values: ProfileUpdateValues, fieldsChanged: boolean) => {
    try {
      if (avatar) {
        await uploadAvatar.mutateAsync(avatar);
        setAvatar(null); // uploaded: a retry after a failed save won't send it again
      }
      if (fieldsChanged) await updateProfile.mutateAsync(values);
      onDone();
      return true;
    } catch (error) {
      toast.add({ title: "Couldn't save your profile", description: errorMessage(error) });
      return false;
    }
  };

  return (
    <div className="flex flex-col gap-10">
      <AvatarUpload
        username={data.username || ""}
        currentAvatar={data.avatar}
        avatar={avatar}
        onChange={setAvatar}
        disabled={isPending}
      />
      <ProfileUpdateForm data={data} onSubmit={save} isPending={isPending} />
    </div>
  );
}
