/**
 * Browser entry for the new SSR pipeline (referenced by server/template.html).
 *
 * Order matters:
 *   1. hydrate the TanStack cache the server serialized,
 *   2. resolve lazy route modules for the current URL,
 *   3. create the router (it picks up React Router's own hydration data),
 *   4. hydrateRoot with the same provider tree as entry.server.tsx.
 */
import "./App.css";
import { StrictMode } from "react";
import { hydrateRoot } from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router-dom";
import { hydrate, type DehydratedState } from "@tanstack/react-query";
import { browserApi } from "@/settings/api/api";

// The browser keeps ONE QueryClient for the tab; everything else reaches it
// through useQueryClient() under <AppProviders>.
import { getBrowserQueryClient } from "./config/query-client";
import { extractDehydratedState } from "./config/dehydration";
import { AppProviders } from "./providers/app-providers";
import { ThemeProvider } from "./providers/theme-provider";
import { createAppRoutes, resolveInitialLazyRoutes } from "./router";
import { trackRouterHistory } from "./router/history";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";

async function boot() {
  const queryClient = getBrowserQueryClient();
  const state = extractDehydratedState();
  if (state) hydrate(queryClient, state as DehydratedState);
  document.getElementById("__RQ_STATE__")?.remove();

  const routes = createAppRoutes({ env: "browser", queryClient, api: browserApi() });
  await resolveInitialLazyRoutes(routes, window.location);
  const router = createBrowserRouter(routes);
  trackRouterHistory(router);

  hydrateRoot(
    document.getElementById("root")!,
    <AppProviders queryClient={queryClient}>
      <StrictMode>
        <ThemeProvider>
          {/* <ReactQueryDevtools initialIsOpen={false} position="top" buttonPosition="top-right" /> */}
          <RouterProvider router={router} />
        </ThemeProvider>
      </StrictMode>
    </AppProviders>,
  );
}

void boot();
