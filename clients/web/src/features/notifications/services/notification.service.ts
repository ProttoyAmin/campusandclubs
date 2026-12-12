import { notificationHttp } from "../http/notifications.http";
import type { NotificationFilters } from "../types";

/** Use cases the hooks call. Thin today; the place for rules that grow later. */
export class NotificationService {
    private http = notificationHttp;

    list(filters: NotificationFilters = {}, page = 1) { return this.http.list(filters, page); }
    followRequests(page = 1) { return this.http.followRequests(page); }
    counts() { return this.http.counts(); }
    read(id: string) { return this.http.markRead(id); }
    unread(id: string) { return this.http.markUnread(id); }
    readMany(ids: string[]) { return this.http.markManyRead(ids); }
    readAll() { return this.http.readAll(); }
    seenAll() { return this.http.seenAll(); }
    remove(id: string) { return this.http.remove(id); }
}

export const notifications = new NotificationService();
