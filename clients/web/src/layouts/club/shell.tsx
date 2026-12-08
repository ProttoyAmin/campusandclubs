/**
 * ClubShellLayout
 *
 * Shared frame for everything under /@/clubs/:slug/* — both the public
 * club page (posts/media) and the owner config pages (info/members/
 * requests/settings). It owns:
 *   • the banner
 *   • the persistent header (avatar, name, join/settings, back button on mobile)
 *   • responsive container widths (full-width on mobile, max-w-3xl card on
 *     desktop; the app-level left SideBar already reserves space via
 *     md:ms-44)
 *
 * Child routes render through <Outlet /> and decide what goes below the
 * header (profile tabs on the public page, sidebar+content on config
 * pages, mobile menu pages, etc.).
 */
import { useRequireAuth } from "@/guards/guard";
import { ClubApplicationDialog } from "@/features/club/components/club/club-apply-dialog";
import { ClubApplicationWithdrawDialog } from "@/features/club/components/club/club-withdraw-dialog";
import { useClub, useJoin } from "@/features/club/hooks/club.hooks";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import { useSectionId } from "@/shared/hooks/id";
import { useScrollRestoration } from "@/shared/hooks/use-scroll-restoration";
import ClubLayoutHeader from "@/features/club/components/layout/layout-header";
import { toast } from "design/components/ui/toast";
import React, { useRef } from "react";
import { Outlet, useLocation, useParams } from "react-router-dom";
import type { ClubDetailExtended } from "@/features/club/http/club.http";
import { ClubAccessProvider } from "@/features/club/access";
import { useMySanctions } from "@/features/club/hooks/admin.hooks";
import { useSession } from "@/features/auth/hooks";

const ClubShellLayout: React.FC = () => {
    const { slug } = useParams();
    const pageHeader = usePageHeader();
    const { data: club, isLoading: isClubLoading, isPending: isClubPending, isError: isClubError } = useClub(slug);
    const { mutate: joinClub, isPending: isJoinPending } = useJoin(club?.id, slug);
    const [joinDialogData, setJoinDialogData] = React.useState<{
        detail: string;
        application_url: string;
    } | null>(null);
    const [isWithdrawing, setIsWithdrawing] = React.useState(false);
    const { data: session } = useSession();
    // The viewer's own ban / timeout here, shown as a notice above the page.
    const { data: mySanctions } = useMySanctions(club?.id, Boolean(session?.data?.authenticated));

    const scrollRef = useRef<HTMLDivElement>(null);
    const location = useLocation();
    useScrollRestoration(scrollRef, location.key);

    const { requireAuth } = useRequireAuth();

    const handleJoin = () => {
        if (club?.is_member) return;
        if (!requireAuth(club?.join_mode === "application" ? "apply" : "join")) return;
        // @ts-ignore TODO: tighten application type
        if (club?.application && club?.application?.status === "pending") {
            setIsWithdrawing(true);
            return;
        }
        if (club?.join_mode === "application") {
            setJoinDialogData({ detail: "Join this club", application_url: "" });
            return;
        }
        if (club?.join_mode === "invite_only") {
            toast.add({
                title: "Club invite only",
                description: "You need to be invited to join this club",
                type: "info",
            });
            return;
        }
        joinClub(null, {
            onSuccess: () => {
                toast.add({ description: "Joined", type: "success" });
            },
            onError: (error) => {
                toast.add({ description: error.response?.data?.detail, type: "error" });
            },
        });
    };

    // React.useEffect(() => {
    //     document.title = `${slug ? slug + " - Clubs" : "Clubs"}`;
    // }, [slug]);

    const sectionId = useSectionId();

    return (
        <ClubAccessProvider club={club}>
            <section
                id={sectionId}
                className="flex flex-col gap-4"
            >
                <div className="flex max-w-5xl self-center w-full xl:w-5xl justify-between items-center sticky top-0 z-50">
                    {pageHeader.actions ?? (
                        <>
                            <ClubLayoutHeader
                                isLoading={isClubLoading}
                                club={club}
                                slug={slug}
                                handleJoin={handleJoin}
                                isJoinPending={isJoinPending}
                            />
                            <ClubApplicationDialog
                                open={!!joinDialogData}
                                onOpenChange={(open) => !open && setJoinDialogData(null)}
                                title={`${club?.name}`}
                                clubId={club?.id}
                                club={club as Pick<ClubDetailExtended, "id" | "name" | "origin" | "scope" | "join_mode">}
                            />
                            <ClubApplicationWithdrawDialog
                                open={isWithdrawing}
                                onOpenChange={setIsWithdrawing}
                                title={`${club?.name}`}
                                description="Are you sure you want to withdraw your application?"
                                clubId={club?.id}
                                // @ts-ignore
                                applicationId={club?.application?.id}
                            />
                        </>
                    )}
                </div>

                <div
                    ref={scrollRef}
                    className="min-w-full md:min-w-3xl border-none rounded-none md:border md:rounded-xl shadow-lg bg-background scrollbar-none p-0"
                // className="mx-auto min-w-full md:min-w-3xl grid grid-cols-[200px_1fr] gap-2.5"
                >
                    <div className="min-h-[calc(100vh-8rem)]">
                        {mySanctions?.is_banned && (
                            <div role="alert" className="p-4 border-b">
                                You are banned from this club.
                                {mySanctions.ban_reason ? ` Reason: ${mySanctions.ban_reason}` : ""}
                            </div>
                        )}
                        {mySanctions?.is_timed_out && mySanctions.timeout_until && (
                            <div role="alert" className="p-4 border-b">
                                You are timed out until {new Date(mySanctions.timeout_until).toLocaleString()}.
                                You can't post, comment or join events until then.
                                {mySanctions.timeout_reason ? ` Reason: ${mySanctions.timeout_reason}` : ""}
                            </div>
                        )}
                        <Outlet context={{ club, isClubLoading, isClubError }} />
                    </div>
                    {/* <div className="md:hidden fixed bottom-0 w-full z-50 h-12 bg-background">
                    <BottomBar />
                </div> */}
                </div>
            </section>
        </ClubAccessProvider>
    );
};

export default ClubShellLayout;
