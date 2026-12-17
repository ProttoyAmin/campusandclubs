import DummyImage from "@/assets/570b6554a692c0e846848347ac0c3db6.jpg";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { Link } from "react-router-dom";
import { paths } from "@/settings/routes";
import { formatLabel } from "@/utils/format-label";
import type { ClubDetailExtended } from "../../types";

/** One label/value row. */
function Detail({ label, children }: { label: string; children: React.ReactNode }) {
    return (
        <div className="flex flex-col gap-2 border-b w-full">
            <p className="text-sm">{label}</p>
            <p className="text-sm text-muted-foreground">{children}</p>
        </div>
    );
}

const AboutClub = ({ club }: { club: ClubDetailExtended }) => {
    const owner = club.owner_details;
    const since = new Date(club.created_at).toLocaleDateString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
    });

    return (
        <div className="space-y-8 overflow-y-auto">
            <div className="flex items-center justify-between">
                <Detail label="Name">{club.name}</Detail>
                <Avatar size="2xl">
                    <AvatarImage src={club.avatar || DummyImage} />
                    <AvatarFallback>{club.name[0]?.toUpperCase()}</AvatarFallback>
                </Avatar>
            </div>

            <div className="flex items-center justify-between gap-6">
                <Detail label="Origin">
                    {club.origin
                        ? [club.origin.name, club.origin.code].filter(Boolean).join(" - ")
                        : "Local"}
                </Detail>
                <Detail label="Access">{formatLabel(club.access)}</Detail>
            </div>

            <div className="flex items-center justify-between gap-6">
                <Detail label="Privacy">{formatLabel(club.privacy)}</Detail>
                <Detail label="Scope">{formatLabel(club.scope)}</Detail>
            </div>

            <div className="flex items-center justify-between">
                <Detail label="Since">{since}</Detail>
            </div>

            <div className="flex items-center">
                <Detail label="Owner">@{owner.username}</Detail>
                <Link to={paths.private.user.profile(owner.username ?? "")}>
                    <Avatar size="lg">
                        <AvatarImage src={owner.avatar ?? undefined} />
                        <AvatarFallback>{owner.username && owner.username[0]?.toUpperCase()}</AvatarFallback>
                    </Avatar>
                </Link>
            </div>
            {/* <pre>{JSON.stringify(club, null, 4)}</pre> */}
        </div>
    );
};

export default AboutClub;
