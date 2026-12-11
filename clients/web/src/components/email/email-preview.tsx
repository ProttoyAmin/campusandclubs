/**
 * Shows a rendered email (the server's real template) in a sandboxed
 * iframe, so its inline styles can't leak into the app and its links can't
 * run scripts. States: empty, loading (first render), refreshing (a newer
 * render is on its way), error.
 */
import { cn } from "design/lib/utils";
import { Spinner } from "design/components/ui/spinner";

type EmailPreviewProps = {
    subject?: string;
    html?: string;
    /** First render on its way: nothing to show yet. */
    isLoading?: boolean;
    /** A newer render is loading; the old one stays visible. */
    isRefreshing?: boolean;
    error?: string | null;
    /** Shown before there is anything to preview. */
    emptyMessage?: string;
    className?: string;
};

export function EmailPreview({
    subject,
    html,
    isLoading,
    isRefreshing,
    error,
    emptyMessage = "Start typing to see the email.",
    className,
}: EmailPreviewProps) {
    return (
        <div className={cn("flex min-h-0 flex-col gap-2", className)} aria-busy={isLoading || isRefreshing}>
            <div className="flex items-center justify-between gap-2 text-sm">
                <p className="truncate font-medium" title={subject}>
                    {subject || <span className="text-muted-foreground">No subject</span>}
                </p>
                {isRefreshing && <Spinner className="size-3.5 shrink-0" />}
            </div>
            <div className="relative min-h-64 flex-1 overflow-hidden rounded-md border bg-white">
                {error ? (
                    <p className="p-4 text-sm text-destructive">{error}</p>
                ) : html ? (
                    <iframe
                        title="Email preview"
                        srcDoc={html}
                        sandbox="allow-popups allow-popups-to-escape-sandbox"
                        className="absolute inset-0 size-full"
                    />
                ) : (
                    <div className="flex size-full items-center justify-center p-4 text-sm text-muted-foreground">
                        {isLoading ? <Spinner /> : emptyMessage}
                    </div>
                )}
            </div>
        </div>
    );
}

export default EmailPreview;
