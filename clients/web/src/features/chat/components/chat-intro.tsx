import { Avatar, AvatarFallback, AvatarImage, AvatarGroup, AvatarGroupCount } from "design/components/ui/avatar";
import { Button } from "design/components/ui/button";
import { Link } from "react-router-dom";
import type { UserMinimal } from "@campus/api";
import { paths } from "@/settings/routes";
import { type ChatResponse } from "../http/chat.http";
import { isUnavailable, userInitial, userLabel } from "@/utils/unavailable-user";

interface ChatIntroProps {
    participants: ChatResponse["participants"];
    isGroup: boolean;
}

const MAX_VISIBLE = 3;

const ChatIntro = ({ participants, isGroup }: ChatIntroProps) => {
    if (participants.length === 0) return <>null</>;

    if (!isGroup) {
        const user = participants[0];
        return (
            <div className="flex flex-col items-center gap-3 py-8 px-4 text-center">
                <Avatar size="2xl">
                    <AvatarImage src={user?.user?.avatar ?? undefined} />
                    <AvatarFallback>{userInitial(user?.user)}</AvatarFallback>
                </Avatar>
                <p className="font-semibold">{userLabel(user?.user)}</p>
                {!isUnavailable(user?.user) && (
                <Button variant="glass" size="default" className={"rounded-full px-6"} render={<Link to={paths.private.user.profile(user!.user.username!)} />}>
                    View Profile
                </Button>
                )}
            </div>
        );
    }

    return (
        <div className="flex flex-col items-center gap-3 py-8 px-4 text-center">
            <AvatarGroup>
                {participants.slice(0, MAX_VISIBLE).map((user) => (
                    <Avatar key={user.id} size="2xl">
                        <AvatarImage src={user?.user?.avatar ?? undefined} />
                        <AvatarFallback>{userInitial(user?.user)}</AvatarFallback>
                    </Avatar>
                ))}
                {participants.length > MAX_VISIBLE && (
                    <AvatarGroupCount>+{participants.length - MAX_VISIBLE}</AvatarGroupCount>
                )}
            </AvatarGroup>
            <p className="font-semibold">{participants.map((u) => userLabel(u?.user)).join(", ")}</p>
            <Button variant="glass" size="default" className={"rounded-full px-6"}>
                View Members
            </Button>
        </div>
    );
};

export default ChatIntro;