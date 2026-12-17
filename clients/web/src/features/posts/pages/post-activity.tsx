import React from "react";
import { NavLink, useParams } from "react-router-dom";
import { paths } from "@/settings/routes";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import NavigateButtons from "@/shared/components/navigate-buttons";
import { PeopleList } from "@/features/connections/components/people-list";
import { PersonRow } from "@/features/connections/components/person-row";
import { PersonFollowAction } from "@/features/connections/components/person-actions";
import PostCard from "../components/post-card";
import { usePostPeople, usePostQuotes, type ActivityTab } from "../hooks/posts.hooks";
import type { Post } from "../types";
import type { UserMinimal } from "@campus/api";

const TABS: { tab: ActivityTab; label: string }[] = [
    { tab: "likes", label: "Likes" },
    { tab: "reposts", label: "Reposts" },
    { tab: "quotes", label: "Quotes" },
];

const isTab = (value: string | undefined): value is ActivityTab =>
    value === "likes" || value === "reposts" || value === "quotes";

function People({ postId, tab }: { postId: string; tab: "likes" | "reposts" }) {
    const query = usePostPeople(postId, tab);
    const items = query.data?.pages.flatMap((page) => page.results) ?? [];
    return (
        <PeopleList<UserMinimal>
            items={items}
            isLoading={query.isLoading}
            hasNextPage={query.hasNextPage}
            isFetchingNextPage={query.isFetchingNextPage}
            fetchNextPage={() => query.fetchNextPage()}
            emptyTitle={tab === "likes" ? "No likes yet" : "No reposts yet"}
            emptyDescription={tab === "likes" ? "People who like this post show up here." : "People who repost this post show up here."}
            keyOf={(user) => user.id ?? user.username ?? ""}
            renderItem={(user) => <PersonRow user={user} actions={<PersonFollowAction user={user} />} />}
        />
    );
}

function Quotes({ postId }: { postId: string }) {
    const query = usePostQuotes(postId);
    const items = query.data?.pages.flatMap((page) => page.results) ?? [];
    return (
        <PeopleList<Post>
            items={items}
            isLoading={query.isLoading}
            hasNextPage={query.hasNextPage}
            isFetchingNextPage={query.isFetchingNextPage}
            fetchNextPage={() => query.fetchNextPage()}
            emptyTitle="No quotes yet"
            emptyDescription="Posts that quote this one show up here."
            keyOf={(post) => post.id}
            renderItem={(post) => <PostCard post={post} viewSource="other" />}
        />
    );
}

/**
 * /@/:username/posts/:postId/activity/:tab/ : who liked, who reposted, and
 * the quotes of a post. Each tab is its own URL, so it can be linked and
 * the back button moves between tabs.
 */
const PostActivity = () => {
    const { username = "", postId = "", tab } = useParams();
    const current: ActivityTab = isTab(tab) ? tab : "likes";
    const pageHeader = usePageHeader();

    React.useEffect(() => {
        const id = pageHeader.push(
            <div className="flex flex-col bg-background w-full">
                <div className="flex items-center gap-4 p-2">
                    <NavigateButtons hideForward />
                    <h1 className="text-lg font-semibold">Post activity</h1>
                </div>
                <nav className="flex border-b">
                    {TABS.map((item) => (
                        <NavLink
                            key={item.tab}
                            to={paths.private.user.posts.activity(username, postId, item.tab)}
                            replace
                            className={({ isActive }) =>
                                `flex-1 py-3 text-center text-sm font-medium border-b-2 transition-colors ${isActive ? "border-foreground text-foreground" : "border-transparent text-muted-foreground hover:text-foreground"}`
                            }
                        >
                            {item.label}
                        </NavLink>
                    ))}
                </nav>
            </div>,
        );
        return () => pageHeader.pop(id);
    }, [pageHeader.push, pageHeader.pop, username, postId]);

    return (
        <div className="p-2">
            {current === "quotes" ? <Quotes postId={postId} /> : <People key={current} postId={postId} tab={current} />}
        </div>
    );
};

export default PostActivity;
