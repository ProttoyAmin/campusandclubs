import type { ReactNode } from "react";
import type { UserMinimal } from "@campus/api";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import UserLink from "@/shared/components/user-link";
import { userInitial, userLabel } from "@/utils/unavailable-user";

type Props = {
  user: UserMinimal;
  /** e.g. "requested 2h ago" */
  meta?: ReactNode;
  /** buttons on the right */
  actions?: ReactNode;
};

/** Avatar, name and @username linking to the profile, with actions on the right. */
export function PersonRow({ user, meta, actions }: Props) {
  return (
    <li className="flex items-center justify-between gap-3 py-2">
      <UserLink user={user} className="flex items-center gap-3 min-w-0">
        <Avatar>
          <AvatarImage src={user.avatar ?? undefined} alt={userLabel(user)} />
          <AvatarFallback>{userInitial(user)}</AvatarFallback>
        </Avatar>
        <span className="flex flex-col min-w-0">
          <span className="font-medium truncate">{user.name || userLabel(user)}</span>
          {!user.is_unavailable && (
            <span className="text-xs text-muted-foreground truncate">
              @{user.username}
              {meta ? <> · {meta}</> : null}
            </span>
          )}
        </span>
      </UserLink>
      {actions && <div className="flex items-center gap-2 shrink-0">{actions}</div>}
    </li>
  );
}

export default PersonRow;
