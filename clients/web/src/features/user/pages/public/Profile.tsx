import { userProfileMenu } from "@/config/menu";
import type { UserProfile } from "@campus/api";
import type { PrivateUserResponse } from "../../api/user.client";
import { PrivateProfileHeader } from "../../components/profile/private-profie";
import {
  PublicProfileHeader,
  PublicProfileSkeleton,
} from "../../components/profile/public-profile";
import { useUserOutlet } from "../../context/user-layout-context";
import { Outlet } from "react-router-dom";
import NavTabs from "@/components/nav-tabs";
import type { AppSession } from "@/features/auth/services/authentication";
import BottomBar from "@/components/bottom-bar";
import NotFound from "@/shared/pages/not-found";

export type ProfileOutletContext = {
  user: UserProfile | PrivateUserResponse;
  currentUser: AppSession;
  isLoading: boolean;
};

function isPrivateUser(
  data: UserProfile | PrivateUserResponse,
): data is PrivateUserResponse {
  return data?.is_private && !data?.can_view_profile;
}

const Profile = () => {
  const { user, currentUser, isLoading } = useUserOutlet();

  if (isLoading) {
    return <PublicProfileSkeleton />;
  }

  if (!user)
    return (
      <>
        <NotFound />
      </>
    );

  if (isPrivateUser(user)) {
    return (
      <div className="pt-4">
        <PrivateProfileHeader data={user as PrivateUserResponse} />
      </div>
    );
  }

  return (
    <div className=" pt-4 overflow-y-auto">
      <PublicProfileHeader
        data={user as UserProfile}
        currentUser={currentUser}
        isLoading={isLoading}
      />
      {user.can_view_profile ? (
        <div className="flex flex-col gap-2.5 border rounded-md overflow-visible">
          <div className="sticky top-0 z-40 bg-background">
    <NavTabs
      menu={userProfileMenu(user?.username as string)}
      className="flex w-full min-h-0"
      itemsClassName="flex-1 justify-around bg-input/50 py-4 dark:bg-input/30"
      variant="tab"
    />
  </div>

          <div className="min-h-lh">
            <Outlet
              context={{
                user: user,
                currentUser: currentUser,
                isLoading: isLoading,
              }}
            />
          </div>
        </div>
      ) : null}
      <div className="md:hidden fixed bottom-0 w-full z-50 h-10 bg-background">
        <BottomBar />
      </div>
    </div>
  );
};

export default Profile;
