import { useRequireAuth } from "@/guards/guard";
import { FavouriteIcon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import { Button } from 'design/components/ui/button';
import { toast } from 'design/components/ui/toast';
import React from 'react'
import type { Post } from '@/features/posts/types';
import { useToggleLikeMutation } from '@/features/posts/mutations';

type Props = {
    post: Pick<Post, "id" | "is_liked" | "like_count" | "author">
    onLike?: (e: React.MouseEvent) => void
}

const statusOf = (error: unknown) =>
    (error as { response?: { status?: number }; status?: number })?.response?.status
    ?? (error as { status?: number })?.status;

/**
 * Like button. Optimistic, then settles on the server's answer. Taps while a
 * request is in flight are ignored, and a 429 (the server caps flipping one
 * post on and off) rolls back with a "slow down" note.
 */
const Like = ({ post, onLike }: Props) => {
    const [liked, setLiked] = React.useState<boolean>(!!post.is_liked);
    const [count, setCount] = React.useState<number>(Number(post.like_count));
    const toggleLike = useToggleLikeMutation(post.id, post.author?.username);
    const { requireAuth } = useRequireAuth();

    // A refetch (or another card of the same post) brings a newer state.
    React.useEffect(() => {
        if (toggleLike.isPending) return;
        setLiked(!!post.is_liked);
        setCount(Number(post.like_count));
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [post.is_liked, post.like_count]);

    return (
        <div onClick={(e: React.MouseEvent) => {
            if (onLike) {
                onLike(e);
                return;
            }
            e.stopPropagation();
            if (!requireAuth("like")) return;
            if (toggleLike.isPending) return;
            const nextLiked = !liked;

            setLiked(nextLiked);
            setCount(prev => prev + (nextLiked ? 1 : -1));
            toggleLike.mutate(undefined, {
                onSuccess: (state) => {
                    setLiked(state.is_liked);
                    setCount(state.like_count);
                },
                onError: (error) => {
                    setLiked(!nextLiked);
                    setCount((prev) => prev + (nextLiked ? -1 : 1));
                    if (statusOf(error) === 429) {
                        toast.add({ title: "Slow down", description: "You're liking and unliking too fast. Try again in a minute.", type: "error" });
                    }
                }
            });
        }} className='w-12'>
            <Button variant={"ghost"} size={"lg"} className="flex flex-row items-center gap-1 rounded-full hover:bg-accent/50">
                <HugeiconsIcon icon={FavouriteIcon} className={`size-5 ${liked ? 'text-red-500' : 'text-muted-foreground'}`} fill={liked ? 'red' : 'none'} />
                <span className={`text-xs text-muted-foreground ${liked ? 'text-red-500' : 'text-muted-foreground'}`}>
                    {count}
                </span>
            </Button>
        </div>
    )
}

export default Like
