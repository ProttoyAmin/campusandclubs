import type { ChangePasswordRequest } from "@campus/api";
import { userClient } from "../api/user.client";
import { UserService } from "./user.service";
import type { AppSession } from "@/features/auth/types";
import type { ChangePasswordSchemaType } from "validation/auth";


class AccountService {
  private userClient = userClient;
  public user = new UserService();

  async users() {
    const users = await this.userClient.grabUsers();
    return users;
  }

  async add_email(email: string) {
    const response = await this.userClient.addEmail(email);
    return response.data;
  }

  async request_email_verification(email: string) {
    const response = await this.userClient.requestEmailVerification(email);
    return response.data;
  }

  async delete_email(email: string) {
    const response = await this.userClient.deleteEmail(email);
    return response.data;
  }

  async change_primary_email(email: string) {
    const response = await this.userClient.changePrimaryEmail(email);
    return response.data;
  }

  /** Confirm the code sent to a newly added address. */
  async verify_email(code: string) {
    const response = await this.userClient.confirmEmailCode(code);
    return response.data;
  }

  /** Send a fresh code to an unverified address of this account. */
  async resend_email_verification(email: string) {
    const response = await this.userClient.resendEmailCode(email);
    return response.data;
  }

  /** `session` comes from the caller's QueryClient (the service never reaches for one). */
  async password_change(data: ChangePasswordSchemaType, session?: AppSession) {

    let payload: Partial<ChangePasswordRequest>;

    if (!session?.data?.user?.has_usable_password) {
      payload = {
        new_password1: data.new_password,
        new_password2: data.new_password,
      };
    } else {
      payload = {
        current_password: data.current_password,
        new_password1: data.new_password,
        new_password2: data.new_password,
      };
    }

    const response = await this.userClient.passwordChange(payload as ChangePasswordRequest);
    return response.data;
  }

  async search(username: string) {
    const response = await this.userClient.searchUsers(username);
    return response.data;
  }
}

export const accounts = new AccountService();
