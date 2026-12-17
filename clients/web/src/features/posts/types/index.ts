/**
 * Post types. Every shape comes from the generated SDK (backend
 * apps/posts/serializer); this file only names them for the feature.
 */
import type {
    ClubRoleBadge,
    KindBdaEnum,
    LikeState,
    Post,
    PostEmbed,
    PostMedia,
    PostPage,
    PostPeoplePage,
    ReplyPolicyEnum,
    RepostState,
    Thread,
    ThreadReply,
    ThreadReplyPage,
} from "@campus/api";

/** The club unit a post is filed under (`post.unit`; not in the generated SDK until it's regenerated). */
export type PostUnit = { id: number; name: string; color: string };

/** `post.unit`, or null. */
export const postUnit = (post: object): PostUnit | null =>
    (post as { unit?: PostUnit | null }).unit ?? null;

export type {
    ClubRoleBadge,
    LikeState,
    Post,
    PostEmbed,
    PostMedia,
    PostPage,
    PostPeoplePage,
    RepostState,
    Thread,
    ThreadReply,
    ThreadReplyPage,
};

export type PostKind = KindBdaEnum;
export type ReplyPolicy = ReplyPolicyEnum;

/** Anything a PostCard can draw: a list card, or a reply in a thread (with its first replies). */
export type PostCardData = Post | ThreadReply;

/** What the create form sends. `clubs` empty = a personal post; one post per club otherwise. */
export type PostCreatePayload = {
    content?: string;
    media?: File[];
    clubs?: number[];
    reply_policy?: ReplyPolicy;
    /** One of the club's units (needs exactly one club). */
    unit?: number;
};

/** A reply or a quote: text and/or files. */
export type PostWritePayload = {
    content?: string;
    media?: File[];
};
