import { createContext } from "react";

/** Text of the "discard changes?" confirmation. */
export type DiscardConfirmCopy = {
    title?: string;
    description?: string;
    confirmLabel?: string;
    cancelLabel?: string;
};

/**
 * One dirty-guard scope: usually one dialog. Forms inside it register a
 * checker; whoever closes the dialog asks `requestClose` first.
 *
 * Scopes nest: a ResponsiveDialog opens its own scope, so a form only guards
 * the dialog it sits in. The app-wide provider is the outermost scope.
 */
export type FormDialogContextType = {
    /**
     * Register a "do I have unsaved changes?" check. Returns the function
     * that removes it; call it on unmount (useDirtyGuard does this for you).
     */
    registerDirtyChecker: (checker: () => boolean, id?: string) => () => void;
    /** True when any registered form in this scope has unsaved changes. */
    checkDirty: () => boolean;
    /**
     * Run `close` now if nothing is dirty; otherwise ask the user first and
     * run it only if they choose to discard.
     */
    requestClose: (close: () => void, copy?: DiscardConfirmCopy) => void;
    /** Ask "discard changes?" and resolve with the answer, dirty or not. */
    confirmDiscard: (copy?: DiscardConfirmCopy) => Promise<boolean>;
    /** Forget every registered checker, e.g. after a successful submit. */
    reset: () => void;
};

export const FormDialogContext = createContext<FormDialogContextType | null>(null);
