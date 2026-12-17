import React, { useState } from "react";
import {
  Card,
  CardContent,
  CardHeader,
  CardDescription,
  CardFooter,
  CardAction,
} from "design/components/ui/card";
import {
  Avatar,
  AvatarImage,
  AvatarFallback,
} from "design/components/ui/avatar";
import { Button } from "design/components/ui/button";
import { HugeiconsIcon } from "@hugeicons/react";
import { MessageCircleIcon, MenuTwoLineIcon, Refresh03Icon, ViewIcon } from "@hugeicons/core-free-icons";
import { Link, useNavigate } from "react-router-dom";
import { getTimeAgo } from "@/utils/format-date";
import { paths } from "@/settings/routes";
import {
  DropdownMenuGroup,
  DropdownMenuItem,
} from "design/components/ui/dropdown-menu";
import ResponsiveDropDownMenu from "@/shared/components/responsive-dropdown-menu";
import { Skeleton } from "design/components/ui/skeleton";
import { useSession } from "@/features/auth/hooks";
import Like from "@/features/interactions/components/like";
import Repost from "@/features/interactions/components/repost";
import SendDirectPost from "@/features/interactions/components/send";
import AppAlertDialog from "@/shared/components/alert";
import VideoPlayer from "./video-player";
import { Badge } from "design/components/ui/badge";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { toast } from "design/components/ui/toast";
import { useDeletePostMutation } from "@/features/posts/mutations";
import { useRemoveClubPostMutation } from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import UserLink from "@/shared/components/user-link";
import { userInitial, userLabel, userSlug } from "@/utils/unavailable-user";
import type { Post, PostCardData, PostEmbed, PostMedia } from "../types";
import { postUnit } from "../types";
import type { PostViewSource } from "@/realtime";
import { usePostView } from "../views/use-post-view";

/** @deprecated Use `Post` from "@/features/posts/types" (the generated SDK type). */
export type PostExtended = Post;

/** Media in display order (copied: never sort the cached array in place). */
const ordered = (media: PostMedia[]) =>
  [...media].sort((a, b) => (a.position ?? 0) - (b.position ?? 0));

const detailPath = (post: Pick<Post, "id" | "author">) =>
  paths.private.user.posts.detail(userSlug(post.author), post.id);

function MediaStrip({ media, alt }: { media: PostMedia[]; alt: string }) {
  if (!media.length) return null;
  return (
    <div className="flex flex-row gap-4 p-0 min-h-fit overflow-x-scroll scrollbar-none">
      {ordered(media).map((item) => {
        switch (item.resource_type) {
          case "image":
            return (
              <img
                key={item.id}
                className="h-90 w-90 object-cover"
                src={item.secure_url ?? undefined}
                alt={`${alt}-${item.role}-${item.resource_type}`}
              />
            );
          case "video":
            return (
              <VideoPlayer
                key={item.id}
                // A plain <video> plays the file URL (local /storage/ in dev,
                // Cloudinary in prod); playback_url is HLS and needs a player.
                src={item.secure_url ?? ""}
                className="h-90 w-90 object-cover"
              />
            );
          default:
            return null;
        }
      })}
    </div>
  );
}

/** The quoted post inside a quote card. */
function QuotedPost({ quote }: { quote: PostEmbed }) {
  const navigate = useNavigate();
  if (quote.unavailable) {
    return (
      <div className="mt-2 rounded-xl border p-3 text-sm text-muted-foreground">
        This post is unavailable.
      </div>
    );
  }
  return (
    <div
      className="mt-2 rounded-xl border p-3 cursor-pointer hover:bg-accent/30"
      onClick={(e: React.MouseEvent) => {
        e.stopPropagation();
        navigate(detailPath(quote));
      }}
    >
      <div className="flex items-center gap-2 text-sm">
        <Avatar className="size-5">
          <AvatarImage src={quote.author.avatar || undefined} />
          <AvatarFallback>{userInitial(quote.author)}</AvatarFallback>
        </Avatar>
        <span className="font-semibold">{userLabel(quote.author)}</span>
        {quote.club && <span className="text-blue-400">@{quote.club.name}</span>}
        {quote.created_at && (
          <span className="text-xs text-muted-foreground">{getTimeAgo(quote.created_at)}</span>
        )}
      </div>
      {quote.content && <div className="whitespace-pre-wrap text-sm mt-1">{quote.content}</div>}
      {quote.media.length > 0 && (
        <div className="mt-2">
          <MediaStrip media={quote.media} alt={userLabel(quote.author)} />
        </div>
      )}
    </div>
  );
}

export const PostCardSkeleton = () => {
  return (
    <>
      <div className="bg-background rounded-none h-fit flex flex-col gap-2 px-1 py-1 md:px-4 md:py-2">
        <div className="flex gap-2.5 items-center justify-between">
          <div className="flex gap-2.5 items-center">
            <Skeleton className="h-12 w-12 rounded-full" />
            <div className="space-y-2">
              <Skeleton className="h-4 w-25" />
              <Skeleton className="h-4 w-12.5" />
            </div>
          </div>
          <div>
            <Skeleton className="h-6 w-10" />
          </div>
        </div>
        <div className={`w-full`}>
          <div className="pl-14 flex flex-col gap-1 items-start">
            <Skeleton className="w-1/2 h-40" />
          </div>
        </div>
      </div>
    </>
  );
};

type PostCardProps = {
  /** Any card: a post, reply, quote or repost (a repost draws the post it re-shares). */
  post: PostCardData;
  enableNavigate?: boolean;
  reduceContent?: boolean;
  /** Inside a club's page: show the author's club roles instead of the club name. */
  showMembership?: boolean;
  /** Show "Replying to @x" on replies (off inside a thread, where the line shows it). */
  showReplyingTo?: boolean;
  className?: string;
  /** Where the card is shown, for view counting (feed, profile, club, thread...). */
  viewSource?: PostViewSource;
};

const compact = new Intl.NumberFormat(undefined, { notation: "compact" });

/** View count; tapping it explains what a view is. */
function Views({ count }: { count: number }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button
        variant="ghost"
        size="lg"
        className="flex flex-row items-center gap-1 rounded-full hover:bg-accent/50"
        onClick={(e: React.MouseEvent) => {
          e.stopPropagation();
          setOpen(true);
        }}
      >
        <HugeiconsIcon icon={ViewIcon} className="size-5" />
        <span className="text-xs text-muted-foreground">{compact.format(count)}</span>
      </Button>
      <ResponsiveDialog open={open} onOpenChange={setOpen} title="Views">
        <div className="space-y-3 p-2 text-sm text-muted-foreground">
          <p>
            Views are how many times this post was seen. A view counts when at least half of
            the post stays on screen for about a second, or when someone opens it.
          </p>
          <p>
            Everyone's views count, the author's too. The same person seeing it again within
            10 minutes counts once.
          </p>
        </div>
      </ResponsiveDialog>
    </>
  );
}

/**
 * One card for every kind of post, personal or in a club:
 * - repost: "@x reposted" above the re-shared post's card (actions act on that post)
 * - quote: the text, then the quoted post in a box
 * - reply: "Replying to @x" (in lists)
 * - club post: "@club" next to the author, or the author's roles in the club's own page
 * - deleted reply kept in a thread: a short placeholder
 */
const PostCard = (props: PostCardProps) => {
  const { post } = props;
  if (post.kind === "repost") {
    if (!post.repost_of) return null;
    return (
      <div className={props.className}>
        <div className="flex items-center gap-2 pl-12 pt-2 text-xs text-muted-foreground">
          <HugeiconsIcon icon={Refresh03Icon} className="size-4" />
          <UserLink user={post.author} className="hover:underline font-semibold" />
          <span>reposted</span>
        </div>
        <PostCardBody {...props} post={post.repost_of} />
      </div>
    );
  }
  return <PostCardBody {...props} />;
};

const PostCardBody = ({
  post,
  enableNavigate = true,
  reduceContent = true,
  showMembership = false,
  showReplyingTo = true,
  className,
  viewSource = "feed",
}: PostCardProps) => {
  const navigate = useNavigate();
  const { data: session } = useSession();
  const [open, setOpen] = useState<boolean>(false);
  const viewRef = usePostView<HTMLDivElement>(post.is_deleted ? undefined : post.id, viewSource);
  const [attemptRemove, setAttemptRemove] = useState<boolean>(false);
  const [moderating, setModerating] = useState<boolean>(false);
  const [removalReason, setRemovalReason] = useState<string>("");

  const isAuthor = Boolean(
    session?.data?.authenticated && post.author.id === session.data.user?.id,
  );
  // Moderators (posts.manage) remove someone else's club post with a reason.
  const canModerate = !isAuthor && Boolean(post.club && post.can_remove);
  const deletePost = useDeletePostMutation(post.author?.username);
  const removeClubPost = useRemoveClubPostMutation(String(post.club?.id ?? ""), post.club?.slug);
  const onRemoved = {
    onSuccess: () => toast.add({ title: "Post removed", type: "success" }),
    onError: (e: unknown) => toast.add({ title: apiErrorMessage(e), type: "error" }),
  };

  if (post.is_deleted) {
    return (
      <div className={`px-4 py-3 text-sm text-muted-foreground ${className ?? ""}`}>
        This post was deleted.
      </div>
    );
  }

  const roles = post.club_roles ?? [];
  const unit = postUnit(post);
  const words = post.content.split(/\s+/);
  return (
    <>
      {/* <pre>{JSON.stringify(post, null, 2)}</pre> */}
      <div ref={viewRef}>
      <Card className={`bg-background rounded-none h-fit flex flex-row gap-2 px-1 py-1 md:px-2 md:py-2 ring-0 ${className ?? ""}`}>
        <CardHeader className="flex flex-col items-center py-2">
          <UserLink user={post.author}>
            <Avatar>
              <AvatarImage src={post.author.avatar || undefined} />
              <AvatarFallback>
                {userInitial(post.author)}
              </AvatarFallback>
            </Avatar>
          </UserLink>
        </CardHeader>
        <div
          className={`w-full`}
          onClick={(e: React.MouseEvent) => {
            e.stopPropagation();
          }}
        >
          <CardDescription className="flex flex-row justify-between items-center">
            <div className="flex flex-row gap-2 items-center">
              <UserLink user={post.author}>
                <span className="text-base text-accent-foreground hover:underline font-bold cursor-pointer">
                  {userLabel(post.author)}
                </span>
              </UserLink>
              <span className="text-xs text-muted-foreground">
                {getTimeAgo(post.created_at)}
              </span>
              {post.is_edited && (
                <span className="text-xs text-muted-foreground">· edited</span>
              )}
              {post.club && (
                <>
                  {showMembership ? (
                    <>
                      {roles.map((role) => (
                        <Badge
                          key={role.name}
                          className="bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300"
                          style={role.color ? { backgroundColor: `${role.color}22`, color: role.color } : undefined}
                        >
                          {role.name}
                        </Badge>
                      ))}
                    </>
                  ) : (
                    <Link
                      to={`${paths.public.club.slug(post.club?.slug || "")}`}
                    >
                      <span className="text-blue-400 hover:underline font-semibold cursor-pointer">
                        @{post.club?.name}
                      </span>
                    </Link>
                  )}
                  {unit && (
                    <Badge
                      variant="outline"
                      style={unit.color ? { borderColor: unit.color, color: unit.color } : undefined}
                    >
                      {unit.name}
                    </Badge>
                  )}
                </>
              )}
            </div>
            <ResponsiveDropDownMenu
              open={open}
              onOpenChange={setOpen}
              trigger={
                <Button
                  variant={"ghost"}
                  onClick={(e: React.MouseEvent) => {
                    e.preventDefault();
                    e.stopPropagation();
                  }}
                >
                  <HugeiconsIcon icon={MenuTwoLineIcon} className="size-6" />
                </Button>
              }
            >
              <DropdownMenuGroup className={""}>
                <DropdownMenuItem
                  className={"p-4 cursor-pointer"}
                  onClick={() => navigate(paths.private.user.posts.activity(userSlug(post.author), post.id))}
                >
                  Post activity
                </DropdownMenuItem>
                <DropdownMenuItem className={"p-4 cursor-pointer"}>
                  Copy link
                </DropdownMenuItem>
                <DropdownMenuItem className={"p-4 cursor-pointer"}>
                  Save
                </DropdownMenuItem>
                <DropdownMenuItem className={"p-4 cursor-pointer"}>
                  Not interested
                </DropdownMenuItem>
                {isAuthor && (
                  <DropdownMenuItem
                    variant="destructive"
                    className={"p-4 cursor-pointer"}
                    onClick={() => setAttemptRemove(true)}
                  >
                    Remove
                  </DropdownMenuItem>
                )}
                {canModerate && (
                  <DropdownMenuItem
                    variant="destructive"
                    className={"p-4 cursor-pointer"}
                    onClick={() => {
                      setRemovalReason("");
                      setModerating(true);
                    }}
                  >
                    Remove as moderator
                  </DropdownMenuItem>
                )}
              </DropdownMenuGroup>
            </ResponsiveDropDownMenu>
          </CardDescription>
          <CardContent
            className={`p-0 ${enableNavigate ? "cursor-pointer" : ""}`}
            onClick={(e: React.MouseEvent) => {
              e.stopPropagation();
              if (enableNavigate) navigate(detailPath(post));
            }}
          >
            {showReplyingTo && post.kind === "reply" && post.reply_to_username && (
              <div className="text-xs text-muted-foreground mb-1">
                Replying to{" "}
                <Link
                  to={paths.private.user.profile(post.reply_to_username)}
                  className="text-blue-400 hover:underline"
                  onClick={(e) => e.stopPropagation()}
                >
                  @{post.reply_to_username}
                </Link>
              </div>
            )}
            {post.content && (
              <div className="whitespace-pre-wrap mb-4">
                {reduceContent && words.length > 25
                  ? words.slice(0, 25).join(" ") + "..."
                  : post.content}
              </div>
            )}
            <MediaStrip media={post.media} alt={userLabel(post.author)} />
            {post.quote_of && <QuotedPost quote={post.quote_of} />}
          </CardContent>
          <CardFooter className="p-0 mt-2">
            <div className="flex items-center">
              <CardAction>
                <Like post={post} />
              </CardAction>
              <CardAction>
                <Link
                  to={detailPath(post)}
                  state={{
                    focusReply: true,
                  }}
                >
                  <Button
                    variant={"ghost"}
                    size={"lg"}
                    className="flex flex-row items-center gap-1 rounded-full hover:bg-accent/50"
                  >
                    <HugeiconsIcon
                      icon={MessageCircleIcon}
                      className="size-5"
                    />
                    <span className="text-xs text-muted-foreground">
                      {post.reply_count}
                    </span>
                  </Button>
                </Link>
              </CardAction>
              <CardAction>
                <Repost post={post} />
              </CardAction>
              <CardAction>
                <SendDirectPost post={post} />
              </CardAction>
              <CardAction>
                <Views count={post.view_count} />
              </CardAction>
            </div>
          </CardFooter>
        </div>
      </Card>
      </div>
      <AppAlertDialog
        open={attemptRemove}
        onOpenChange={setAttemptRemove}
        title="Are you sure?"
        description="This action cannot be undone."
        onConfirm={() => {
          setAttemptRemove(false);
          deletePost.mutate(post.id, onRemoved);
        }}
        variant={"destructive"}
      />
      {canModerate && (
        <ResponsiveDialog
          open={moderating}
          onOpenChange={setModerating}
          title="Remove this post"
          description={`The author, ${userLabel(post.author)}, is notified with your reason.`}
        >
          <div className="space-y-3 p-2">
            <label htmlFor={`removal-reason-${post.id}`}>
              Reason{post.removal_needs_reason ? " (required)" : ""}
            </label>
            <textarea
              id={`removal-reason-${post.id}`}
              className="w-full border rounded-md p-2"
              rows={3}
              value={removalReason}
              onChange={(e) => setRemovalReason(e.target.value)}
            />
            <Button
              className="w-full"
              variant="destructive"
              disabled={
                removeClubPost.isPending ||
                (Boolean(post.removal_needs_reason) && !removalReason.trim())
              }
              onClick={() =>
                removeClubPost.mutate(
                  { postId: post.id, reason: removalReason.trim() },
                  {
                    ...onRemoved,
                    onSuccess: () => {
                      onRemoved.onSuccess();
                      setModerating(false);
                    },
                  },
                )
              }
            >
              Remove post
            </Button>
          </div>
        </ResponsiveDialog>
      )}
    </>
  );
};

export default PostCard;
