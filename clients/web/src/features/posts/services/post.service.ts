import { postsClient } from "../http/post.http";
import type { PostCreatePayload, PostWritePayload } from "../types";

export class PostService {
  create(data: PostCreatePayload) {
    return postsClient.createPost(data);
  }

  feed(page = 1) {
    return postsClient.feed(page);
  }

  list(params: Record<string, unknown> = {}) {
    return postsClient.list(params);
  }

  list_with_media() {
    return postsClient.list({ media: "True" });
  }

  list_without_media() {
    return postsClient.list({ media: "False" });
  }

  /** The post as a thread ({ancestors, post, replies}). */
  thread(id: string, page = 1) {
    return postsClient.thread(id, page);
  }

  reply(post_id: string, data: PostWritePayload) {
    return postsClient.reply(post_id, data);
  }

  quote(post_id: string, data: PostWritePayload & { clubs?: number[] }) {
    return postsClient.quote(post_id, data);
  }

  soft_delete(post_id: string, reason?: string) {
    return postsClient.remove(post_id, reason);
  }

  likers(post_id: string, page = 1) {
    return postsClient.likers(post_id, page);
  }

  reposters(post_id: string, page = 1) {
    return postsClient.reposters(post_id, page);
  }

  quotes(post_id: string, page = 1) {
    return postsClient.quotes(post_id, page);
  }

  toggleLike(post_id: string) {
    return postsClient.toggleLike(post_id);
  }

  setReposted(post_id: string, reposted: boolean) {
    return reposted ? postsClient.repost(post_id) : postsClient.unrepost(post_id);
  }
}

export const posts = new PostService();
