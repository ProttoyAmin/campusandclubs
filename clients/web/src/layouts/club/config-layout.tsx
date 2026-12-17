import { type MenuItemType, clubConfigMenu } from "@/config/menu";
import { Outlet, useParams } from "react-router-dom";
import SideBar from "@/components/sidebar";
import { useClub } from "@/features/club/hooks/club.hooks";
import EmptyState from "@/shared/components/empty-state";
import { useIsMobile } from "design/hooks/use-mobile";
import { useLocation } from "react-router-dom";
import { paths } from "@/settings/routes";
import { isRouteActive } from "@/utils/route";
import React from "react";
import Menu from "@/shared/components/menu";
import { RestrictedAccess, useClubAccess } from "@/features/club/access";
import type { ClubConfigOutletContext } from "@/features/club/context/club-layout-context";

const ClubConfigLayout = () => {
  const isMobile = useIsMobile();
  const { slug = "" } = useParams();
  const location = useLocation();
  const { data: club, isPending } = useClub(slug);
  const basePath = paths.private.club.config(slug);
  const isRootPath = isRouteActive(basePath, location.pathname);
  const access = useClubAccess();

  // Only the sections this member can open show up in the menu and sidebar.
  const menu = React.useCallback(
    (menuSlug: string): MenuItemType[] =>
      clubConfigMenu(menuSlug).filter((item) =>
        access.canAccessPath(
          typeof item.link === "function" ? item.link(menuSlug) : item.link,
        ),
      ),
    [access],
  );

  if (isPending) {
    return null;
  }

  // Non-members (and a missing club) don't learn the area exists.
  if (!club || !access.canOpenConfig) {
    return (
      <EmptyState
        title="Not found"
        description="the page you are looking for doesn't exist"
      />
    );
  }

  // Config access, but not to this section: keep the menu, block the page.
  const content = access.canAccessPath(location.pathname) ? (
    <Outlet context={{ club } satisfies ClubConfigOutletContext} />
  ) : (
    <RestrictedAccess />
  );

  if (isMobile) {
    return (
      <section
        className={`flex flex-col md:flex-row gap-4 justify-around mx-auto p-4`}
      >
        {isRootPath ? (
          <div className="rounded-md border divide-y divide-border">
            <Menu items={menu(slug)} />
          </div>
        ) : (
          <main className="w-full bg-background overflow-x-hidden gap-0 overflow-y-auto min-h-[calc(100vh-7rem)] max-h-[calc(100vh-7rem)] scrollbar-none p-0">
            {content}
          </main>
        )}
      </section>
    );
  }

  return (
    <>
      {isRootPath ? (
        <React.Suspense
          fallback={
            <div className="size-8 rounded-full bg-muted animate-pulse"></div>
          }
        >
          <section
            className={`flex justify-center items-center h-full mx-auto p-4`}
          >
            <div className="rounded-md border divide-y divide-border w-full max-w-4xl h-fit cursor-pointer">
              <Menu items={menu(slug)} />
            </div>
          </section>
        </React.Suspense>
      ) : (
        <section
          className={`flex flex-col md:flex-row gap-4 justify-around mx-auto p-4`}
        >
          <div
            className={`relative min-w-fit max-w-1/5 xl:w-2/7 pr-4 lg:border-r`}
          >
            <SideBar
              menu={menu}
              menuParam={slug}
              className={`sticky top-4 left-0`}
            />
          </div>
          <main className="w-full bg-background overflow-x-hidden gap-0 overflow-y-auto min-h-[calc(100vh-8rem)] scrollbar-none p-0">
            {content}
          </main>
        </section>
      )}
    </>
  );
};

export default ClubConfigLayout;
