import React from 'react';
import EmptyState from '@/shared/components/empty-state';
import PostCard from '@/features/posts/components/post-card';
import type { Post as PostCardPost } from '@/features/posts/types';
import { HugeiconsIcon } from '@hugeicons/react';
import { Image03Icon } from '@hugeicons/core-free-icons';
import type { Post } from '@campus/api';
import { useFeed, useUser } from '@/features/user/hooks/user.hooks';
import { useParams } from 'react-router-dom';
import { useProfileOutlet } from '@/features/user/context/user-layout-context';

const UserMedia = () => {
    const { user } = useProfileOutlet()
    const { postsWithMedia } = useUser(user?.username || '');

    const { data: posts, refetch, isLoading } = postsWithMedia(user?.id || '')
    return (
        <>
            {posts?.results.length === 0 ? (
                <EmptyState
                    title=''
                    description='No media posts'
                    icon={<HugeiconsIcon icon={Image03Icon} className="size-6 text-gray-400" />}
                />
            ) : (
                <>
                    {posts?.results.map((post: PostCardPost) => (
                        <PostCard key={post.id} post={post} viewSource="profile" />
                    ))}
                </>
            )}
        </>
    )
}

export default UserMedia