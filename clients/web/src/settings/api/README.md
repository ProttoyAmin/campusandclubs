# settings/api — versioned HTTP clients

```
settings/api/
  versions/
    registry.ts        API_VERSIONS (v1, v2), base URL per side, apiUrl()
    v1/endpoints.ts    every v1 path (was config.api.v1.*)
    v2/endpoints.ts    empty until the backend ships v2
  core/
    http-client.ts     createHttpClient(): the ONLY place axios.create runs
    envelope.ts        ApiResponse/ApiEnvelope types + unwrap helpers
  api.ts               api.<version>.<audience>, createServerApi(request), browserApi()
  auth-transport.ts    session+CSRF or JWT (VITE_AUTH_TRANSPORT)
  client.base.ts       BaseClient(endpoint, client = api.v1.user)
  client.auth.base.ts  BaseAuthClient(endpoint, client = api.v1.auth)
  v1/*.ts              deprecated shims (v1Client / v1PublicClient)
```

## Clients

| Client                 | Credentials                   | A 401 means…              |
| ---------------------- | ----------------------------- | ------------------------- |
| `api.v1.user`          | cookie + CSRF (or bearer)     | session lost → app event  |
| `api.v1.auth`          | same                          | expected answer, ignored  |
| `api.v1.anonymous`     | none                          | –                         |
| `api.v2.*`             | same three, against `/api/v2/` |                          |

Every instance gets, once: base URL → auth transport → failure reporting →
errors normalised to `AppError` (`error.status`, `error.response.data`).
Feature code never adds interceptors.

## Browser vs server

- Browser: one `api` per tab (`api` export / `browserApi()`).
- Server (SSR loaders): `runtime.api`, built per request by
  `createServerApi(request)`. It forwards only that visitor's `Cookie`,
  `Authorization` and `Accept-Language`. In a loader:
  `new ClubClient(api.v1.user)`.
- Module singletons (`clubClient`, …) used during SSR get a credential-less
  server API, same as before.

## Config

`config.api` (settings/app/config.ts) now reads from the registry:

```ts
config.api.endpoints.v1.clubs.base        // "clubs/"
config.api.url("v1", "accounts/csrf/")    // full URL for forms/links
config.api.baseUrl("v1", "server")        // base URL for a side
config.api.v1.*                           // deprecated alias, still works
```

## Response shapes — read this before unwrapping

axios wraps the body in `res.data`. The backend is **not** uniform yet:

- Views using `core.response.ApiResponse` return `{ success, message, data }`
  → payload is `res.data.data`. (e.g. chat messages, communications, some
  accounts/institutes/club membership endpoints)
- Plain DRF views return the serializer output → payload is `res.data`.
  (e.g. club detail/settings, chat list, paginated lists `{count, results}`)

Helpers (core/envelope.ts):

```ts
await data<T>(this.client.get(url))    // payload, enveloped OR bare (use in new code)
await payload<T>(this.client.get(url)) // payload, endpoint MUST be enveloped
await body<T>(this.client.get(url))    // the body as-is (envelope or bare)
unwrapBody(body)                       // same as data() for a body you hold
```

Existing feature clients keep their current return shapes (pages already
read them). When a backend view moves to `ApiResponse`, switch its client
method to `data()` and its callers to the payload.

## Moving a feature to v2

1. Add the app's paths to `versions/v2/endpoints.ts`.
2. In the feature client: `super(endpoints.v2.clubs.base, api.v2.user)`.
3. Change query keys only if v2's data means something different.
