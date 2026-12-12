import { useState } from "react";
import type { UserMinimal } from "@campus/api";
import { useDebouncedValue } from "@/shared/hooks/use-debounced";
import { useFollowers, useFollowing } from "../hooks/connections.hooks";
import { useMeId } from "../hooks/use-me-id";
import { PeopleList } from "./people-list";
import { PeopleSearch } from "./people-search";
import { PersonRow } from "./person-row";
import { PersonFollowAction } from "./person-actions";
import { RemoveFollowerButton } from "./remove-follower-button";

export type ConnectionKind = "followers" | "following";

type Props = { userId: string; kind: ConnectionKind; enabled?: boolean };

const empty: Record<ConnectionKind, string> = {
  followers: "No followers yet",
  following: "Not following anyone yet",
};

/** Someone's followers or following, searchable. On your own followers you can remove people. */
export function ConnectionList({ userId, kind, enabled = true }: Props) {
  const [search, setSearch] = useState("");
  const q = useDebouncedValue(search.trim(), 300);
  const followers = useFollowers(userId, q, enabled && kind === "followers");
  const following = useFollowing(userId, q, enabled && kind === "following");
  const list = kind === "followers" ? followers : following;
  const isMine = useMeId() === userId;

  const actions = (user: UserMinimal) =>
    isMine && kind === "followers" && user.id && user.username
      ? <RemoveFollowerButton userId={user.id} username={user.username} />
      : <PersonFollowAction user={user} />;

  return (
    <div className="flex flex-col">
      <PeopleSearch value={search} onChange={setSearch} />
      <PeopleList<UserMinimal>
        {...list}
        emptyTitle={q ? "Nobody matches" : empty[kind]}
        keyOf={(u) => u.id ?? u.name ?? ""}
        renderItem={(u) => <PersonRow user={u} actions={actions(u)} />}
      />
    </div>
  );
}

export default ConnectionList;
