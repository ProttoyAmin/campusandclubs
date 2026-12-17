import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";

const ClubInfoPage = () => {
  const { club } = useClubConfigOutlet();

  return (
    <div>
      <div className="flex items-center gap-2">
        <pre>{JSON.stringify(club, null, 2)}</pre>
      </div>
    </div>
  );
};

export default ClubInfoPage;
