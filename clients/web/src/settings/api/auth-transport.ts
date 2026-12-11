/**
 * How API requests prove who the user is.
 *
 * The web app uses Django sessions today: an httpOnly session cookie plus a
 * CSRF token header on unsafe requests. The mobile app (and maybe the web app
 * later) will use JWTs. Everything that differs between the two lives here, so
 * switching is one setting (`VITE_AUTH_TRANSPORT`), not a rewrite:
 *
 *   session -> cookies + CSRF; a 401 means the session is gone (no refresh).
 *   jwt     -> `Authorization: Bearer`, tokens kept in memory, one shared
 *              refresh on 401, then the request is retried once.
 *
 * Feature code never touches cookies or tokens. Auth flows hand every auth
 * response to `authTransport.onAuthenticated()` and call `clear()` on sign out.
 */
import axios, {
    type AxiosError,
    type AxiosInstance,
    type InternalAxiosRequestConfig,
} from "axios";
import { apiUrl } from "./versions/registry";
import { v1Endpoints } from "./versions/v1/endpoints";

export type AuthTransportKind = "session" | "jwt";

/** Fired (browser only) when an authenticated request comes back 401. */
export const AUTH_UNAUTHENTICATED_EVENT = "campusandclubs:auth-unauthenticated";

export type InstallOptions = {
    /** Public clients call anonymous endpoints, where a 401 means nothing. */
    notifyOnUnauthorized?: boolean;
};

export interface AuthTransport {
    readonly kind: AuthTransportKind;
    /** Add this transport's request/response interceptors to an axios client. */
    install(client: AxiosInstance, options?: InstallOptions): void;
    /** Give the transport an auth response body (JWT reads tokens from it). */
    onAuthenticated(payload: unknown): void;
    /** Forget local credentials. */
    clear(): void;
}

const isBrowser = typeof window !== "undefined";
const UNSAFE_METHODS = new Set(["post", "put", "patch", "delete"]);

function notifyUnauthenticated() {
    if (isBrowser) window.dispatchEvent(new Event(AUTH_UNAUTHENTICATED_EVENT));
}

/* --------------------------------- session -------------------------------- */

class SessionTransport implements AuthTransport {
    readonly kind = "session" as const;
    private csrfBootstrap: Promise<void> | null = null;

    install(client: AxiosInstance, { notifyOnUnauthorized = true }: InstallOptions = {}) {
        client.defaults.withCredentials = true;
        client.defaults.xsrfCookieName = "csrftoken";
        client.defaults.xsrfHeaderName = "X-CSRFToken";

        client.interceptors.request.use(async (req) => {
            if (UNSAFE_METHODS.has((req.method ?? "get").toLowerCase())) {
                await this.ensureCsrfCookie();
            }
            return req;
        });

        client.interceptors.response.use(undefined, (error: AxiosError) => {
            // Sessions cannot be refreshed: a 401 means the server dropped it
            // (signed out elsewhere, revoked, expired). Tell the app once.
            if (notifyOnUnauthorized && error.response?.status === 401) notifyUnauthenticated();
            return Promise.reject(error);
        });
    }

    onAuthenticated() {
        // The server already rotated the session cookie; nothing to store.
    }

    clear() {
        // The session cookie is httpOnly and cleared by the logout response.
    }

    private hasCsrfCookie(): boolean {
        if (!isBrowser) return true; // SSR only makes anonymous GETs
        return document.cookie.split("; ").some((c) => c.startsWith("csrftoken="));
    }

    private ensureCsrfCookie(): Promise<void> {
        if (this.hasCsrfCookie()) return Promise.resolve();
        this.csrfBootstrap ??= axios
            .get(apiUrl("v1", v1Endpoints.account.csrf, "browser"), { withCredentials: true })
            .then(() => undefined)
            .finally(() => {
                this.csrfBootstrap = null;
            });
        return this.csrfBootstrap;
    }
}

/* ----------------------------------- jwt ---------------------------------- */

type Tokens = { access: string; refresh?: string };

/**
 * Ready for when the API issues tokens. Tokens stay in memory only (never
 * localStorage, where any injected script could read them). A page reload
 * starts anonymous until `refresh()` succeeds; for the web app the refresh
 * token should then be an httpOnly cookie set by the server.
 */
class JwtTransport implements AuthTransport {
    readonly kind = "jwt" as const;
    private tokens: Tokens | null = null;
    private refreshing: Promise<boolean> | null = null;

    constructor(private readonly refreshUrl: string) {}

    install(client: AxiosInstance, { notifyOnUnauthorized = true }: InstallOptions = {}) {
        client.interceptors.request.use((req) => {
            if (this.tokens?.access) req.headers.set("Authorization", `Bearer ${this.tokens.access}`);
            return req;
        });

        client.interceptors.response.use(undefined, async (error: AxiosError) => {
            const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;
            if (error.response?.status !== 401 || !original || original._retry) {
                return Promise.reject(error);
            }
            original._retry = true;
            if (await this.refresh()) return client(original);
            this.clear();
            if (notifyOnUnauthorized) notifyUnauthenticated();
            return Promise.reject(error);
        });
    }

    onAuthenticated(payload: unknown) {
        const data = (payload as { data?: { access?: string; refresh?: string } } | undefined)?.data;
        if (data?.access) this.tokens = { access: data.access, refresh: data.refresh };
    }

    clear() {
        this.tokens = null;
    }

    /** One refresh at a time; every 401 waiting on it shares the result. */
    private refresh(): Promise<boolean> {
        this.refreshing ??= axios
            .post(this.refreshUrl, this.tokens?.refresh ? { refresh: this.tokens.refresh } : {}, {
                withCredentials: true,
            })
            .then((res) => {
                this.onAuthenticated({ data: res.data?.data ?? res.data });
                return Boolean(this.tokens?.access);
            })
            .catch(() => false)
            .finally(() => {
                this.refreshing = null;
            });
        return this.refreshing;
    }
}

/* --------------------------------- choose --------------------------------- */

const kind: AuthTransportKind =
    (import.meta.env.VITE_AUTH_TRANSPORT as AuthTransportKind | undefined) === "jwt" ? "jwt" : "session";

export const authTransport: AuthTransport =
    kind === "jwt"
        ? new JwtTransport(apiUrl("v1", v1Endpoints.account.tokenRefresh, "browser"))
        : new SessionTransport();
