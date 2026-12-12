import type {
  PatchedUserUpdateRequest,
} from "@campus/api";
import { userClient } from "../api/user.client";

export class UserService {
  private userClient = userClient;
  public authenticated: boolean = false;

  async update(data: PatchedUserUpdateRequest) {
    const response = await this.userClient.updateProfile(data);
    return response.data;
  }

  /** Upload a new profile photo; returns my updated profile. */
  async upload_avatar(file: File) {
    const response = await this.userClient.uploadAvatar(file);
    return response.data.data;
  }

  /** Remove the profile photo; returns my updated profile. */
  async remove_avatar() {
    const response = await this.userClient.removeAvatar();
    return response.data.data;
  }

  async me() {
    const response = await this.userClient.fetchMe();
    return response.data;
  }

  async clubs() {
    const response = await this.userClient.getUserClubs();
    return response.data;
  }

  async emails() {
    const response = await this.userClient.get_my_emails();
    return response.data;
  }

  async affiliations() {
    const response = await this.userClient.get_my_affiliations();
    return response.data;
  }

  async userByUsername(username: string) {
    const response = await this.userClient.getUser(username);
    if (response.status === 404) return null;
    return response.data;
  }

  async posts(userId: string, media?: "True" | "False") {
    const response = await this.userClient.getUserPosts(userId, media);
    return response.data;
  }

  async feed() {
    const response = await this.userClient.fetchFeed();
    return response.data;
  }

  async sessions() {
    const response = await this.userClient.getSessions();
    return response.data;
  }

  async revoke_session(sessionId: number) {
    const response = await this.userClient.revokeSession(sessionId);
    return response.data;
  }

  async revoke_other_sessions() {
    const response = await this.userClient.revokeOtherSessions();
    return response.data;
  }
}

export const user = new UserService();
