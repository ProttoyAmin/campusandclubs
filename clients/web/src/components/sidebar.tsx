import { type MenuItemType, dynamicMenu, mainMenu, settingsShortcutMenu } from "@/config/menu";
import { ClubMenuAvatar } from "@/features/club/components/club/club-menu-avatar";
import { paths } from "@/settings/routes";
import React from "react";
import { Link } from "react-router-dom";
import NavTabs from "./nav-tabs";
import { Plus } from "lucide-react";
import { Button } from "design/components/ui/button";
import SidebarDropDown from "@/components/sidebar-dropdown";
import { useAffiliations, useMe } from "@/features/user/hooks/user.hooks";
import type { ClubDetail } from "@campus/api";
import type { ClubCreatePayload } from "@/features/club/types";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import ClubCreateForm from "@/features/club/forms/create-club-form";
import {
  useClubs,
  useDepartmentTemplates,
} from "@/features/club/hooks/club.hooks";
import { toast } from "design/components/ui/toast";
import { HugeiconsIcon } from "@hugeicons/react";
import { MenuTwoLineIcon } from "@hugeicons/core-free-icons";
import { APP_NAME } from "@/config/constants";

interface SideBarProps {
  main?: boolean;
  className?: string;
  menu?: (param: any) => MenuItemType[];
  menuParam?: any;
  /** Replace the history entry instead of pushing one (lists inside one page, e.g. a club's roles). */
  replace?: boolean;
}

const SideBar: React.FC<SideBarProps> = (props) => {
  const [isCreating, setIsCreating] = React.useState<boolean>(false);
  const { data: currentUser } = useMe();
  const { data: affiliations } = useAffiliations();
  const { data: templates, isPending: templatesIsPending } = useDepartmentTemplates();
  const { create } = useClubs();
  const clubs: Pick<ClubDetail, "id" | "slug" | "name">[] =
    // @ts-ignore
    // TODO: Fix the type later (priority:low)
    currentUser?.clubs || [];

  const handleClubCreate = async (data: ClubCreatePayload) => {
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
          description: error.response?.data?.detail,
        });
      },
    });
  };

  if (props.main) {
    return (
      <header
        className={`h-screen p-4 flex flex-col justify-between items-left ${props.className}`}
      >
        <Link to={paths.public.home} className="col-span-1">
          <span className="text-lg font-semibold">{APP_NAME.split(' ')}</span>
        </Link>
        <div className="flex flex-col gap-2">
          <NavTabs
            menu={mainMenu(currentUser?.username || "")}
            className="flex flex-row md:flex-col space-y-2 w-full self-start"
          />
          <ResponsiveDialog
            open={isCreating}
            showCloseButton={false}
            onOpenChange={setIsCreating}
            trigger={
              <Button
                variant="ghost"
                size="default"
                className={
                  "rounded-md font-medium transition-colors w-full text-muted-foreground border-transparent self-start"
                }
              >
                <Plus /> Start a club
              </Button>
            }
          >
            <ClubCreateForm
              onSubmit={handleClubCreate}
              affiliations={affiliations || []}
              templates={templates || []}
              isPending={create.isPending || templatesIsPending}
            />
          </ResponsiveDialog>
        </div>
        <div className="flex flex-col space-y-2">
          <h1 className="text-muted-foreground text-xs">Clubs</h1>
          {clubs &&
            clubs.map((club: any) => (
              <NavTabs
                key={club?.id}
                menu={dynamicMenu({
                  id: club?.id,
                  label: club.name,
                  path: paths.public.club.slug(club.slug),
                  icon: <ClubMenuAvatar name={club.name} src={club.avatar} />,
                })}
                className="flex flex-row md:flex-col space-y-2 w-full self-start"
              />
            ))}
        </div>
        <div className="">
          <SidebarDropDown
            menu={settingsShortcutMenu}
            trigger={
              <Button variant="ghost">
                <HugeiconsIcon icon={MenuTwoLineIcon} className="size-6" />
              </Button>
            }
          />
        </div>
      </header>
    );
  }

  return (
    <header className={`${props.className}`}>
      <NavTabs
        menu={props.menu ? props.menu(props.menuParam) : []}
        className="flex flex-col space-y-2 w-full self-start"
        replace={props.replace}
      />
    </header>
  );
};

export default SideBar;
