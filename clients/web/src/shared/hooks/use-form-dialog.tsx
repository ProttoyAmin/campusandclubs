import React, { useContext } from "react";
import { FormDialogContext } from "@/shared/contexts/form-dialog-context";

/** The nearest dirty-guard scope (a ResponsiveDialog, or the app's). */
export function useFormDialog() {
    const context = useContext(FormDialogContext);

    if (!context) {
        throw new Error("useFormDialog must be used inside a FormDialogProvider");
    }

    return context;
}

/**
 * Tell the surrounding dialog whether this form has unsaved changes, so
 * closing it asks first (Escape, overlay, swipe, a close button, the back
 * button or a link while the dialog is open), and closing or reloading the
 * tab asks the browser to confirm. Unregisters on unmount.
 *
 * For forms that are a whole page (not in a dialog), use useUnsavedChanges.
 *
 *   const form = useForm(...);
 *   useDirtyGuard(form.formState.isDirty);
 *
 * Pass `false` after a successful submit (or `form.reset()`), so the dialog
 * closes without asking.
 */
export function useDirtyGuard(isDirty: boolean, id?: string) {
    const { registerDirtyChecker } = useFormDialog();
    const dirty = React.useRef(isDirty);
    dirty.current = isDirty;

    React.useEffect(() => registerDirtyChecker(() => dirty.current, id), [registerDirtyChecker, id]);

    // Closing or reloading the tab asks the browser to confirm, like
    // useUnsavedChanges does for page forms.
    React.useEffect(() => {
        if (!isDirty) return;
        const onBeforeUnload = (event: BeforeUnloadEvent) => {
            event.preventDefault();
            event.returnValue = "";
        };
        window.addEventListener("beforeunload", onBeforeUnload);
        return () => window.removeEventListener("beforeunload", onBeforeUnload);
    }, [isDirty]);
}
