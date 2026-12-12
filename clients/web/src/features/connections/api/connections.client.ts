import type { AxiosInstance } from "axios";
import type {
  PaginatedFollowRequestList,
  PaginatedSentFollowRequestList,
  PaginatedUserMinimalList,
  Relationship,
} from "@campus/api";
import { BaseClient, endpoints } from "@/settings/api";

/** connections/... paths (apps/connections/urls.py). */
const url = {
  relationship: (id: string) => `users/${id}/relationship/`,
  follow: (id: string) => `users/${id}/follow/`,
  follower: (id: string) => `users/${id}/follower/`,
  followers: (id: string) => `users/${id}/followers/`,
  following: (id: string) => `users/${id}/following/`,
  mutual: (id: string) => `users/${id}/mutual/`,
  block: (id: string) => `users/${id}/block/`,
  suggestions: "suggestions/",
  requests: "requests/",
  sentRequests: "requests/sent/",
  acceptAll: "requests/accept-all/",
  accept: (id: string) => `requests/${id}/accept/`,
  reject: (id: string) => `requests/${id}/reject/`,
} as const;

export type PageParams = { page?: number; page_size?: number; search?: string };

/**
 * Follows, follow requests and blocks.
 *
 * Every action answers with the fresh `Relationship` (enveloped); lists are
 * plain DRF pages `{count, next, previous, results}`.
 */
export class ConnectionsClient extends BaseClient<unknown, unknown> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.connections.base, client);
  }

  private path(p: string) {
    return this.endpoint + p;
  }

  private async page<T>(p: string, params?: PageParams) {
    const res = await this.client.get<T>(this.path(p), { params });
    return res.data;
  }

  private async del<T>(p: string) {
    const res = await this.client.delete<{ data: T }>(this.path(p));
    return res.data.data;
  }

  /* ------------------------------ relationship ----------------------------- */

  relationship(userId: string) {
    return this.getPayload<Relationship>(this.path(url.relationship(userId)));
  }

  follow(userId: string) {
    return this.postPayload<Relationship>(this.path(url.follow(userId)));
  }

  /** Unfollow, or cancel a pending request. */
  unfollow(userId: string) {
    return this.del<Relationship>(url.follow(userId));
  }

  removeFollower(userId: string) {
    return this.del<Relationship>(url.follower(userId));
  }

  block(userId: string) {
    return this.postPayload<Relationship>(this.path(url.block(userId)));
  }

  unblock(userId: string) {
    return this.del<Relationship>(url.block(userId));
  }

  /* --------------------------------- lists -------------------------------- */

  followers(userId: string, params?: PageParams) {
    return this.page<PaginatedUserMinimalList>(url.followers(userId), params);
  }

  following(userId: string, params?: PageParams) {
    return this.page<PaginatedUserMinimalList>(url.following(userId), params);
  }

  mutual(userId: string, params?: PageParams) {
    return this.page<PaginatedUserMinimalList>(url.mutual(userId), params);
  }

  suggestions(params?: PageParams) {
    return this.page<PaginatedUserMinimalList>(url.suggestions, params);
  }

  /* -------------------------------- requests ------------------------------- */

  requests(params?: PageParams) {
    return this.page<PaginatedFollowRequestList>(url.requests, params);
  }

  sentRequests(params?: PageParams) {
    return this.page<PaginatedSentFollowRequestList>(url.sentRequests, params);
  }

  accept(userId: string) {
    return this.postPayload<Relationship>(this.path(url.accept(userId)));
  }

  reject(userId: string) {
    return this.postPayload<Relationship>(this.path(url.reject(userId)));
  }

  acceptAll() {
    return this.postPayload<{ accepted: number }>(this.path(url.acceptAll));
  }
}

export const connectionsClient = new ConnectionsClient();
