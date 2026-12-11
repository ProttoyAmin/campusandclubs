import React from "react";
import {
    AlertDialog,
    AlertDialogAction,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
} from "design/components/ui/alert-dialog";
import {
    FormDialogContext,
    type DiscardConfirmCopy,
    type FormDialogContextType,
} from "@/shared/contexts/form-dialog-context";

const DEFAULT_COPY: Required<DiscardConfirmCopy> = {
    title: "Discard changes?",
    description: "You have unsaved changes. If you leave now, they will be lost.",
    confirmLabel: "Discard",
    cancelLabel: "Keep editing",
};

type Pending = { copy: Required<DiscardConfirmCopy>; resolve: (discard: boolean) => void };

type ConfirmState = {
    pending: Pending | null;
    answer: (discard: boolean) => void;
    /** An outlet inside the dialog renders the confirmation; returns unmount. */
    registerOutlet: () => () => void;
};

const ConfirmStateContext = React.createContext<ConfirmState | null>(null);

function DiscardConfirmDialog({ pending, answer }: Pick<ConfirmState, "pending" | "answer">) {
    return (
        <AlertDialog open={pending !== null} onOpenChange={(open) => !open && answer(false)}>
            <AlertDialogContent>
                <AlertDialogHeader>
                    <AlertDialogTitle>{pending?.copy.title}</AlertDialogTitle>
                    <AlertDialogDescription>{pending?.copy.description}</AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                    <AlertDialogCancel onClick={() => answer(false)}>{pending?.copy.cancelLabel}</AlertDialogCancel>
                    <AlertDialogAction variant="destructive" onClick={() => answer(true)}>
                        {pending?.copy.confirmLabel}
                    </AlertDialogAction>
                </AlertDialogFooter>
            </AlertDialogContent>
        </AlertDialog>
    );
}

/**
 * Where the scope's confirmation renders. Put it inside the dialog's popup
 * (ResponsiveDialog does), so it opens as a nested dialog of that one and
 * focus stays sane. Without an outlet the provider renders it itself.
 */
export function DiscardConfirmOutlet() {
    const state = React.useContext(ConfirmStateContext);
    const register = state?.registerOutlet;
    React.useEffect(() => register?.(), [register]);
    if (!state) return null;
    return <DiscardConfirmDialog pending={state.pending} answer={state.answer} />;
}

type FormDialogProviderProps = {
    children: React.ReactNode;
    /** Default text of the confirmation for this scope. */
    copy?: DiscardConfirmCopy;
};

/**
 * A dirty-guard scope (see FormDialogContext). Renders its own
 * confirmation, so nested scopes each confirm in front of their dialog.
 *
 *   <FormDialogProvider>              // ResponsiveDialog does this for you
 *     <MyForm />                       // useDirtyGuard(form.formState.isDirty)
 *   </FormDialogProvider>
 */
export default function FormDialogProvider({ children, copy }: FormDialogProviderProps) {
    const checkers = React.useRef(new Map<string, () => boolean>());
    const [pending, setPending] = React.useState<Pending | null>(null);
    const scopeCopy = React.useRef(copy);
    scopeCopy.current = copy;

    const value = React.useMemo<FormDialogContextType>(() => {
        let anonymous = 0;

        const checkDirty = () => {
            for (const check of checkers.current.values()) {
                if (check()) return true;
            }
            return false;
        };

        const confirmDiscard = (override?: DiscardConfirmCopy) =>
            new Promise<boolean>((resolve) => {
                setPending({ copy: { ...DEFAULT_COPY, ...scopeCopy.current, ...override }, resolve });
            });

        return {
            registerDirtyChecker(checker, id) {
                const key = id ?? `checker-${++anonymous}`;
                checkers.current.set(key, checker);
                return () => {
                    if (checkers.current.get(key) === checker) checkers.current.delete(key);
                };
            },
            checkDirty,
            confirmDiscard,
            requestClose(close, override) {
                if (!checkDirty()) {
                    close();
                    return;
                }
                void confirmDiscard(override).then((discard) => {
                    if (discard) close();
                });
            },
            reset() {
                checkers.current.clear();
            },
        };
    }, []);

    const answer = React.useCallback((discard: boolean) => {
        setPending((current) => {
            current?.resolve(discard);
            return null;
        });
    }, []);

    const [outlets, setOutlets] = React.useState(0);
    const registerOutlet = React.useCallback(() => {
        setOutlets((n) => n + 1);
        return () => setOutlets((n) => n - 1);
    }, []);
    const confirmState = React.useMemo<ConfirmState>(
        () => ({ pending, answer, registerOutlet }),
        [pending, answer, registerOutlet],
    );

    return (
        <FormDialogContext.Provider value={value}>
            <ConfirmStateContext.Provider value={confirmState}>
                {children}
                {outlets === 0 && <DiscardConfirmDialog pending={pending} answer={answer} />}
            </ConfirmStateContext.Provider>
        </FormDialogContext.Provider>
    );
}
