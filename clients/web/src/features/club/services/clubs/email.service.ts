import { clubEmailClient } from "../../http/email.http";
import type { ClubEmailListParams, ClubEmailPreviewPayload, ClubEmailSendPayload } from "../../types/email";

/** Emailing club members. */
export class ClubEmailService {
    private client = clubEmailClient;

    async list(slug: string, params?: ClubEmailListParams) {
        return (await this.client.list(slug, params)).data;
    }
    async detail(slug: string, emailId: string) {
        return (await this.client.detail(slug, emailId)).data.data;
    }
    async stats(slug: string) {
        return (await this.client.stats(slug)).data.data;
    }
    /** Queues the email; resolves with the stored email and the server's message. */
    async send(slug: string, payload: ClubEmailSendPayload) {
        const res = (await this.client.send(slug, payload)).data;
        return { email: res.data, message: res.message };
    }
    async preview(slug: string, payload: ClubEmailPreviewPayload, signal?: AbortSignal) {
        return (await this.client.preview(slug, payload, signal)).data.data;
    }
}

export const clubEmailService = new ClubEmailService();
