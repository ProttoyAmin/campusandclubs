import { useEffect, useMemo } from "react";
import { useForm, type UseFormReturn } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { clubPrivacySecuritySchema } from "validation/club";
import { toast } from "design/components/ui/toast";
import { Button } from "design/components/ui/button";
import AppSnackbar from "@/shared/components/app-snackbar";
import { useUnsavedChanges } from "@/shared/hooks/use-unsaved-changes";
import { useClubOutlet } from "@/features/club/context/club-layout-context";
import { useUpdateClubPrivacyMutation } from "@/features/club/mutations";
import PrivacySecurityForm, {
    type PrivacySecurityValues,
} from "@/features/club/components/forms/privacy-security-form";

/**
 * Put a failed save back into the form, matching what the backend sends:
 * - 400 from the serializer: `{ privacy: [msg], access: [msg] }`
 * - 400 from the service (privacy/access rule) or 403/404: `{ detail: msg }`
 */
function applyServerErrors(form: UseFormReturn<PrivacySecurityValues>, error: unknown) {
    const response = (error as { response?: { status?: number; data?: unknown } })?.response;
    const data = (response?.data ?? {}) as Record<string, unknown>;
    const first = (value: unknown) =>
        typeof value === "string" ? value : Array.isArray(value) && typeof value[0] === "string" ? value[0] : undefined;

    let matchedField = false;
    for (const field of ["privacy", "access"] as const) {
        const message = first(data[field]);
        if (message) {
            form.setError(field, { type: "server", message });
            matchedField = true;
        }
    }
    if (matchedField) return;

    const detail = first(data.detail);
    const fallback =
        response?.status === 403
            ? "You don't have permission to change this club's settings."
            : response?.status === 404
                ? "This club could not be found."
                : "The settings could not be saved. Please try again.";
    // A privacy/access rule violation comes back as `detail`; show it on Access.
    if (response?.status === 400 && detail) {
        form.setError("access", { type: "server", message: detail });
    }
    form.setError("root.server", { type: "server", message: detail ?? fallback });
}

const ClubPrivacySettings = () => {
    const { club } = useClubOutlet();
    const updatePrivacy = useUpdateClubPrivacyMutation(club.id, club.slug);

    // `access` replaces `join_mode`; fall back while older responses are cached.
    const saved = useMemo<PrivacySecurityValues>(
        () => ({
            privacy: club.privacy as PrivacySecurityValues["privacy"],
            access: (club.access ?? club.join_mode) as PrivacySecurityValues["access"],
        }),
        [club.privacy, club.access, club.join_mode],
    );

    const form = useForm<PrivacySecurityValues>({
        resolver: zodResolver(clubPrivacySecuritySchema),
        mode: "onChange",
        defaultValues: saved,
    });
    const { isDirty } = form.formState;
    const serverError = form.formState.errors.root?.server?.message;

    // When the club refetches, take its values without throwing away edits in progress.
    useEffect(() => {
        form.reset(saved, { keepDirtyValues: true });
    }, [saved, form]);

    const guard = useUnsavedChanges({ isDirty });

    const handleSave = (values: PrivacySecurityValues) => {
        form.clearErrors("root.server");
        updatePrivacy.mutate(values, {
            onSuccess: (result) => {
                form.reset(result ?? values);
                toast.add({ title: "Privacy & access updated", type: "success" });
                guard.proceed();
            },
            onError: (error) => applyServerErrors(form, error),
        });
    };

    const handleDiscard = () => {
        form.reset(saved);
        guard.proceed();
    };

    return (
        <div className="relative min-h-full pb-24">
            <PrivacySecurityForm form={form} onSubmit={handleSave} disabled={updatePrivacy.isPending} />

            <AppSnackbar open={isDirty}>
                <div className="min-w-0">
                    <p className="text-sm font-semibold">
                        {guard.isBlocked
                            ? "You’re leaving with unsaved changes."
                            : "You have unsaved changes to privacy & access."}
                    </p>
                    <p className="text-sm text-muted-foreground">
                        {serverError ?? "Save your changes or discard them before leaving."}
                    </p>
                </div>
                <div className="flex shrink-0 items-center justify-end gap-2">
                    <Button
                        type="button"
                        variant="ghost"
                        disabled={updatePrivacy.isPending}
                        onClick={handleDiscard}
                    >
                        Discard
                    </Button>
                    <Button
                        type="button"
                        disabled={updatePrivacy.isPending}
                        onClick={form.handleSubmit(handleSave)}
                    >
                        {updatePrivacy.isPending ? "Saving…" : "Save changes"}
                    </Button>
                </div>
            </AppSnackbar>
            {(club.join_mode === "application" || form.getValues("access") === "application") && (
                <>
                    TODO: show active membership application form here
                </>
            )}
        </div>
    );
};

export default ClubPrivacySettings;
