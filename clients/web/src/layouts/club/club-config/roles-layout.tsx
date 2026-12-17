import React from "react";
import { Outlet, useParams } from "react-router-dom";
import {
    useClubConfigOutlet,
    isDraftRoleId,
    DRAFT_ROLE_ID,
    type DraftRolePreview,
} from "@/features/club/context/club-layout-context";
import { useClubInfo } from "@/features/club/hooks/club.hooks";
import { dynamicMenu } from "@/config/menu";
import { paths } from "@/settings/routes";
import SideBar from "@/components/sidebar";
import { useIsMobile } from "design/hooks/use-mobile";

const RolesLayout = () => {
    const { club } = useClubConfigOutlet();
    const { roleId } = useParams();
    const isMobile = useIsMobile();
    const { getRoles } = useClubInfo(club.slug);
    // Access to this section is checked once in the config layout.
    const roleData = getRoles(club.id, true);
    const roles = roleData.data?.roles ?? [];

    // Name/colour of the role being created, reported by the role layout.
    const [draftPreview, setDraftPreview] = React.useState<DraftRolePreview | null>(null);
    const isCreating = isDraftRoleId(roleId);

    const outletContext = { club, roles, setDraftPreview };

    if (isMobile) {
        return <Outlet context={outletContext} />;
    }

    return (
        <div className="flex gap-5">
            <div className="space-y-2 w-3xs">
                {/* Temporary entry for the role being created; gone once you leave it. */}
                {isCreating && (
                    <SideBar
                        menu={() =>
                            dynamicMenu({
                                id: DRAFT_ROLE_ID,
                                label: draftPreview?.name.trim() || "New role",
                                path: paths.private.club.roleDetail(DRAFT_ROLE_ID, club.slug),
                                icon: (
                                    <span
                                        className="size-3 shrink-0 rounded-full border border-dashed"
                                        style={{ backgroundColor: draftPreview?.color || "transparent" }}
                                    />
                                ),
                            })
                        }
                        menuParam={DRAFT_ROLE_ID}
                        replace
                    />
                )}
                {roles.length > 0 ? (
                    roles.map((role) => (
                        <SideBar
                            key={role.id}
                            menu={() =>
                                dynamicMenu({
                                    id: role.id,
                                    label: role.name,
                                    path: paths.private.club.roleDetail(role.id, club.slug),
                                })
                            }
                            menuParam={role.id}
                            replace
                        />
                    ))
                ) : (
                    !isCreating && (
                        <span className="text-muted-foreground text-xs text-center">
                            No roles joined yet.
                        </span>
                    )
                )}
            </div>
            <Outlet context={outletContext} />
        </div>
    );
};

export default RolesLayout;
