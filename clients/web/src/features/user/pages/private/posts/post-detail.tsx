import { useRequireAuth } from "@/guards/guard";
import { Link, useParams } from 'react-router-dom';
import { usePost } from '@/features/posts/hooks/posts.hooks';
import PostCard from '@/features/posts/components/post-card';
import { useReplyMutation } from '@/features/posts/mutations';
import { useMe } from '@/features/user/hooks/user.hooks';
import CommentBoxForm, { type CommentBoxFormHandle } from '@/features/posts/components/forms/comment-box-form';
import EmptyState from '@/shared/components/empty-state';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import React, { useEffect } from 'react';
import NavigateButtons from '@/shared/components/navigate-buttons';
import { useLocation, useNavigate } from 'react-router-dom';
import { paths } from '@/settings/routes';
import { userSlug } from "@/utils/unavailable-user";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import { toast } from "design/components/ui/toast";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import type { ThreadReply } from "@/features/posts/types";
import { useOpenedPostView } from "@/features/posts/views/use-post-view";

/** A direct reply and, under it, its first replies (the rest open in their own thread). */
const ReplyBranch = ({ reply }: { reply: ThreadReply }) => {
    const hidden = reply.reply_count - reply.children.length;
    return (
        <div className="border-b">
            <PostCard post={reply} showReplyingTo={false} viewSource="thread" />
            {reply.children.length > 0 && (
                <div className="ml-8 border-l pl-2">
                    {reply.children.map((child) => (
                        <PostCard key={child.id} post={child} showReplyingTo={false} viewSource="thread" />
                    ))}
                </div>
            )}
            {hidden > 0 && (
                <Link
                    to={paths.private.user.posts.detail(userSlug(reply.author), reply.id)}
                    className="block pl-14 pb-2 text-xs text-blue-400 hover:underline"
                >
                    Show {hidden} more {hidden === 1 ? "reply" : "replies"}
                </Link>
            )}
        </div>
    );
};

/**
 * A post as a thread: the posts it answers (ancestors), the post, a reply
 * box, and its direct replies with their first replies inline.
 */
const PostDetail = () => {
    const { username, postId } = useParams();
    const commentFormRef = React.useRef<CommentBoxFormHandle>(null);
    const { thread, ancestors, post, replies, replyCount } = usePost(postId as string);
    const reply = useReplyMutation();
    // Opening a post is a view of it.
    useOpenedPostView(post?.id);
    const { requireAuth } = useRequireAuth();
    const pageHeader = usePageHeader();
    const { data: currentUser } = useMe();
    const location = useLocation();
    const navigate = useNavigate();
    const state = location.state as {
        focusReply?: boolean;
    } | null;

    // The URL's username is cosmetic: put the author's in it.
    useEffect(() => {
        if (post && userSlug(post.author) !== username) {
            navigate(paths.private.user.posts.detail(userSlug(post.author), post.id), { replace: true, state });
        }
    }, [post, username, navigate, state]);

    useEffect(() => {
        if (post) {
            const id = pageHeader.push(
                <>
                    <div className="flex items-center gap-4 bg-background w-full p-2">
                        <NavigateButtons hideForward />
                        <div>
                            <h1 className="text-lg font-semibold">{post.kind === "reply" ? "Reply" : "Post"}</h1>
                            <p className="text-sm text-muted-foreground">{post.view_count} <span>{post.view_count > 1 ? "views" : "view"}</span></p>
                        </div>
                    </div>
                </>);
            return () => pageHeader.pop(id)
        }
    }, [pageHeader.push, pageHeader.pop, post, location.pathname])

    // `parent` is set when the box was opened from a reply ("@name " prefilled);
    // otherwise the reply goes to this post.
    const onComment = (data: { content: string, parent: string | null }) => {
        if (!requireAuth("comment") || !post) return;
        reply.mutate(
            { postId: data.parent ?? post.id, content: data.content },
            {
                onError: (error) =>
                    toast.add({ title: "Couldn't reply", description: apiErrorMessage(error, "Try again in a moment."), type: "error" }),
            },
        );
    }

    if (thread.isLoading) {
        return <div className="flex justify-center p-8"><Spinner /></div>;
    }
    if (!post) {
        return <EmptyState title="Post not found" description="It may have been deleted, or you can't see it." />;
    }

    return (
        <div className="flex flex-col gap-2">
            {ancestors.length > 0 && (
                <div className="border-l-2 ml-6">
                    {ancestors.map((ancestor) => (
                        <PostCard key={ancestor.id} post={ancestor} showReplyingTo={false} viewSource="thread" />
                    ))}
                </div>
            )}
            <PostCard post={post} enableNavigate={false} reduceContent={false} viewSource="thread" />
            {currentUser && (
                <div className="px-2 sticky bottom-10 z-10">
                    <CommentBoxForm ref={commentFormRef} user={currentUser} post={post} onComment={onComment} autoFocusReply={state?.focusReply || false} />
                </div>
            )}
            <div className="space-y-1">
                {replies.length ? (
                    <>
                        {replies.map((item) => (
                            <ReplyBranch key={item.id} reply={item} />
                        ))}
                        {thread.hasNextPage && (
                            <Button
                                variant="ghost"
                                className="w-full"
                                disabled={thread.isFetchingNextPage}
                                onClick={() => thread.fetchNextPage()}
                            >
                                {thread.isFetchingNextPage ? <Spinner /> : `Show more replies (${replyCount - replies.length})`}
                            </Button>
                        )}
                    </>
                ) : (
                    <EmptyState
                        title='No replies'
                        description='Be the first one to reply'
                    />
                )}
            </div>
        </div>
    )
}

export default PostDetail
