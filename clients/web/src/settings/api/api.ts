/**
 * Versioned API clients.
 *
 *   api.v1.user        signed-in calls (a 401 means the session is gone)
 *   api.v1.auth        auth endpoints (a 401 is an expected answer)
 *   api.v1.anonymous   no credentials (public pages, crawlers)
 *   api.v2.*           same audiences against /api/v2/
 *
 * Browser: one `api` for the tab (`browserApi()` / the `api` export).
 * Server:  `createServerApi(request)` per page request. It forwards only that
 *          visitor's Cookie/Authorization/Accept-Language, so SSR loaders can
 *          load signed-in data without one visitor's credentials ever reaching
 *          another's request. It lives on the route runtime (`runtime.api`).
 *
 * Instances are created lazily the first time they are used.
 */
import type { AxiosInstance } from "axios";
import { createHttpClient, type ApiAudience } from "./core/http-client";
import { API_VERSIONS, currentSide, type ApiSide, type ApiVersion } from "./versions/registry";
import { endpoints } from "./versions";

export type VersionClients = Readonly<Record<ApiAudience, AxiosInstance>>;

export type Api = Readonly<Record<ApiVersion, VersionClients>> & {
    readonly side: ApiSide;
    readonly endpoints: typeof endpoints;
    /** @deprecated Use `api.v1.user`. */
    readonly v1Client: AxiosInstance;
    /** @deprecated Use `api.v1.auth`. */
    readonly v1PublicClient: AxiosInstance;
};

const AUDIENCES: ApiAudience[] = ["user", "auth", "anonymous"];
const FORWARDED_HEADERS = ["cookie", "authorization", "accept-language"] as const;

function buildApi(side: ApiSide, forwardHeaders?: Record<string, string>): Api {
    const cache = new Map<string, AxiosInstance>();
    const get = (version: ApiVersion, audience: ApiAudience) => {
        const key = `${version}:${audience}`;
        let client = cache.get(key);
        if (!client) {
            client = createHttpClient({
                version,
                audience,
                side,
                // Anonymous never carries the visitor's credentials.
                forwardHeaders: audience === "anonymous" ? undefined : forwardHeaders,
            });
            cache.set(key, client);
        }
        return client;
    };

    const versions = Object.fromEntries(
        (Object.keys(API_VERSIONS) as ApiVersion[]).map((version) => {
            const clients = {} as Record<ApiAudience, AxiosInstance>;
            for (const audience of AUDIENCES) {
                Object.defineProperty(clients, audience, {
                    enumerable: true,
                    get: () => get(version, audience),
                });
            }
            return [version, Object.freeze(clients)];
        }),
    ) as Record<ApiVersion, VersionClients>;

    return Object.freeze({
        ...versions,
        side,
        endpoints,
        get v1Client() {
            return get("v1", "user");
        },
        get v1PublicClient() {
            return get("v1", "auth");
        },
    });
}

/* --------------------------------- server --------------------------------- */

/** One API per incoming page request. Never cache or share the result. */
export function createServerApi(request?: Request): Api {
    const forward: Record<string, string> = {};
    for (const name of FORWARDED_HEADERS) {
        const value = request?.headers.get(name);
        if (value) forward[name] = value;
    }
    return buildApi("server", forward);
}

/* --------------------------------- browser -------------------------------- */

let browser: Api | undefined;

/** The tab's API. On the server this returns a credential-less API (no request to forward). */
export function browserApi(): Api {
    if (currentSide() === "server") return serverFallback();
    return (browser ??= buildApi("browser"));
}

let fallback: Api | undefined;
/**
 * Module-level code (feature client singletons) can run during SSR. With no
 * request in hand it gets an API that forwards nothing, i.e. anonymous calls,
 * which is what the old singletons did.
 */
function serverFallback(): Api {
    return (fallback ??= buildApi("server"));
}

/** Default API for code that is not given one (feature client singletons). */
export const api: Api = browserApi();
