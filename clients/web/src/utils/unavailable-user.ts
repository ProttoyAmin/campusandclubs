/**
 * Disabled and deleted accounts.
 *
 * The API sends them as a placeholder: `is_unavailable: true`, name
 * "Unavailable account", and null id/username/avatar. Show the name, no
 * avatar image and no profile link.
 */
export const UNAVAILABLE_NAME = "Unavailable account";

type MaybeUser = {
  id?: string | null;
  username?: string | null;
  is_unavailable?: boolean;
} | null | undefined;

/** A user that can be linked to: has an id and a username. */
export type AvailableUser<T> = T & { id: string; username: string };

export function isUnavailable(user: MaybeUser): boolean {
  return !user || !!user.is_unavailable || !user.id || !user.username;
}

/** Type guard for lists: `users.filter(isAvailable)`. */
export function isAvailable<T extends MaybeUser>(user: T): user is AvailableUser<NonNullable<T>> {
  return !isUnavailable(user);
}

/** The name to show: @username, or "Unavailable account". */
export function userLabel(user: MaybeUser): string {
  return isUnavailable(user) ? UNAVAILABLE_NAME : (user!.username as string);
}

/** First letter for an avatar fallback ("?" for unavailable). */
export function userInitial(user: MaybeUser): string {
  return isUnavailable(user) ? "?" : (user!.username as string)[0]?.toUpperCase() ?? "?";
}

/** A UserMinimal you can link to, message or select. */
export type LinkableUser = AvailableUser<import("@campus/api").UserMinimal>;

/** Path segment for URLs keyed by username (post detail): "unavailable" when there's none. */
export const UNAVAILABLE_SLUG = "unavailable";

export function userSlug(user: MaybeUser): string {
  return isUnavailable(user) ? UNAVAILABLE_SLUG : (user!.username as string);
}
