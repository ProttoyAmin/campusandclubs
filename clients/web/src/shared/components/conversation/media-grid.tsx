import { HugeiconsIcon } from "@hugeicons/react";
import { File01Icon } from "@hugeicons/core-free-icons";
import { Spinner } from "design/components/ui/spinner";
import { cn } from "design/lib/utils";
import type { ConversationMedia as MediaT } from "./types";

const isImage = (m: MediaT) => m.mime_type?.startsWith("image/");
const isVideo = (m: MediaT) => m.mime_type?.startsWith("video/");
const isBusy = (m: MediaT) => m.status !== "ready" && m.status !== "failed";

function MediaTile({ media }: { media: MediaT }) {
    const src = media.url ?? media.preview_url ?? undefined;

    if ((isImage(media) || isVideo(media)) && src) {
        return (
            <div className="relative overflow-hidden rounded-xl bg-muted">
                {isImage(media) ? (
                    <a href={media.url ?? undefined} target="_blank" rel="noopener noreferrer">
                        <img
                            src={src}
                            alt={media.original_file_name}
                            loading="lazy"
                            className="h-full max-h-72 w-full object-cover"
                        />
                    </a>
                ) : (
                    <video src={src} controls preload="metadata" className="h-full max-h-72 w-full object-cover" />
                )}
                {isBusy(media) && (
                    <div className="absolute inset-0 flex items-center justify-center bg-background/40">
                        <Spinner />
                    </div>
                )}
            </div>
        );
    }

    return (
        <a
            href={media.url ?? undefined}
            target="_blank"
            rel="noopener noreferrer"
            className={cn(
                "flex items-center gap-2 rounded-xl border bg-background px-3 py-2 text-sm hover:bg-muted",
                !media.url && "pointer-events-none opacity-70",
            )}
        >
            {isBusy(media) ? <Spinner className="size-4" /> : <HugeiconsIcon icon={File01Icon} className="size-4" />}
            <span className="truncate max-w-48">{media.original_file_name}</span>
            {media.status === "failed" && <span className="text-destructive text-xs">failed</span>}
        </a>
    );
}

/** Attachments of a message: images/videos in a grid, other files as rows. */
export function MessageMediaGrid({ media, align = "start" }: { media: MediaT[] | undefined; align?: "start" | "end" }) {
    if (!media?.length) return null;
    const sorted = [...media].sort((a, b) => a.position - b.position);
    const visual = sorted.filter((m) => isImage(m) || isVideo(m));
    const files = sorted.filter((m) => !isImage(m) && !isVideo(m));

    return (
        <div className={cn("flex flex-col gap-1 max-w-80", align === "end" ? "items-end" : "items-start")}>
            {visual.length > 0 && (
                <div className={cn("grid gap-1 w-full", visual.length > 1 ? "grid-cols-2" : "grid-cols-1")}>
                    {visual.map((m) => <MediaTile key={m.id} media={m} />)}
                </div>
            )}
            {files.map((m) => <MediaTile key={m.id} media={m} />)}
        </div>
    );
}
