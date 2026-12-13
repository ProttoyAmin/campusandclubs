import React from "react";
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from "design/components/ui/dialog";
import {
    Drawer,
    DrawerContent,
    DrawerDescription,
    DrawerHeader,
    DrawerTitle,
    DrawerTrigger,
    DrawerFooter
} from "design/components/ui/drawer"
import { useMediaQuery } from "../hooks/use-media-query";
import { cn } from "design/lib/utils";
import FormDialogProvider, { DiscardConfirmOutlet } from "@/providers/form-dialog-provider";
import { useFormDialog } from "@/shared/hooks/use-form-dialog";
import type { DiscardConfirmCopy } from "@/shared/contexts/form-dialog-context";
import { useBlocker, useLocation } from "react-router-dom";


export type DialogProps = {
    trigger?: React.ReactElement;
    title?: string | React.ReactElement;
    description?: string | React.ReactElement;
    footer?: string | React.ReactElement;
    open?: boolean;
    /** For an uncontrolled dialog (no `open`): whether it starts open. */
    defaultOpen?: boolean;
    showCloseButton?: boolean;
    contentClassName?: string;
    headerClassName?: string;
    bodyClassName?: string;
    footerClassName?: string;
    onOpenChange?: (open: boolean) => void;
    children: React.ReactNode;
    size?: "sm" | "md" | "lg" | "xl" | "full";
    /**
     * Ask before closing while a form inside has unsaved changes (forms
     * report it with `useDirtyGuard`). On by default; it does nothing when no
     * form registers.
     */
    guardDirty?: boolean;
    /** Text of the "discard changes?" confirmation. */
    discardCopy?: DiscardConfirmCopy;
    /** Which edge the mobile drawer comes from. Default "down" (bottom). */
    drawerDirection?: "down" | "up" | "left" | "right";
    /** Render the drawer on every screen size. */
    forceDrawer?: boolean;
    /**
     * Close when the route changes (e.g. a link inside was followed). On by
     * default; it skips the dirty guard, since the page is already leaving.
     */
    closeOnNavigate?: boolean;
};

const dialogSizeMap: Record<NonNullable<DialogProps["size"]>, string> = {
    sm: "sm:max-w-sm h-[40vh]",
    md: "sm:max-w-xl h-[60vh]",
    lg: "sm:max-w-2xl h-[80vh]",
    xl: "sm:max-w-4xl h-[90vh]",
    full: "sm:max-w-[95vw] h-[95vh]",
};

const drawerSizeMap: Record<NonNullable<DialogProps["size"]>, string> = {
    sm: "h-[40vh]",
    md: "h-[60vh]",
    lg: "h-[80vh]",
    xl: "h-[90vh]",
    full: "h-[95vh]",
};

/**
 * Dialog on desktop, drawer on mobile. Each one is its own dirty-guard
 * scope: a form inside that calls `useDirtyGuard(isDirty)` makes every way
 * of closing (overlay, Escape, swipe, a close button) ask "discard
 * changes?" first. Close buttons inside should call
 * `useFormDialog().requestClose(...)` or be a DialogClose (both go through
 * the guard).
 */
const ResponsiveDialog = (props: DialogProps) => (
    <FormDialogProvider copy={props.discardCopy}>
        <ResponsiveDialogInner {...props} />
    </FormDialogProvider>
);

/**
 * While the dialog is open: a navigation (back button, a link) with unsaved
 * changes asks "discard changes?" first. Mounted only while open, so pages
 * with their own guard (useUnsavedChanges) don't get a second blocker.
 */
function DialogNavigationGuard() {
    const guard = useFormDialog();
    const blocker = useBlocker(({ currentLocation, nextLocation }) =>
        currentLocation.pathname !== nextLocation.pathname && guard.checkDirty());
    const blockerRef = React.useRef(blocker);
    blockerRef.current = blocker;

    const blockedKey = blocker.state === "blocked" ? blocker.location.key : null;
    React.useEffect(() => {
        if (!blockedKey) return;
        void guard.confirmDiscard().then((discard) => {
            const current = blockerRef.current;
            if (current.state !== "blocked") return;
            if (discard) current.proceed();
            else current.reset();
        });
    }, [blockedKey, guard]);

    return null;
}

function ResponsiveDialogInner(props: DialogProps) {
    const isDesktop = useMediaQuery("(min-width: 768px)");
    const guard = useFormDialog();
    const [innerOpen, setInnerOpen] = React.useState(props.defaultOpen ?? false);
    const controlled = props.open !== undefined;
    const open = controlled ? props.open : innerOpen;
    const { onOpenChange, guardDirty = true } = props;

    const setOpen = React.useCallback(
        (next: boolean) => {
            if (!controlled) setInnerOpen(next);
            onOpenChange?.(next);
        },
        [controlled, onOpenChange],
    );

    const handleOpenChange = React.useCallback(
        (next: boolean) => {
            if (next || !guardDirty) return setOpen(next);
            guard.requestClose(() => setOpen(false));
        },
        [guard, guardDirty, setOpen],
    );

    // Following a link inside (a profile in a followers list, say) changes the
    // route but keeps this component mounted, so close it ourselves.
    const { pathname } = useLocation();
    const lastPath = React.useRef(pathname);
    const closeOnNavigate = props.closeOnNavigate ?? true;
    React.useEffect(() => {
        if (lastPath.current === pathname) return;
        lastPath.current = pathname;
        if (open && closeOnNavigate) setOpen(false);
    }, [pathname, open, closeOnNavigate, setOpen]);

    const size = props.size;

    if (isDesktop && !props.forceDrawer) {
        return (
            <Dialog open={open} onOpenChange={handleOpenChange}>
                {props.trigger && <DialogTrigger render={props.trigger}></DialogTrigger>}
                <DialogContent className={cn("bg-background", size && dialogSizeMap[size], props.contentClassName)} showCloseButton={props.showCloseButton}>
                    {props.title || props.description ? (
                        <DialogHeader className={cn("h-fit", props.headerClassName)}>
                            {props.title && <DialogTitle>{props.title}</DialogTitle>}
                            {props.description && <DialogDescription>{props.description}</DialogDescription>}
                        </DialogHeader>
                    ) : null}
                    {props.children}
                    {props.footer && (
                        <DialogFooter className={cn(" h-fit", props.footerClassName)}>
                            {props.footer}
                        </DialogFooter>
                    )}
                    <DiscardConfirmOutlet />
                    {open && guardDirty && <DialogNavigationGuard />}
                </DialogContent>
            </Dialog>
        )
    };
    return (
        <Drawer open={open} onOpenChange={handleOpenChange} showSwipeHandle swipeDirection={props.drawerDirection}>
            {props.trigger && <DrawerTrigger render={props.trigger}></DrawerTrigger>}
            <DrawerContent className={cn('bg-background', size && drawerSizeMap[size], props.contentClassName)}>
                {props.title || props.description ? (
                    <DrawerHeader className={cn("pb-4", props.headerClassName)}>
                        {props.title && <DrawerTitle>{props.title}</DrawerTitle>}
                        {props.description && <DrawerDescription>{props.description}</DrawerDescription>}
                    </DrawerHeader>
                ) : null}
                <div className={cn("p-4", props.bodyClassName)}>
                    {props.children}
                </div>
                {props.footer && (
                    <DrawerFooter className={props.footerClassName}>
                        {props.footer}
                    </DrawerFooter>
                )}
                <DiscardConfirmOutlet />
                {open && guardDirty && <DialogNavigationGuard />}
            </DrawerContent>
        </Drawer>
    );
}

export default ResponsiveDialog
