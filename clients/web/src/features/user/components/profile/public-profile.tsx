import {
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "design/components/ui/card";
import {
  Avatar,
  AvatarBadge,
  AvatarFallback,
  AvatarImage,
} from "design/components/ui/avatar";
import type { UserMinimal, UserProfile } from "@campus/api";
import { Button } from "design/components/ui/button";
import type { AppSession } from "@/features/auth/services/authentication";
import {
  ConnectionCounts,
  FollowButton,
  ProfileConnectionMenu,
  toFollowState,
} from "@/features/connections";
import { useNavigate } from "react-router-dom";
import { paths } from "@/settings/routes";
import { Skeleton } from "design/components/ui/skeleton";
import { HugeiconsIcon } from "@hugeicons/react";
import { Message01Icon } from "@hugeicons/core-free-icons";

export const PublicProfileSkeleton = () => {
  return (
    <>
      <div className="block md:flex items-center gap-8">
        <div className="place-items-center">
          <Skeleton className="h-40 w-40 rounded-full" />
        </div>
        <div className="space-y-4">
          <div className="flex flex-col gap-2 text-center justify-center md:justify-start md:text-start mt-2">
            <Skeleton className="h-6 w-32 self-center md:self-start" />
            <Skeleton className="h-4 w-24 self-center md:self-start" />
          </div>
          <div className="flex gap-2 items-center mt-2 justify-center">
            <Skeleton className="h-5 w-20" />
            <Skeleton className="h-5 w-20" />
            <Skeleton className="h-5 w-20" />
          </div>
          <Skeleton className="h-4 md:w-full w-1/2 mx-auto md:m-0" />
        </div>
      </div>
      <div className="pt-6 mb-6">
        <div className="flex gap-2 px-4">
          <Skeleton className="h-8 w-1/2 rounded-full" />
          <Skeleton className="h-8 w-1/2 rounded-full" />
        </div>
      </div>
    </>
  );
};

export const PublicProfileHeader: React.FC<{
  data: UserProfile;
  currentUser: AppSession;
  isLoading: boolean;
}> = ({ data, currentUser, isLoading }) => {
  const navigate = useNavigate();

  const handleMessage = () => {
    navigate(paths.private.chat.chats, {
      state: {
        initialUser: {
          id: data.id,
          username: data.username,
          avatar: data.avatar,
          email: data.email,
        } as Pick<UserMinimal, "id" | "username" | "avatar" | "email">,
      },
    });
  };

  if (isLoading) {
    return <PublicProfileSkeleton />;
  }

  return (
    <>
      <CardHeader className="block md:flex items-center gap-8">
        <CardTitle className="place-items-center">
          <Avatar size="3xl">
            <AvatarImage src={data?.avatar ?? undefined} alt={data?.username} />
            <AvatarFallback>{data.username[0]}</AvatarFallback>
            {data.status === "online" && (
              <AvatarBadge className="bg-green-600 ring-0 right-2" />
            )}
          </Avatar>
        </CardTitle>
        <CardDescription className="space-y-4">
          <div className="flex flex-col gap-0 text-center md:text-start mt-2">
            {data.name && (
              <h1 className="text-xl font-bold text-foreground">{data.name}</h1>
            )}
            <p className="text-muted-foreground">@{data.username}</p>
            {!data.can_view_profile && (
              <p className="text-muted-foreground">User unavailable</p>
            )}
          </div>
          {data.can_view_profile && (
            <>
              <div className="flex gap-2 items-center mt-2 justify-center md:justify-start">
                <ConnectionCounts
                  userId={data.id}
                  username={data.username}
                  followerCount={data.follower_count}
                  followingCount={data.following_count}
                />
                {data.club_count > 0 && (
                  <span className="text-sm">
                    {data.club_count} {data.club_count === 1 ? "club" : "clubs"}
                  </span>
                )}
              </div>
              {data.bio && (
                <p className="whitespace-pre-wrap mt-2 text-center md:text-start max-w-11/12">
                  {data.bio}
                </p>
              )}
            </>
          )}
        </CardDescription>
      </CardHeader>
      {data.can_view_profile && (
        <CardContent className="p-2 mb-6">
          {data?.id !== currentUser?.data?.user?.id && (
            <div className="p-2">
              <div className="flex gap-2 mt-2">
                <FollowButton
                  userId={data.id}
                  username={data.username}
                  initialState={toFollowState(data.follow_status)}
                  followsYou={data.is_followed_by}
                  className="flex-1 rounded-full"
                  size="lg"
                />
                <Button
                  variant={"outline"}
                  className="flex-1 rounded-full"
                  size="lg"
                  onClick={handleMessage}
                >
                  <HugeiconsIcon icon={Message01Icon} className="size-4" />
                  <span className="ml-1">Message</span>
                </Button>
                {/* <ProfileConnectionMenu userId={data.id} username={data.username} /> */}
              </div>
            </div>
          )}
          {/* <pre>
          {JSON.stringify(data, null, 2)}
        </pre> */}
        </CardContent>
      )}
    </>
  );
};
