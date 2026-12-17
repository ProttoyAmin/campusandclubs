import { useRequireAuth } from "@/guards/guard";
import React from 'react';
import { Button } from 'design/components/ui/button';
import { toast } from 'design/components/ui/toast';
import { HugeiconsIcon } from '@hugeicons/react';
import { Refresh03Icon, RefreshCcwDotIcon } from '@hugeicons/core-free-icons';
import type { Post } from '@/features/posts/types';
import { useRepostMutation } from '@/features/posts/mutations';
import { apiErrorMessage } from '@/features/club/components/forms/settings-save-bar';

type Props = {
    post: Pick<Post, "id" | "is_reposted" | "repost_count" | "author">
    onRepost?: (e: React.MouseEvent) => void
}

/** Repost / undo. Optimistic, settles on the server's answer. */
const Repost = ({ post, onRepost }: Props) => {
    const [isReposted, setIsReposted] = React.useState(!!post.is_reposted);
    const [repostCount, setRepostCount] = React.useState(post.repost_count);
    const repost = useRepostMutation(post.id, post.author?.username);
    const { requireAuth } = useRequireAuth();

    React.useEffect(() => {
        if (repost.isPending) return;
        setIsReposted(!!post.is_reposted);
        setRepostCount(post.repost_count);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [post.is_reposted, post.repost_count]);

    return (
        <div
            onClick={(e: React.MouseEvent) => {
                if (onRepost) {
                    onRepost(e);
                    return;
                }
                e.stopPropagation();
                if (!requireAuth("repost")) return;
                if (repost.isPending) return;
                const nextReposted = !isReposted;
                setIsReposted(nextReposted);
                setRepostCount(prev => prev + (nextReposted ? 1 : -1));
                repost.mutate(nextReposted, {
                    onSuccess: (state) => {
                        setIsReposted(state.is_reposted);
                        setRepostCount(state.repost_count);
                    },
                    onError: (error) => {
                        setIsReposted(!nextReposted);
                        setRepostCount(prev => prev + (nextReposted ? -1 : 1));
                        toast.add({ title: "Couldn't repost", description: apiErrorMessage(error, "Try again in a moment."), type: "error" });
                    },
                });
            }}
            className='w-12'
        >
            <Button
                variant="ghost"
                size="lg"
                className="flex flex-row items-center gap-1 rounded-full hover:bg-accent/50"
            >
                <HugeiconsIcon
                    icon={isReposted ? RefreshCcwDotIcon : Refresh03Icon}
                    className={`size-5 transition-transform duration-300 ${isReposted ? "rotate-180 text-green-500" : "rotate-0"
                        }`}
                />

                <span className="text-xs text-muted-foreground">
                    {repostCount}
                </span>
            </Button>
        </div>
    )
}

export default Repost
