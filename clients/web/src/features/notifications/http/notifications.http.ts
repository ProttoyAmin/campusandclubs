import type { AxiosInstance } from "axios";
import { BaseClient, data, endpoints } from "@/settings/api";
import type {
    Notification,
    NotificationCounts,
    NotificationFilters,
    NotificationPage,
} from "../types";

export type { Notification, NotificationPage } from "../types";

export type ReadResult = { updated: number; counts: NotificationCounts };

/**
 * /api/v1/notifications/. Every endpoint answers the {success, message, data}
 * envelope; each method returns the payload (`data()` unwraps both layers).
 */
export class NotificationHttp extends BaseClient<Notification, never, never> {
    constructor(client?: AxiosInstance) {
        super(endpoints.v1.notification.base, client);
    }

    list(filters: NotificationFilters = {}, page = 1) {
        const params: Record<string, unknown> = { page };
        if (filters.verb) params.verb = filters.verb;
        if (filters.unread !== undefined) params.unread = filters.unread;
        return data<NotificationPage>(this.client.get(this.endpoint, { params }));
    }

    followRequests(page = 1) {
        return data<NotificationPage>(this.client.get(`${this.endpoint}follow-requests/`, { params: { page } }));
    }

    counts() {
        return data<NotificationCounts>(this.client.get(`${this.endpoint}counts/`));
    }

    markRead(id: string) {
        return data<Notification>(this.client.post(`${this.endpoint}${id}/read/`));
    }

    markUnread(id: string) {
        return data<Notification>(this.client.post(`${this.endpoint}${id}/unread/`));
    }

    markManyRead(ids: string[]) {
        return data<ReadResult>(this.client.post(`${this.endpoint}read/`, { ids }));
    }

    readAll() {
        return data<ReadResult>(this.client.post(`${this.endpoint}read-all/`));
    }

    seenAll() {
        return data<ReadResult>(this.client.post(`${this.endpoint}seen-all/`));
    }

    remove(id: string) {
        return data<null>(this.client.delete(`${this.endpoint}${id}/`));
    }
}

export const notificationHttp = new NotificationHttp();
