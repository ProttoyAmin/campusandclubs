/**
 * Every API version the web app can talk to, and where it lives.
 *
 * Adding v3 = one entry here + a `v3/endpoints.ts`. A feature moves to a new
 * version by switching the client it is built on (see settings/api/api.ts).
 */
import { VITE_PUBLIC_API_URL } from "@/settings/app/env";

export const API_VERSIONS = {
    v1: { prefix: "/api/v1/", label: "1.0.0" },
    v2: { prefix: "/api/v2/", label: "2.0.0" },
} as const;

export type ApiVersion = keyof typeof API_VERSIONS;

/** The version every client uses unless a feature asks for another. */
export const DEFAULT_API_VERSION: ApiVersion = "v1";

/** Where a request is sent from. */
export type ApiSide = "browser" | "server";

const isDev = Boolean(import.meta.env.DEV);

/**
 * The API origin for one side.
 * - Browser, dev: "" so requests go through Vite's `/api` proxy (same origin,
 *   so cookies and CSRF just work).
 * - Browser, prod and server (always): the real API URL. The server has no
 *   page origin to be relative to.
 */
export function apiOrigin(side: ApiSide): string {
    if (side === "browser" && isDev) return "";
    return (VITE_PUBLIC_API_URL ?? "").replace(/\/$/, "");
}

/** Base URL of one version, e.g. "/api/v1/" or "https://api.example.com/api/v1/". */
export function versionBaseUrl(version: ApiVersion, side: ApiSide): string {
    return `${apiOrigin(side)}${API_VERSIONS[version].prefix}`;
}

/** The side this code is running on. */
export const currentSide = (): ApiSide => (typeof window === "undefined" ? "server" : "browser");

/** Absolute (or proxy-relative in dev) URL of a path in a version, for forms and links. */
export function apiUrl(version: ApiVersion, path: string, side: ApiSide = currentSide()): string {
    return `${versionBaseUrl(version, side)}${path.replace(/^\//, "")}`;
}
