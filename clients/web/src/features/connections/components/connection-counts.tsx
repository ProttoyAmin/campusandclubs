import { useState, type ReactNode } from "react";
import { ConnectionsDialog } from "./connections-dialog";
import type { ConnectionKind } from "./connection-list";

type Props = {
  userId: string;
  username: string;
  followerCount: number;
  followingCount: number;
  /** false when the viewer may not see this profile's lists (private, not following) */
  canOpen?: boolean;
};

function CountItem({ onClick, children }: { onClick?: () => void; children: ReactNode }) {
  if (!onClick) return <span className="text-sm">{children}</span>;
  return (
    <button type="button" className="text-sm hover:underline cursor-pointer" onClick={onClick}>
      {children}
    </button>
  );
}

/** "12 followers · 3 following"; each opens the list. */
export function ConnectionCounts({ userId, username, followerCount, followingCount, canOpen = true }: Props) {
  const [open, setOpen] = useState<ConnectionKind | null>(null);
  const opener = (kind: ConnectionKind) => (canOpen ? () => setOpen(kind) : undefined);

  return (
    <>
      <CountItem onClick={opener("followers")}>
        <b>{followerCount}</b> {followerCount === 1 ? "follower" : "followers"}
      </CountItem>
      <CountItem onClick={opener("following")}>
        <b>{followingCount}</b> following
      </CountItem>
      {canOpen && <ConnectionsDialog userId={userId} username={username} open={open} onOpenChange={setOpen} />}
    </>
  );
}

export default ConnectionCounts;
