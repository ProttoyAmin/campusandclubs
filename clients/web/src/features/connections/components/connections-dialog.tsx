import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "design/components/ui/tabs";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { ConnectionList, type ConnectionKind } from "./connection-list";

type Props = {
  userId: string;
  username: string;
  open: ConnectionKind | null;
  onOpenChange: (open: ConnectionKind | null) => void;
};

/** Followers / Following in tabs, opened from the counts on a profile. */
export function ConnectionsDialog({
  userId,
  username,
  open,
  onOpenChange,
}: Props) {
  return (
    <ResponsiveDialog
      open={open !== null}
      onOpenChange={(o) => !o && onOpenChange(null)}
      title={`@${username}`}
      guardDirty={false}
      // bodyClassName="ma-h-20 overflow-hidden"
      contentClassName="border flex flex-col"
      size="md"
    >
      <Tabs
        value={open ?? "followers"}
        onValueChange={(v) => onOpenChange(v as ConnectionKind)}
        className="w-full overflow-y-auto"
      >
        <TabsList variant="line" className="w-full sticky inset-0 z-11 bg-background">
          <TabsTrigger value="followers">Followers</TabsTrigger>
          <TabsTrigger value="following">Following</TabsTrigger>
        </TabsList>
        <TabsContent value="followers" className="pt-3">
          <ConnectionList
            userId={userId}
            kind="followers"
            enabled={open === "followers"}
          />
        </TabsContent>
        <TabsContent value="following" className="pt-3">
          <ConnectionList
            userId={userId}
            kind="following"
            enabled={open === "following"}
          />
        </TabsContent>
      </Tabs>
    </ResponsiveDialog>
  );
}

export default ConnectionsDialog;
