import type { AxiosInstance } from "axios";
import { BaseClient, data, endpoints } from "@/settings/api";
import type {
    LikeState,
    Post,
    PostCreatePayload,
    PostPage,
    PostPeoplePage,
    PostWritePayload,
    ReplyPolicy,
    RepostState,
    Thread,
} from "../types";

/** Multipart body: repeated keys for lists (`media`, `clubs`), which DRF reads with getlist. */
function toFormData(input: PostCreatePayload | PostWritePayload): FormData {
    const form = new FormData();
    if (input.content) form.append("content", input.content);
    for (const file of input.media ?? []) form.append("media", file);
    if ("clubs" in input) for (const club of input.clubs ?? []) form.append("clubs", String(club));
    if ("reply_policy" in input && input.reply_policy) form.append("reply_policy", input.reply_policy);
    if ("unit" in input && input.unit) form.append("unit", String(input.unit));
    return form;
}

const multipart = { headers: { "Content-Type": "multipart/form-data" } };

/**
 * /api/v1/posts/. Each method returns the payload; `data()` unwraps the
 * envelope where the endpoint has one (feed and lists are still bare pages).
 */
export class PostsClient extends BaseClient<Post, never, never> {
    constructor(client?: AxiosInstance) {
        super(endpoints.v1.posts.base, client);
    }

    list(params: Record<string, unknown> = {}) {
        return data<PostPage>(this.client.get(this.endpoint, { params }));
    }

    feed(page = 1) {
        return data<PostPage>(this.client.get(`${this.endpoint}feed/`, { params: { page } }));
    }

    trending(page = 1) {
        return data<PostPage>(this.client.get(`${this.endpoint}trending/`, { params: { page } }));
    }

    /** The post as a thread: ancestors, the post, a page of direct replies. */
    thread(postId: string, page = 1) {
        return data<Thread>(this.client.get(`${this.endpoint}${postId}/`, { params: { page } }));
    }

    /** One post per selected club (or one personal post). */
    createPost(input: PostCreatePayload) {
        return data<Post[]>(this.client.post(this.endpoint, toFormData(input), multipart));
    }

    edit(postId: string, input: { content?: string; reply_policy?: ReplyPolicy }) {
        return data<Post>(this.client.patch(`${this.endpoint}${postId}/`, input));
    }

    /** Author: delete. Club moderator: remove with a reason. */
    remove(postId: string, reason?: string) {
        return this.client.delete(`${this.endpoint}${postId}/`, { params: reason ? { reason } : undefined });
    }

    reply(postId: string, input: PostWritePayload) {
        return data<Post>(this.client.post(`${this.endpoint}${postId}/replies/`, toFormData(input), multipart));
    }

    replies(postId: string, page = 1) {
        return data<PostPage>(this.client.get(`${this.endpoint}${postId}/replies/`, { params: { page } }));
    }

    quote(postId: string, input: PostWritePayload & { clubs?: number[] }) {
        return data<Post>(this.client.post(`${this.endpoint}${postId}/quote/`, toFormData(input), multipart));
    }

    /** Who liked the post (newest first), a page of users. */
    likers(postId: string, page = 1) {
        return data<PostPeoplePage>(this.client.get(`${this.endpoint}${postId}/activity/likes/`, { params: { page } }));
    }

    /** Who reposted the post, a page of users. */
    reposters(postId: string, page = 1) {
        return data<PostPeoplePage>(this.client.get(`${this.endpoint}${postId}/activity/reposts/`, { params: { page } }));
    }

    /** Quotes of the post, a page of cards. */
    quotes(postId: string, page = 1) {
        return data<PostPage>(this.client.get(`${this.endpoint}${postId}/quotes/`, { params: { page } }));
    }

    /** Flips the like; answers the new state. Rate limited (429 when hammered). */
    toggleLike(postId: string) {
        return data<LikeState>(this.client.post(`${this.endpoint}${postId}/like/`));
    }

    repost(postId: string) {
        return data<RepostState>(this.client.post(`${this.endpoint}${postId}/repost/`));
    }

    unrepost(postId: string) {
        return data<RepostState>(this.client.delete(`${this.endpoint}${postId}/repost/`));
    }
}

export const postsClient = new PostsClient();
