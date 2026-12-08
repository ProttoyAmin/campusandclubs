import { PORT, VITE_PUBLIC_API_URL } from "./env";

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
  api: {
    v1: {
      name: "v1",
      raw: import.meta.env.DEV ? "" : VITE_PUBLIC_API_URL,
      suffix: "/api/v1/",
      baseUrl: (import.meta.env.DEV ? "" : VITE_PUBLIC_API_URL) + "/api/v1/",
      /**
       * For requests made on the server (SSR loaders). In dev the browser goes
       * through Vite's /api proxy, but the server has no page origin, so it
       * always calls the API directly. Only the axios clients use this.
       */
      serverBaseUrl: VITE_PUBLIC_API_URL + "/api/v1/",
      version: "1.0.0",
      account: {
        base: `accounts/`,
        login: `accounts/login/`,
        register: `accounts/register/`,
        logout: `accounts/logout/`,
      },
      allauth: {
        base: `_allauth/browser/v1/`,
        signup: `auth/signup/`,
      },
      clubs: {
        base: `clubs/`,
        create: `clubs/create/`,
        retrieve: `clubs/retrieve/`,
      },
      posts: {
        base: "posts/",
      },
      events: {
        base: `events/`,
        create: `events/create/`,
        retrieve: `events/retrieve/`,
      },
      institutes: {
        base: `institutes/`,
        affiliations: `institutes/affiliations/`,
      },
      connections: {
        base: `connections/`,
      },
      interactions: {
        base: `activities/`,
      },
      realtime: {
        base: "realtime/",
        chatList: "realtime/chats/",
        chatStart: "realtime/chats/start/",
      },
      notification: {
        base: "notifications/",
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
