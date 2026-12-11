import React from "react";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import NavigateButtons from "@/shared/components/navigate-buttons";
import { useMeSessions } from "@/features/user/hooks/user.hooks";
import { useRevokeOtherSessionsMutation, useRevokeSessionMutation } from "@/features/user/mutations";
import { useLogoutMutation } from "@/features/auth/mutations";
import { findCurrentSession } from "@/features/user/services/utils";
import { errorMessage } from "@/features/auth/components/otp/otp-verification";
import { toast } from "design/components/ui/toast";
import { Spinner } from "design/components/ui/spinner";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "design/components/ui/alert-dialog";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  Cancel01Icon,
  ComputerIcon,
  ComputerPhoneSyncIcon,
  SmartPhone01Icon,
} from "@hugeicons/core-free-icons";
import { Link, useNavigate } from "react-router-dom";
import { routes } from "@/settings/routes";
import { Button } from "design/components/ui/button";
import { getTimeAgo } from "@/utils/format-date";
import { Skeleton } from "design/components/ui/skeleton";

export const SessionsPageSkeleton = () => {
  return (
    <div className="flex flex-col gap-10">
      <div className="flex flex-col gap-2.5">
        <Skeleton className="p-3 w-40" />
        <Skeleton className="p-3" />
      </div>
      <div className="flex flex-col gap-2.5">
        <Skeleton className="p-3 w-20" />
        <Skeleton className="p-10" />
      </div>
      <div className="flex flex-col gap-2.5">
        <Skeleton className="p-3 w-20" />
        <Skeleton className="p-3" />
        <Skeleton className="p-4 w-25" />
      </div>
    </div>
  );
};

const SessionsPage = () => {
  const pageHeader = usePageHeader();
  const { data: sessions, isLoading } = useMeSessions();
  const currentSession = sessions ? findCurrentSession(sessions) : undefined;
  const revokeSession = useRevokeSessionMutation();
  const revokeOthers = useRevokeOtherSessionsMutation();
  const logout = useLogoutMutation();
  const navigate = useNavigate();
  const [confirm, setConfirm] = React.useState<"others" | "everywhere" | null>(null);
  const otherSessions = (sessions?.data ?? []).filter((s) => s?.id !== currentSession?.id);

  const onError = (title: string) => (error: unknown) =>
    toast.add({ title, description: errorMessage(error as Error) ?? undefined, type: "error" });

  const handleRevoke = (id: number) =>
    revokeSession.mutate(id, {
      onSuccess: () => toast.add({ title: "Session signed out", type: "success" }),
      onError: onError("Couldn't sign out that session"),
    });

  const handleConfirm = () => {
    const mode = confirm;
    setConfirm(null);
    revokeOthers.mutate(undefined, {
      onSuccess: () => {
        if (mode === "everywhere") {
          // Then end this session too.
          logout.mutate(undefined, {
            onSettled: () => navigate(routes.auth.public.sign_in, { replace: true }),
          });
          return;
        }
        toast.add({ title: "Signed out of all other sessions", type: "success" });
      },
      onError: onError("Couldn't sign out the other sessions"),
    });
  };

  React.useEffect(() => {
    const id = pageHeader.push(
      <div className="flex items-center gap-4">
        <NavigateButtons hideForward />
        <h1 className="text-lg font-semibold">Sessions</h1>
      </div>,
    );

    return () => {
      pageHeader.pop(id);
    };
  }, [pageHeader.push, pageHeader.pop]);

  if (isLoading) {
    return <SessionsPageSkeleton />;
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="space-y-1 mb-4">
        <h2 className="text-lg font-semibold">Active sessions</h2>
        <p className="text-sm text-muted-foreground">
          These are the active sessions across all your devices. If you notice
          any unusual activity, you can sign out of that session.
        </p>
      </div>
      {/* <pre>{JSON.stringify(sessions, null, 2)}</pre> */}
      <div className="flex flex-col gap-3">
        {currentSession && (
          <div className="">
            <h1 className="text-md text-muted-foreground">Current session</h1>
            <div className="flex items-center gap-4 p-4">
              <div className="flex items-center gap-2">
                {currentSession.kind === "web" ? (
                  <div className="p-3 border">
                    <HugeiconsIcon icon={ComputerIcon} />
                  </div>
                ) : (
                  <div className="p-3 border">
                    <HugeiconsIcon icon={SmartPhone01Icon} />
                  </div>
                )}
                <div>
                  <div className="text-md font-semibold flex gap-2.5">
                    {currentSession.os}{" "}
                    <span className="text-muted-foreground">•</span>{" "}
                    <span className="text-muted-foreground">
                      {currentSession.browser}
                    </span>
                  </div>
                  <div className="text-sm text-muted-foreground">
                    {currentSession.ip_address || "Unknown network"}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
        <ul className="space-y-4">
          <h1 className="text-md text-muted-foreground">Other sessions</h1>
          {otherSessions.length > 0 ? (
            otherSessions
              .map((session) => (
                <li key={session.id} className="">
                  <div className="flex w-full justify-between items-center">
                    <div className="flex items-center gap-4 p-4">
                      <div className="flex items-center gap-2">
                        {session.kind === "web" ? (
                          <div className="py-4 px-3 border">
                            <HugeiconsIcon icon={ComputerIcon} />
                          </div>
                        ) : (
                          <div className="p-3 border">
                            <HugeiconsIcon icon={SmartPhone01Icon} />
                          </div>
                        )}
                        <div>
                          <div className="font-semibold flex gap-2.5">
                            {session.os}{" "}
                            <span className="text-md text-muted-foreground">
                              •
                            </span>{" "}
                            <span className="text-md text-muted-foreground">
                              {session.browser}
                            </span>
                          </div>
                          <div className="text-sm text-muted-foreground">
                            {session.ip_address || "Unknown network"}
                          </div>
                          <div className="text-sm text-muted-foreground">
                            Last seen {getTimeAgo(session.last_seen_at)} ago
                          </div>
                        </div>
                      </div>
                    </div>
                    <Button
                      size="icon-lg"
                      variant="ghost"
                      aria-label="Sign out this session"
                      disabled={revokeSession.isPending && revokeSession.variables === session.id}
                      onClick={() => handleRevoke(session.id)}
                    >
                      {revokeSession.isPending && revokeSession.variables === session.id ? (
                        <Spinner />
                      ) : (
                        <HugeiconsIcon icon={Cancel01Icon} className="size-5" />
                      )}
                    </Button>
                  </div>
                </li>
              ))
          ) : (
            <li className="text-sm text-muted-foreground">No other active sessions.</li>
          )}
        </ul>
      </div>
      <div className="p-4 text-muted-foreground flex gap-5 items-center">
        <div className="p-3 border">
          <HugeiconsIcon icon={ComputerPhoneSyncIcon} className="" />
        </div>
        <div>
          <p>Some older sessions may not be shown here.</p>
          <p>
            To log them out, please{" "}
            <Link
              to={routes.settings.account.password}
              className="text-blue-400"
            >
              change password
            </Link>
          </p>
        </div>
      </div>
      <div className="p-4 flex flex-col gap-2.5 items-start">
        <div>
          <h1>Sign out of other sessions</h1>
          <p className="text-muted-foreground">
            Every other device is signed out. You stay signed in here.
          </p>
        </div>
        <Button
          variant="outline"
          disabled={otherSessions.length === 0 || revokeOthers.isPending}
          onClick={() => setConfirm("others")}
        >
          {revokeOthers.isPending && confirm === null && <Spinner />}
          Sign out other sessions
        </Button>
      </div>
      <div className="p-4 flex flex-col gap-2.5 items-start">
        <div>
          <h1>Log out of all known sessions.</h1>
          <p className="text-muted-foreground">
            You'll have to log back in on every device, including this one.
          </p>
        </div>
        <Button
          variant="destructive"
          disabled={revokeOthers.isPending || logout.isPending}
          onClick={() => setConfirm("everywhere")}
        >
          Log out all sessions
        </Button>
      </div>
      <AlertDialog open={confirm !== null} onOpenChange={(open) => !open && setConfirm(null)}>
        <AlertDialogContent size="sm" className="bg-background">
          <AlertDialogHeader>
            <AlertDialogTitle>
              {confirm === "everywhere" ? "Log out everywhere?" : "Sign out other sessions?"}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {confirm === "everywhere"
                ? "Every device, including this one, will be signed out."
                : "Every other device will be signed out. This one stays signed in."}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel variant="ghost">Cancel</AlertDialogCancel>
            <AlertDialogAction variant="destructive" onClick={handleConfirm}>
              {confirm === "everywhere" ? "Log out all" : "Sign out others"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default SessionsPage;
