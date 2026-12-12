import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { paths } from "@/settings/routes";
import { isUnavailable, UNAVAILABLE_NAME } from "@/utils/unavailable-user";

type LinkUser = { username?: string | null; is_unavailable?: boolean; id?: string | null } | null | undefined;

/**
 * A link to someone's profile. A disabled or deleted account isn't a link:
 * it renders as plain "Unavailable account" (or `children`).
 */
export function UserLink({ user, className, children }: { user: LinkUser; className?: string; children?: ReactNode }) {
  if (isUnavailable(user)) {
    return <span className={className}>{children ?? UNAVAILABLE_NAME}</span>;
  }
  return (
    <Link to={paths.private.user.profile(user!.username!)} className={className}>
      {children ?? user!.username}
    </Link>
  );
}

export default UserLink;
