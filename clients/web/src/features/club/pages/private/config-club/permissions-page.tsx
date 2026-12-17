import React from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "design/components/ui/table";
import { DRAFT_ROLE_ID, useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubInfo } from "@/features/club/hooks/club.hooks";
import { Button } from "design/components/ui/button";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  ArrowRight01Icon,
  Edit04Icon,
  ShieldUserIcon,
  UserRoundIcon,
} from "@hugeicons/core-free-icons";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "design/components/ui/tooltip";
import { Spinner } from "design/components/ui/spinner";
import { Badge } from "design/components/ui/badge";
import { useIsMobile } from "design/hooks/use-mobile";
import EmptyState from "@/shared/components/empty-state";
import { Input } from "design/components/ui/input";
import { useNavigate } from "react-router-dom";
import { paths } from "@/settings/routes";
import { useClubAccess } from "@/features/club/access";

const ClubPermissionsPage = () => {
  const navigate = useNavigate();
  const isMobile = useIsMobile();
  const { club } = useClubConfigOutlet();
  const { can } = useClubAccess();
  const { getRoles } = useClubInfo(club.slug);
  const roleData = getRoles(club.id, true);

  if (roleData.isLoading || roleData.isPending) {
    return (
      <div className="flex justify-center items-center h-full">
        <Spinner />
      </div>
    );
  }

  if (roleData?.data?.roles?.length === 0) {
    return (
      <div className="flex justify-center items-center h-full">
        <EmptyState
          title="No Roles"
          description="No roles created yet"
          icon={<HugeiconsIcon icon={ShieldUserIcon} />}
        />
      </div>
    );
  }

  // Opens the role layout on a draft; the role is created from its snackbar.
  const renderCreateRoleButton = () => (
    <Button
      variant="outline"
      className={"rounded-md"}
      onClick={() => navigate(paths.private.club.roleDetail(DRAFT_ROLE_ID, club.slug))}
    >
      Create Role
    </Button>
  );

  if (isMobile) {
    return (
      <>
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold mb-6">
            Roles - {roleData.data?.total_roles ?? 0}
          </h1>
          {/* <pre>{JSON.stringify(roleData.data, null, 3)}</pre> */}
          {renderCreateRoleButton()}
        </div>
        <div className="rounded-md border divide-y divide-border">
          {roleData.data?.roles?.toSorted((a, b) => (b.rank?.top ?? 0) - (a.rank?.top ?? 0)).map((role, index) => (
            <React.Suspense
              fallback={
                <div className="size-8 rounded-full bg-muted animate-pulse"></div>
              }
            >
              <div
                key={role.id}
                onClick={() => {
                  navigate(paths.private.club.roleDetail(role.id, club.slug));
                }}
                className={`w-full flex justify-between items-center p-4 ${index !== (roleData.data?.roles.length ?? 0) - 1 ? "border-border/50 border-b" : ""}`}
              >
                <div className="flex items-center gap-2.5">
                  <div
                    className="size-3.5 rounded-full"
                    style={{ backgroundColor: role.color }}
                  ></div>
                  <div className="">
                    <p className="font-semibold text-sm">{role.name}</p>
                    <p className="text-muted-foreground text-xs">
                      {role.user_count} members
                    </p>
                  </div>
                </div>
                <HugeiconsIcon icon={ArrowRight01Icon} className="size-5" />
              </div>
            </React.Suspense>
          ))}
        </div>
      </>
    );
  }

  return (
    <div className="space-y-6">
      <div className="p-2 flex gap-2">
        <Input type="text" placeholder="Search roles..." />
        {renderCreateRoleButton()}
      </div>
      <Table>
        <TableHeader>
          <TableHead>Roles</TableHead>
          <TableHead colSpan={2}>Members</TableHead>
        </TableHeader>
        <TableBody>
          {roleData.data?.roles?.toSorted((a, b) => (b.rank?.top ?? 0) - (a.rank?.top ?? 0)).map((role) => (
            <TableRow key={role.id}>
              <TableCell>
                <div className="flex items-center gap-2">
                  <Badge variant="outline">
                    <div
                      className="size-2 rounded-full"
                      style={{ backgroundColor: role.color }}
                    ></div>
                    {role.name}
                  </Badge>
                </div>
              </TableCell>
              <TableCell>
                <Tooltip>
                  <TooltipTrigger>
                    <Button
                      className="flex items-center gap-2 text-sm text-muted-foreground p-0 m-0"
                      size="icon-lg"
                      variant="ghost"
                      onClick={() => {
                        navigate(
                          paths.private.club.roleMembers(role.id, club.slug),
                        );
                      }}
                    >
                      <HugeiconsIcon icon={UserRoundIcon} className="size-5" />
                      {role.user_count}
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>
                    <p>View members</p>
                  </TooltipContent>
                </Tooltip>
              </TableCell>
              {can("roles.manage") && (
                <TableCell className="text-right">
                  <Tooltip>
                    <TooltipTrigger>
                      <Button
                        size="icon-lg"
                        className={"p-0 m-0"}
                        variant="ghost"
                        onClick={() => {
                          navigate(
                            paths.private.club.roleDetail(role.id, club.slug),
                          );
                        }}
                      >
                        <HugeiconsIcon icon={Edit04Icon} />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Manage Role</p>
                    </TooltipContent>
                  </Tooltip>
                </TableCell>
              )}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
};

export default ClubPermissionsPage;
