import { clubProfileMenu } from "@/config/menu";
import React from "react";
import { useClubOutlet } from "../../context/club-layout-context";
import { Outlet, useParams } from "react-router-dom";
import EmptyState from "@/shared/components/empty-state";
import { HugeiconsIcon } from "@hugeicons/react";
import { FileEmpty02Icon, LockKeyholeIcon } from "@hugeicons/core-free-icons";
import defaultBanner from "@/assets/4578-dragon-ball-z.png";
import BottomBar from "@/components/bottom-bar";
import NavTabs from "@/components/nav-tabs";
import { Skeleton } from "design/components/ui/skeleton";
import Create from "@/components/create";

/** The banner, the tabs and a few rows while the club loads. */
function ClubPageSkeleton() {
  return (
    <div className="w-full max-w-3xl mx-auto" aria-busy="true">
      <Skeleton className="h-48 md:h-64 w-full rounded-none" />
      <div className="flex gap-2 p-2">
        {Array.from({ length: 3 }, (_, i) => (
          <Skeleton key={i} className="h-8 flex-1" />
        ))}
      </div>
      <div className="flex flex-col gap-3 p-4">
        {Array.from({ length: 3 }, (_, i) => (
          <Skeleton key={i} className="h-24 w-full" />
        ))}
      </div>
    </div>
  );
}

function ClubNotFound() {
  return (
    <EmptyState
      title="Club not found"
      description="The club you are looking for does not exist or has been removed."
      icon={<HugeiconsIcon icon={FileEmpty02Icon} />}
    />
  );
}

function ClubPrivate() {
  return (
    <EmptyState
      title="This club is private"
      description="You need to be a member to view its content."
      icon={<HugeiconsIcon icon={LockKeyholeIcon} className="size-10 text-muted-foreground" />}
    />
  );
}

const ClubPage: React.FC = () => {
  const outlet = useClubOutlet();
  const { club, isLoading, clubError } = outlet;
  const { slug } = useParams();

  if (isLoading) return <ClubPageSkeleton />;
  if (clubError?.status === 403) return <ClubPrivate />;
  if (!club) return <ClubNotFound />;
  if (club.privacy === "private" && !club.is_member) return <ClubPrivate />;

  return (
    <div className="w-full relative max-w-3xl mx-auto flex">
      {/* <div className='w-1/5'>
        <NavTabs
          menu={clubProfileMenu(slug ?? club.slug ?? "")}
          className="flex flex-row md:flex-col gap-2"
        />
      </div> */}
      {/* <pre>{JSON.stringify(club, null, 3)}</pre> */}
      <div className="">
        <div className="bg-background/90 backdrop-blur p-0">

          <div className="relative h-48 md:h-64">
            {club?.banner ? (
              <img src={club.banner} alt={club?.name} className="w-full h-full object-cover" />
            ) : (
              <img src={defaultBanner} alt={`${club?.name} banner`} className="w-full h-full object-cover" />
            )}
            <div className="absolute bottom-0 left-0 right-0 h-32 bg-linear-to-t from-background to-transparent" />
          </div>
          <NavTabs
            menu={clubProfileMenu(slug ?? club.slug ?? "")}
            className="flex justify-start w-full"
            itemsClassName="justify-center flex-1"
            variant="tab"
          />
        </div>
        <div className="p-0">
          <Outlet context={outlet} />
        </div>
      </div>
      <div className="fixed bottom-14 right-5 md:right-20 bg-background rounded-md border shadow-md">
        <Create />
      </div>
      <div className="md:hidden fixed bottom-0 w-full z-50 h-10 bg-background">
        <BottomBar />
      </div>
    </div>
  );
};

export default ClubPage;