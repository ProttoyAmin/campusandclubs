import { clubConfigRequestsMenu } from "@/config/menu";
import { Outlet } from "react-router-dom";
import { useApplications } from "@/features/club/hooks/applications.hooks";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import NavTabs from "@/components/nav-tabs";

const ClubRequestsLayout = () => {
  const { club } = useClubConfigOutlet();
  const { data: applications } = useApplications(club?.id);

  if (!club) return null;

  return (
    <>
      <NavTabs
        menu={clubConfigRequestsMenu(club.slug)}
        className="flex flex-col space-y-2"
      />
      <Outlet context={{ applications }} />
    </>
  );
};

export default ClubRequestsLayout;
