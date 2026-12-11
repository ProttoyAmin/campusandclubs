import type { Location } from "react-router-dom";
import { paths } from "@/settings/routes";

/**
 * Where to send the user after they sign in.
 *
 * Only same-app paths are allowed: anything absolute (`https://evil.com`),
 * protocol-relative (`//evil.com`) or back into /auth/ falls back to home.
 * This stops a crafted link from using the sign-in page as an open redirect.
 */
export function safeRedirect(target?: string | null): string {
  if (!target) return paths.public.home;
  if (!target.startsWith("/") || target.startsWith("//") || target.startsWith("/\\")) {
    return paths.public.home;
  }
  if (target.startsWith("/auth/")) return paths.public.home;
  return target;
}

/** The page the guard sent the visitor away from, as a path. */
export function fromLocation(state: unknown): string | undefined {
  const from = (state as { from?: Partial<Location> | string } | null)?.from;
  if (!from) return undefined;
  if (typeof from === "string") return from;
  return `${from.pathname ?? ""}${from.search ?? ""}${from.hash ?? ""}` || undefined;
}
