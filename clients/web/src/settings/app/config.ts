import { PORT, VITE_PUBLIC_API_URL } from "./env";
import {
  API_VERSIONS,
  DEFAULT_API_VERSION,
  apiUrl,
  endpoints,
  versionBaseUrl,
} from "@/settings/api/versions";

import { ACCESS_TOKEN, REFRESH_TOKEN } from "./constants";

export const config = {
  app: {
    origin:
      typeof window !== "undefined"
        ? window.location.origin
        : (import.meta.env.VITE_APP_ORIGIN as string) ||
        "http://localhost:3000",
    name: "campusandclubs",
    description: "campusandclubs",
  },
  port: PORT,
  /**
   * API settings. Versions, base URLs and endpoint paths live in
   * settings/api/versions; this is the one place app code reads them from:
   *
   *   config.api.endpoints.v1.clubs.base      "clubs/"
   *   config.api.url("v1", "clubs/")          "/api/v1/clubs/" (browser, dev) or absolute
   *   config.api.baseUrl("v1", "server")      "https://api.../api/v1/"
   *
   * HTTP calls themselves go through `api.<version>.<audience>` from
   * "@/settings/api", never through URLs built here.
   */
  api: {
    origin: VITE_PUBLIC_API_URL,
    defaultVersion: DEFAULT_API_VERSION,
    versions: API_VERSIONS,
    endpoints,
    baseUrl: versionBaseUrl,
    url: apiUrl,
    /**
     * @deprecated Use `config.api.endpoints.v1` (paths) and
     * `config.api.baseUrl("v1", side)` (base URLs). Kept for older imports.
     */
    v1: {
      ...endpoints.v1,
      name: "v1",
      version: API_VERSIONS.v1.label,
      get baseUrl() {
        return versionBaseUrl("v1", "browser");
      },
      get serverBaseUrl() {
        return versionBaseUrl("v1", "server");
      },
    },
  },
  // Add more configuration options as needed
  cookie: {
    access: ACCESS_TOKEN,
    refresh: REFRESH_TOKEN,
  },
  theme: {
    default: "system",
    options: ["dark", "light", "system"],
    key: "theme",
  },
} as const;
