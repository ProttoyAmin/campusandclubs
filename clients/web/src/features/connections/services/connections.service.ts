import { connectionsClient, type PageParams } from "../api/connections.client";

/** The connections use cases the hooks call (one line each, so the client stays swappable). */
class ConnectionsService {
  private client = connectionsClient;

  relationship = (userId: string) => this.client.relationship(userId);
  follow = (userId: string) => this.client.follow(userId);
  unfollow = (userId: string) => this.client.unfollow(userId);
  removeFollower = (userId: string) => this.client.removeFollower(userId);
  block = (userId: string) => this.client.block(userId);
  unblock = (userId: string) => this.client.unblock(userId);

  followers = (userId: string, params?: PageParams) => this.client.followers(userId, params);
  following = (userId: string, params?: PageParams) => this.client.following(userId, params);
  mutual = (userId: string, params?: PageParams) => this.client.mutual(userId, params);
  suggestions = (params?: PageParams) => this.client.suggestions(params);

  requests = (params?: PageParams) => this.client.requests(params);
  sentRequests = (params?: PageParams) => this.client.sentRequests(params);
  accept = (userId: string) => this.client.accept(userId);
  reject = (userId: string) => this.client.reject(userId);
  acceptAll = () => this.client.acceptAll();
}

export const connections = new ConnectionsService();
