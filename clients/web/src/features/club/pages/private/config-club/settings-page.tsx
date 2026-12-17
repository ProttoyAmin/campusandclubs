import { clubConfigSettingsMenu } from "@/config/menu";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubAccess } from "@/features/club/access";
import Menu from "@/shared/components/menu";

/** /config/settings/: the list of settings pages this member can open. */
const ClubSettingsPage = () => {
  const { club } = useClubConfigOutlet();
  const access = useClubAccess();
  const slug = club.slug || "";

  const items = clubConfigSettingsMenu(slug).filter((item) =>
    access.canAccessPath(typeof item.link === "function" ? item.link(slug) : item.link),
  );

  return (
    <div className="flex w-full justify-center">
      <Menu items={items} />
    </div>
  );
};

export default ClubSettingsPage;
