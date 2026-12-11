import React from "react";
import { Button } from "design/components/ui/button";
import { toast } from "design/components/ui/toast";
import { HugeiconsIcon } from "@hugeicons/react";
import { Copy01Icon, Download01Icon } from "@hugeicons/core-free-icons";
import { APP_NAME } from "@/config/constants";

/** The text file the Save button downloads. */
function codesFile(codes: string[], username?: string) {
  const lines = [
    `${APP_NAME} backup codes${username ? ` for @${username}` : ""}`,
    `Saved ${new Date().toLocaleString()}`,
    "",
    "Each code signs you in once when you can't use your authenticator app.",
    "Keep them somewhere safe. Creating new codes makes these stop working.",
    "",
    ...codes,
    "",
  ];
  return lines.join("\n");
}

/**
 * Backup (recovery) codes with Save (downloads a .txt) and Copy.
 * Shown right after two-factor is turned on, and when the user asks to see
 * or renew them.
 */
const BackupCodes = ({ codes, username }: { codes: string[]; username?: string }) => {
  const [saved, setSaved] = React.useState(false);

  const save = () => {
    const blob = new Blob([codesFile(codes, username)], { type: "text/plain" });
    const href = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = href;
    link.download = `${APP_NAME.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-backup-codes.txt`;
    link.click();
    URL.revokeObjectURL(href);
    setSaved(true);
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(codes.join("\n"));
      setSaved(true);
      toast.add({ type: "success", description: "Backup codes copied." });
    } catch {
      toast.add({ type: "error", description: "Couldn't copy. Use Save instead." });
    }
  };

  if (codes.length === 0) {
    return <p className="text-sm text-muted-foreground">No unused backup codes left. Create new ones.</p>;
  }

  return (
    <div className="flex flex-col gap-4">
      <ul className="grid grid-cols-2 gap-2 rounded-lg border p-4 font-mono text-sm tracking-wider">
        {codes.map((code) => (
          <li key={code} className="text-center select-all">
            {code}
          </li>
        ))}
      </ul>
      <div className="flex gap-2">
        <Button type="button" className="flex-1" onClick={save}>
          <HugeiconsIcon icon={Download01Icon} data-icon="inline-start" />
          Save
        </Button>
        <Button type="button" variant="outline" className="flex-1" onClick={copy}>
          <HugeiconsIcon icon={Copy01Icon} data-icon="inline-start" />
          Copy
        </Button>
      </div>
      <p className="text-xs text-muted-foreground">
        {saved
          ? "Saved. Keep them somewhere safe, away from your phone."
          : "Save these now. Each code works once if you lose access to your authenticator app."}
      </p>
    </div>
  );
};

export default BackupCodes;
