/**
 * The only place an axios instance is created.
 *
 * Every instance is set up once, in this order:
 *   1. base URL for its version and side (browser / server)
 *   2. credentials, by audience:
 *        user       -> auth transport; a 401 means "session lost"
 *        auth       -> auth transport; a 401 is an expected answer
 *        anonymous  -> no credentials at all
 *   3. failure reporting (server/connection errors -> app failure banner)
 *   4. errors normalised to `AppError` exactly once
 *
 * Feature clients never add interceptors to these instances.
 */
import axios, { type AxiosError, type AxiosInstance } from "axios";
import { AppError } from "@/settings/app/error";
import { reportAxiosFailure } from "@/shared/lib/app-failure";
import { authTransport } from "../auth-transport";
import { versionBaseUrl, type ApiSide, type ApiVersion } from "../versions/registry";

export type ApiAudience = "user" | "auth" | "anonymous";

export interface HttpClientOptions {
    version: ApiVersion;
    audience: ApiAudience;
    side: ApiSide;
    /**
     * Server only: headers taken from the incoming page request (Cookie,
     * Authorization, Accept-Language). Never set in the browser, where the
     * browser sends its own cookies.
     */
    forwardHeaders?: Record<string, string>;
}

/** Wrap anything thrown by axios as an AppError, once. */
export function toAppError(error: unknown): AppError {
    return error instanceof AppError ? error : new AppError(error as AxiosError);
}

export function createHttpClient({
    version,
    audience,
    side,
    forwardHeaders,
}: HttpClientOptions): AxiosInstance {
    const client = axios.create({
        baseURL: versionBaseUrl(version, side),
        headers: forwardHeaders,
    });

    if (side === "browser" && audience !== "anonymous") {
        authTransport.install(client, { notifyOnUnauthorized: audience === "user" });
    } else {
        // Server: credentials come only from forwardHeaders of THIS request.
        // Anonymous: never send cookies.
        client.defaults.withCredentials = false;
    }

    client.interceptors.response.use(undefined, (error: unknown) => {
        reportAxiosFailure(error);
        return Promise.reject(toAppError(error));
    });

    return client;
}
