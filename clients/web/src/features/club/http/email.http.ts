import type { AxiosInstance } from "axios";
/**
 * Club emails (apps.communications): send to members, live preview, history.
 * Needs "Send emails"; the sender is the signed-in user. Admins see every
 * email the club sent, everyone else only their own.
 */
import { BaseClient, endpoints } from "@/settings/api";
import type { Paginated } from "../types/admin";
import type {
    ClubEmail,
    ClubEmailListParams,
    ClubEmailPreviewPayload,
    ClubEmailSendPayload,
    ClubEmailSummary,
    ClubEmailTotals,
    Envelope,
    RenderedClubEmail,
} from "../types/email";

export class ClubEmailClient extends BaseClient<unknown, unknown, unknown> {
    constructor(client?: AxiosInstance) {
    super(endpoints.v1.communications.base, client);
  }

    private club(slug: string) {
        return `${this.endpoint}clubs/${encodeURIComponent(slug)}/emails/`;
    }

    list(slug: string, params: ClubEmailListParams = {}) {
        return this.client.get<Paginated<ClubEmailSummary>>(this.club(slug), { params });
    }

    detail(slug: string, emailId: string) {
        return this.client.get<Envelope<ClubEmail>>(`${this.club(slug)}${encodeURIComponent(emailId)}/`);
    }

    stats(slug: string) {
        return this.client.get<Envelope<ClubEmailTotals>>(`${this.club(slug)}stats/`);
    }

    send(slug: string, payload: ClubEmailSendPayload) {
        return this.client.post<Envelope<ClubEmail>>(this.club(slug), payload);
    }

    preview(slug: string, payload: ClubEmailPreviewPayload, signal?: AbortSignal) {
        return this.client.post<Envelope<RenderedClubEmail>>(`${this.club(slug)}preview/`, payload, { signal });
    }
}

export const clubEmailClient = new ClubEmailClient();
