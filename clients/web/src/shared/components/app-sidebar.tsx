import { dynamicMenu, mainMenu, settingsShortcutMenu } from "@/config/menu";
import { ClubMenuAvatar } from "@/features/club/components/club/club-menu-avatar";
import { paths } from "@/settings/routes";
import NavTabs from "@/components/nav-tabs";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenuButton,
  SidebarTrigger,
} from "design/components/ui/sidebar";
import ResponsiveDialog from "./responsive-dialog";
import ClubCreateForm from "@/features/club/forms/create-club-form";
import type { ClubCreatePayload } from "@/features/club/types";
import type { ClubDetail } from "@campus/api";
import {
  useClubs,
  useDepartmentTemplates,
} from "@/features/club/hooks/club.hooks";
import { useAffiliations, useMe } from "@/features/user/hooks/user.hooks";
import React from "react";
import { toast } from "design/components/ui/toast";
import SidebarDropDown from "@/components/sidebar-dropdown";
import { HugeiconsIcon } from "@hugeicons/react";
import { MenuTwoLineIcon, PlusIcon } from "@hugeicons/core-free-icons";
import { Button } from "design/components/ui/button";
import { useSidebar } from "design/components/ui/sidebar";
import type { Scope } from "validation/club";
import { Spinner } from "design/components/ui/spinner";
import { Skeleton } from "design/components/ui/skeleton";


// interface AppSideBarProps {
//     main?: boolean;
//     className?: string;
//     menu?: (param: any) => MenuItemType[];
//     menuParam?: any;
// }
export function AppSidebarLoadingSkeleton() {
  return (
    <Sidebar variant="sidebar" collapsible="icon" className="bg-background">
      <div className="flex flex-col gap-2 p-4 bg-background h-full">
        <Skeleton className="h-5 w-5" />
        <Skeleton className="h-5 w-5" />
        <Skeleton className="h-5 w-5" />
      </div>
    </Sidebar>
  );
}





export type ClubCreateRequestWritableExtended = ClubCreatePayload & {
  scope: Scope;
};

export function AppSidebar() {
  const [isCreating, setIsCreating] = React.useState<boolean>(false);
  const { data: currentUser, isPending } = useMe();
  const { data: affiliations } = useAffiliations();
  const { data: templates, isPending: templatesIsPending } =
    useDepartmentTemplates();
  const { create } = useClubs();
  const { state } = useSidebar();
  const clubs: Pick<ClubDetail, "id" | "slug" | "name">[] =
    // @ts-ignore
    // TODO: Fix the type later (priority:low)
    currentUser?.clubs || [];


  const handleClubCreate = async (data: ClubCreateRequestWritableExtended) => {
    console.log(data)
    await create.mutateAsync(data, {
      onSuccess: () => {
        toast.add({
          title: "Club created successfully",
          type: "success",
        });
        setIsCreating(false);
      },
      onError: (error) => {
        toast.add({
          title: "Failed to create club",
          type: "error",
          description: error?.message,
        });
      },
    });
  };

  if (isPending) {
    return <AppSidebarLoadingSkeleton />
  }

  return (
    <Sidebar variant="sidebar" collapsible="icon" className="bg-background">
      <SidebarHeader
        children={
          <>
            <div className="flex justify-end gap-2 text-muted-foreground">
              <SidebarTrigger />
            </div>
          </>
        }
        className="bg-background"
      />
      <SidebarContent className="bg-background">
        <SidebarGroup
          children={
            <>
              <div className="flex flex-col gap-2 truncate">
                <NavTabs
                  menu={mainMenu(currentUser?.username || "")}
                  className="flex flex-row md:flex-col gap-2"
                  showToolTip
                />
              </div>
            </>
          }
        />
        <SidebarGroup
          children={
            <>
              <ResponsiveDialog
                open={isCreating}
                showCloseButton={false}
                onOpenChange={setIsCreating}
                trigger={
                  <SidebarMenuButton tooltip={"Start a club"}>
                    <HugeiconsIcon icon={PlusIcon} />
                    <SidebarGroupLabel
                      children={
                        <span className="flex items-center gap-2">
                          Start a club
                        </span>
                      }
                    />
                  </SidebarMenuButton>
                }
              >
                <ClubCreateForm
                  onSubmit={handleClubCreate}
                  affiliations={affiliations || []}
                  templates={templates || []}
                  isPending={create.isPending || templatesIsPending}
                />
              </ResponsiveDialog>
            </>
          }
        />
        {/* <SidebarSeparator /> */}
        <SidebarGroup
          children={
            <div className="flex flex-col gap-2 truncate">
              <SidebarGroupLabel children={<span className="">Clubs</span>} />
              {clubs.length > 0 ? (
                clubs.map((club: any) => (
                  <NavTabs
                    key={club?.id}
                    menu={dynamicMenu({
                      id: club?.id,
                      label: club.name,
                      path: paths.public.club.slug(club.slug),
                      icon: <ClubMenuAvatar name={club.name} src={club.avatar} />,
                    })}
                    className=""
                    showToolTip
                  />
                ))
              ) : (
                <span className="text-muted-foreground text-xs text-center">
                  No clubs joined yet.
                </span>
              )}
            </div>
          }
        />
      </SidebarContent>
      <SidebarFooter
        className="bg-background"
        children={
          <div className="">
            <SidebarDropDown
              menu={settingsShortcutMenu}
              trigger={
                <Button
                  variant="ghost"
                  className={`${state === "collapsed" ? "px-0" : ""} rounded-full`}
                  size="icon-lg"
                >
                  <HugeiconsIcon icon={MenuTwoLineIcon} className="size-6" />
                </Button>
              }
            />
          </div>
        }
      />
    </Sidebar>
  );
}
