import type { AxiosInstance } from "axios";
import { endpoints } from "@/settings/api";
import type { AppSession } from "@/features/auth/services/authentication";
import { BaseClient } from "@/settings/api/";
import type {
  AvatarResponse,
  ChangePasswordRequest,
  EmailCodeSentResponse,
  EmailConfirmedResponse,
  EmailListResponse,
  GetMeResponse,
  GetMyAffiliationsResponse,
  GetMyClubsResponse,
  PaginatedUserMinimalList,
  PaginatedUserPostList,
  PatchedUserUpdateRequest,
  PrivateProfilePreview,
  SessionListResponse,
  UserDetail,
} from "@campus/api";

import { AxiosError, type AxiosResponse } from "axios";

/*
 * The response types below are the generated ones (@campus/api); the old
 * names stay as aliases so existing imports keep working.
 */

/** A profile the viewer may not see in full (`detail` says why). */
export type PrivateUserResponse = PrivateProfilePreview;

/** users/user/<username>/: the full profile or the private preview. */
export type UserResponse = UserDetail;

export type PaginatedPostsResult = PaginatedUserPostList;
export type PaginatedUserMinimalResult = PaginatedUserMinimalList;

/** me/sessions/ (envelope; `data` is the device list). */
export type UserSessions = SessionListResponse;

export type EmailConfirmResponse = EmailConfirmedResponse;
export type EmailCodeResendResponse = EmailCodeSentResponse;
export type UserEmailList = EmailListResponse;

export class UserClient extends BaseClient<
  AxiosResponse,
  GetMeResponse,
  PatchedUserUpdateRequest
> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.account.base, client);
  }

  async grabUsers(): Promise<AxiosResponse<PaginatedUserMinimalList>> {
      const response = await this.client.get<PaginatedUserMinimalList>(
        this.endpoint + "all/",
      );
      return response
  }

  async updateProfile(data: PatchedUserUpdateRequest): Promise<AxiosResponse<GetMeResponse>> {
    const response = await this.client.patch<GetMeResponse>(this.endpoint + "me/", data);
    return response;
  }

  /** me/avatar/: a new profile photo (multipart `file`). Answers with my profile. */
  async uploadAvatar(file: File): Promise<AxiosResponse<AvatarResponse>> {
    const body = new FormData();
    body.append("file", file);
    return this.client.post<AvatarResponse>(this.endpoint + "me/avatar/", body, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  }

  /** me/avatar/: back to the initial-letter placeholder. */
  async removeAvatar(): Promise<AxiosResponse<AvatarResponse>> {
    return this.client.delete<AvatarResponse>(this.endpoint + "me/avatar/");
  }

  async fetchMe(): Promise<AxiosResponse<GetMeResponse>> {
    const response = await this.client.get<GetMeResponse>(this.endpoint + "me/");
    return response;
  }

  async getUser(username: string): Promise<AxiosResponse<UserResponse>> {
    try {
      const response = await this.client.get<UserResponse>(
        this.endpoint + "users/user/" + username + "/",
      );
      return response;
    } catch (error) {
      const axiosError = error as AxiosError<UserResponse>;
      if (
        axiosError.response &&
        (axiosError.response.status === 403 ||
          axiosError.response.status === 404)
      ) {
        return axiosError.response;
      }
      throw error;
    }
  }

  async getUserClubs() {
    const response = await this.client.get<GetMyClubsResponse>(this.endpoint + "me/clubs/");
    return response;
  }

  async get_my_emails(): Promise<AxiosResponse<UserEmailList>> {
    const response = await this.client.get<UserEmailList>(
      this.endpoint + "me/emails/",
    );
    return response;
  }

  async addEmail(email: string) {
    const resopnse = await this.client.post<UserEmailList>(
      `${this.endpoint}me/emails/`,
      {
        email,
      },
    );
    return resopnse;
  }

  async requestEmailVerification(email: string): Promise<AxiosResponse> {
    const response = await this.client.post(
      `${this.endpoint}me/emails/`,
      { email },
    );
    return response;
  }

  /** Make a verified address the primary one (also the login email). */
  async changePrimaryEmail(email: string): Promise<AxiosResponse<UserEmailList>> {
    const response = await this.client.patch<UserEmailList>(
      `${this.endpoint}me/emails/`,
      { email },
    );
    return response;
  }

  /** Confirm the code emailed for an added address. */
  async confirmEmailCode(code: string): Promise<AxiosResponse<EmailConfirmResponse>> {
    return this.client.post<EmailConfirmResponse>(`${this.endpoint}me/emails/confirm/`, { code });
  }

  /** Email a new code for an unverified address on this account. */
  async resendEmailCode(email: string): Promise<AxiosResponse<EmailCodeResendResponse>> {
    return this.client.post<EmailCodeResendResponse>(`${this.endpoint}me/emails/resend/`, { email });
  }

  async deleteEmail(email: string): Promise<AxiosResponse<UserEmailList>> {
    const response = await this.client.delete<UserEmailList>(
      `${this.endpoint}me/emails/`,
      { data: { email } },
    );
    return response;
  }

  async passwordChange(data: ChangePasswordRequest): Promise<AxiosResponse<AppSession>> {
    const response = await this.client.post<AppSession>(
      `${this.endpoint}change-password/`,
      data,
    );
    return response;
  }

  async get_my_affiliations() {
    const response = await this.client.get<GetMyAffiliationsResponse>(
      this.endpoint + "me/affiliations/",
    );
    return response;
  }

  async fetchFeed(): Promise<AxiosResponse> {
    try {
      const response = await this.client.get(this.endpoint + "feed/");
      return response;
    } catch (err) {
      console.error("Feed error:", (err as AxiosError).response?.data);
      throw err;
    }
  }

  async getUserPosts(userId: string, media?: "True" | "False") {
    const response = await this.client.get(
      this.endpoint + `users/${userId}/posts${media ? `?media=${media}` : ""}`,
    );
    return response;
  }

  async searchUsers(username?: string) {
    const response = await this.client.get<PaginatedUserMinimalResult>(this.endpoint + "search/", { params: { q: username } });
    return response;
  }

  async getSessions(): Promise<AxiosResponse<UserSessions>> {
    const response = await this.client.get<UserSessions>(this.endpoint + "me/sessions/");
    return response;
  }

  async revokeSession(sessionId: number): Promise<AxiosResponse<UserSessions>> {
    const response = await this.client.delete<UserSessions>(this.endpoint + "me/sessions/" + `?id=${sessionId}`);
    return response;
  }

  async revokeOtherSessions(): Promise<AxiosResponse<UserSessions>> {
    const response = await this.client.post<UserSessions>(this.endpoint + "me/sessions/revoke-others/");
    return response;
  }
}

export const userClient = new UserClient();
