import {
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "design/components/ui/card";
import type { PrivateUserResponse } from "../../api/user.client";
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from "design/components/ui/avatar";
import { Button } from "design/components/ui/button";
import {
  ConnectionCounts,
  FollowButton,
  toFollowState,
} from "@/features/connections";
import type { UserMinimal } from "@campus/api";
import { useNavigate } from "react-router-dom";
import { paths } from "@/settings/routes";
import { HugeiconsIcon } from "@hugeicons/react";
import { Message01Icon } from "@hugeicons/core-free-icons";

export const PrivateProfileHeader: React.FC<{ data: PrivateUserResponse }> = ({
  data,
}) => {
  const navigate = useNavigate();

  const handleMessage = () => {
    navigate(paths.private.chat.chats, {
      state: {
        initialUser: {
          id: data.id,
          username: data.username,
          avatar: data.avatar,
          email: "",
        } as Pick<UserMinimal, "id" | "username" | "avatar" | "email">,
      },
    });
  };

  return (
    <>
      <CardHeader className="block md:flex items-center gap-8">
        <CardTitle className="place-items-center">
          <Avatar size="3xl">
            <AvatarImage src={data?.avatar ?? undefined} alt={data?.username} />
            <AvatarFallback>{data.username[0]}</AvatarFallback>
          </Avatar>
        </CardTitle>
        <CardDescription className="space-y-4">
          <div className="flex flex-col gap-2 text-center md:text-start mt-2">
            {data.name && (
              <h1 className="text-xl font-bold text-foreground">{data.name}</h1>
            )}
            <p className="text-muted-foreground">@{data.username}</p>
          </div>
          <div className="flex gap-2 items-center mt-2 justify-center md:justify-start">
            <ConnectionCounts
              userId={data.id}
              username={data.username}
              followerCount={data.follower_count}
              followingCount={data.following_count}
              canOpen={false}
            />
          </div>
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="flex gap-2 mt-16">
          <FollowButton
            userId={data.id}
            username={data.username}
            initialState={toFollowState(data.follow_status)}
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
            Message
          </Button>
        </div>
        <div className="text-center py-10">
          <h2 className="text-2xl font-bold">This Account is Private</h2>
          <p className="text-muted-foreground mt-2 text-sm">
            Follow to see their content.
          </p>
        </div>
      </CardContent>
    </>
  );
};
