/**
 * v1 endpoint paths, relative to `/api/v1/`. One object per backend app,
 * matching core/urls.py (`interactions` is mounted at `activities/`).
 * Feature-specific path lists may live in the feature (e.g. auth/api/endpoints.ts);
 * their base comes from here.
 */
export const v1Endpoints = {
    account: {
        base: "accounts/",
        login: "accounts/login/",
        register: "accounts/register/",
        logout: "accounts/logout/",
        csrf: "accounts/csrf/",
        tokenRefresh: "accounts/token/refresh/",
    },
    /** allauth headless browser API, used for the provider redirect fallback. */
    allauth: {
        base: "_allauth/browser/v1/",
        signup: "auth/signup/",
        providerRedirect: "_allauth/browser/v1/auth/provider/redirect",
    },
    clubs: {
        base: "clubs/",
        create: "clubs/create/",
        retrieve: "clubs/retrieve/",
    },
    posts: { base: "posts/" },
    events: {
        base: "events/",
        create: "events/create/",
        retrieve: "events/retrieve/",
    },
    institutes: {
        base: "institutes/",
        affiliations: "institutes/affiliations/",
    },
    connections: { base: "connections/" },
    interactions: { base: "activities/" },
    realtime: {
        base: "realtime/",
        chatList: "realtime/chats/",
        chatStart: "realtime/chats/start/",
    },
    notification: { base: "notifications/" },
    communications: { base: "communications/" },
    media: { base: "media/" },
} as const;

export type V1Endpoints = typeof v1Endpoints;
