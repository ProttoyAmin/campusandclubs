import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubInvites } from "@/features/club/hooks/club.hooks";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
    Table,
    TableBody,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from "design/components/ui/table";
import { Button } from "design/components/ui/button";
import { HugeiconsIcon } from "@hugeicons/react";
import {
    Add01Icon,
    Cancel01Icon,
    Clock01Icon,
    Copy01Icon,
    CopyIcon,
    LoadingIcon,
    MoreVerticalIcon,
    Pause,
    Remove,
} from "@hugeicons/core-free-icons";
import {
    Avatar,
    AvatarImage,
    AvatarFallback,
} from "design/components/ui/avatar";
import {
    DropdownMenu,
    DropdownMenuGroup,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import { toast } from "design/components/ui/toast";
import EmptyState from "@/shared/components/empty-state";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { Input } from "design/components/ui/input";
import { InviteCountdown } from "@/features/club/components/club/invite-countdown";
import {
    Combobox,
    ComboboxContent,
    ComboboxEmpty,
    ComboboxInput,
    ComboboxItem,
    ComboboxList,
} from "design/components/ui/combobox";
import { useClubAccess } from "@/features/club/access";
import { club as clubService } from "@/features/club/services/clubs";
import { useCreateDetailedInviteMutation } from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { DEFAULT_INVITE_DAYS, type InviteCreatePayload } from "@/features/club/types/admin";
import { useIsMobile } from "design/hooks/use-mobile";
import { Card, CardContent, CardFooter } from "design/components/ui/card";
import { Field, FieldLabel } from "design/components/ui/field";

type RoleOption = { id: string; label: string };

type InviteDraft = {
    expires_in: number;
    max_uses: string;
    message: string;
    role: RoleOption | null;
};

const EMPTY_DRAFT: InviteDraft = {
    expires_in: DEFAULT_INVITE_DAYS,
    max_uses: "",
    message: "",
    role: null,
};

const Invites = () => {
    const isMobile = useIsMobile();
    const { club } = useClubConfigOutlet();
    const { can } = useClubAccess();
    // invites.manage: see every invite, pause and revoke them.
    const canManage = can("invites.manage");
    // roles.assign (or admin): custom expiry, max uses, message and a role.
    const canCustomize = can("roles.assign");
    const { invites, removeInvite } = useClubInvites(club.id, canManage);
    const createInvite = useCreateDetailedInviteMutation(club.id);
    const [creating, setCreating] = useState(false);
    const [activeInvite, setActiveInvite] = useState<any>();
    const [draft, setDraft] = useState<InviteDraft>(EMPTY_DRAFT);

    const roles = useQuery({
        queryKey: ["club", club.slug, "roles"],
        queryFn: () => clubService.roles(club.id),
        enabled: canCustomize && creating,
    });
    const roleOptions: RoleOption[] = (roles.data?.roles ?? [])
        .filter((role) => !role.is_default)
        .map((role) => ({ id: role.id, label: role.name }));

    useEffect(() => {
        setActiveInvite(
            invites?.data?.results.findLast((invite: any) => !invite.is_expired),
        );
    }, [invites.data]);

    const handleCopy = (link: string) => {
        navigator.clipboard.writeText(link);
        toast.add({
            title: "Copied",
            timeout: 2000,
        });
    };

    /** Opens the dialog: the form, plus the latest live link if there is one. */
    const handleCreateInvite = () => {
        setDraft(EMPTY_DRAFT);
        setCreating(true);
    };

    const submitInvite = () => {
        // Members without roles.assign can only make the default invite.
        const payload: InviteCreatePayload = canCustomize
            ? {
                invite_type: "club",
                expires_in: draft.expires_in || DEFAULT_INVITE_DAYS,
                max_uses: draft.max_uses ? Number(draft.max_uses) : null,
                message: draft.message.trim() || null,
                role_id: draft.role?.id ?? null,
            }
            : { invite_type: "club" };
        createInvite.mutate(payload, {
            onSuccess: (invite) => {
                setActiveInvite(invite);
                toast.add({ title: "Invite created", type: "success", timeout: 2000 });
            },
            onError: (error: unknown) => {
                toast.add({
                    title: "Error",
                    description: apiErrorMessage(error),
                    type: "error",
                    timeout: 2000,
                });
            },
        });
    };

    const inviteDialog = (
        <ResponsiveDialog
            open={creating}
            onOpenChange={setCreating}
            title="Create Invite"
            description={
                canCustomize
                    ? "Set how long the link lasts, how many times it can be used, and a role to give."
                    : `Invite links last ${DEFAULT_INVITE_DAYS} days.`
            }
        >
            {activeInvite?.link && (
                <div className="flex items-center gap-2 w-full justify-between p-2">
                    <Input
                        type="text"
                        disabled
                        value={activeInvite?.link}
                        className="flex-1"
                    />
                    <Button onClick={() => handleCopy(activeInvite?.link || "")}>
                        <HugeiconsIcon icon={Copy01Icon} />
                    </Button>
                </div>
            )}
            {canCustomize && (
                <div className="space-y-3 p-2">
                    <Field className="">
                        <label htmlFor="invite-expires-in">Expires in (days)</label>
                        <Input
                            id="invite-expires-in"
                            type="number"
                            min={1}
                            max={365}
                            value={draft.expires_in}
                            onChange={(e) => setDraft({ ...draft, expires_in: Number(e.target.value) })}
                        />
                    </Field>
                    <Field>
                        <FieldLabel htmlFor="invite-max-uses">Max uses (empty = unlimited)</FieldLabel>
                        <Input
                            id="invite-max-uses"
                            type="number"
                            min={1}
                            value={draft.max_uses}
                            onChange={(e) => setDraft({ ...draft, max_uses: e.target.value })}
                        />
                    </Field>
                    <Field>
                        <label htmlFor="invite-message">Message</label>
                        <textarea
                            id="invite-message"
                            className="w-full border rounded-md p-2"
                            rows={2}
                            value={draft.message}
                            onChange={(e) => setDraft({ ...draft, message: e.target.value })}
                        />
                    </Field>
                    <Field>
                        <label>Role given on join</label>
                        <Combobox
                            items={roleOptions}
                            itemToStringValue={(item: RoleOption | null) => item?.label ?? ""}
                            value={draft.role}
                            onValueChange={(item: RoleOption | null) => setDraft({ ...draft, role: item ?? null })}
                        >
                            <ComboboxInput
                                placeholder={roles.isLoading ? "Loading roles..." : "No role"}
                                showClear
                            />
                            <ComboboxContent>
                                <ComboboxEmpty>No roles found.</ComboboxEmpty>
                                <ComboboxList>
                                    {(item: RoleOption) => (
                                        <ComboboxItem key={item.id} value={item}>
                                            {item.label}
                                        </ComboboxItem>
                                    )}
                                </ComboboxList>
                            </ComboboxContent>
                        </Combobox>
                    </Field>
                </div>
            )}
            <Button
                className="w-full rounded-full"
                size="lg"
                variant="outline"
                onClick={submitInvite}
                disabled={createInvite.isPending}
            >
                {createInvite.isPending ? (
                    <HugeiconsIcon
                        icon={LoadingIcon}
                        className="animate-spin"
                        size={24}
                    />
                ) : activeInvite?.link ? (
                    <>Generate new link</>
                ) : (
                    <>Create link</>
                )}
            </Button>
        </ResponsiveDialog>
    );

    if (canManage && invites.isLoading) {
        return (
            <div className="flex items-center justify-center h-full">
                <HugeiconsIcon icon={LoadingIcon} className="animate-spin" size={24} />
            </div>
        );
    }

    if (isMobile) {

        return (
            <div className="space-y-4">
                <div className="flex gap-2">
                    {canManage && (
                        <Button
                            variant="outline"
                            className={"rounded-full px-4"}
                            disabled={createInvite.isPending}
                        >
                            <HugeiconsIcon icon={Pause} />
                            Pause Invites
                        </Button>
                    )}
                    <Button
                        onClick={() => handleCreateInvite()}
                        variant="outline"
                        className={"rounded-full px-4"}
                        disabled={createInvite.isPending}
                    >
                        <HugeiconsIcon icon={Add01Icon} />
                        Create Invite
                    </Button>
                </div>
                {invites.data?.results.map((invite: any) => (
                    <Card key={invite.id} className="bg-background m-1">
                        <CardContent className="flex flex-col gap-2">
                            <div className="flex items-center justify-between">
                                <p>{invite.code}</p>
                                {canManage && (
                                    <DropdownMenu>
                                        <DropdownMenuTrigger>
                                            <Button size="icon-sm" className={""} variant="outline">
                                                <HugeiconsIcon icon={MoreVerticalIcon} className="size-4" />
                                            </Button>
                                        </DropdownMenuTrigger>
                                        <DropdownMenuContent className={'w-50'}>
                                            <DropdownMenuGroup>
                                                <DropdownMenuItem onClick={() => handleCopy(invite.link)}>
                                                    <HugeiconsIcon icon={CopyIcon} className="size-4" />
                                                    <DropdownMenuLabel>Copy</DropdownMenuLabel>
                                                </DropdownMenuItem>
                                                {invite.can_manage && (
                                                    <DropdownMenuItem variant="destructive" onClick={() => removeInvite.mutate(invite.code)}>
                                                        <HugeiconsIcon icon={Remove} className="size-4" />
                                                        <DropdownMenuLabel>Revoke</DropdownMenuLabel>
                                                    </DropdownMenuItem>
                                                )}
                                            </DropdownMenuGroup>
                                        </DropdownMenuContent>
                                    </DropdownMenu>
                                )}
                            </div>
                            <div className="flex items-center gap-2">
                                <HugeiconsIcon icon={Clock01Icon} className="size-4" />
                                <p className="text-xs text-muted-foreground font-medium">
                                    Expires in: <InviteCountdown expiresAt={invite.expires_at} />
                                </p>
                            </div>
                        </CardContent>
                        <CardFooter className="w-full flex items-center gap-2 justify-between">
                            <div className="flex items-center gap-2">
                                <Avatar size="default">
                                    <AvatarImage src={invite.created_by.avatar ?? undefined} />
                                    <AvatarFallback>
                                        {invite.created_by.username[0].toUpperCase()}
                                    </AvatarFallback>
                                </Avatar>
                                <p className="text-sm font-medium">
                                    {invite.created_by.username}
                                </p>
                            </div>
                            <p className="text-muted-foreground text-sm">
                                Uses: {invite.uses}{invite.max_uses ? ` / ${invite.max_uses}` : ""}
                                {invite.role ? ` · Role: ${invite.role.name}` : ""}
                            </p>
                        </CardFooter>
                    </Card>
                ))}
                {inviteDialog}
            </div>
        );
    }

    return (
        <div>
            {canManage && (invites?.data?.results.length ?? 0) > 0 ? (
                <>
                    <div className="flex justify-end p-2 gap-2">
                        <Button
                            variant="destructive"
                            className={"rounded-full"}
                            disabled={createInvite.isPending}
                        >
                            <HugeiconsIcon icon={Pause} />
                            Pause Invites
                        </Button>
                        <Button
                            onClick={() => handleCreateInvite()}
                            variant="outline"
                            className={"rounded-full"}
                            disabled={createInvite.isPending}
                        >
                            {createInvite.isPending ? (
                                <HugeiconsIcon
                                    icon={LoadingIcon}
                                    className="animate-spin"
                                    size={24}
                                />
                            ) : (
                                <HugeiconsIcon icon={Add01Icon} />
                            )}
                            Create Invite
                        </Button>
                    </div>
                    <Table className="">
                        <TableHeader>
                            <TableRow className="border-none hover:bg-transparent">
                                <TableHead className="">Inviter</TableHead>
                                <TableHead>Code</TableHead>
                                <TableHead>Uses</TableHead>
                                <TableHead>Role</TableHead>
                                <TableHead className="text-right">Expires</TableHead>
                                <TableHead className="text-right">Actions</TableHead>
                            </TableRow>
                        </TableHeader>
                        <TableBody>
                            {invites?.data?.results?.map((invite: any) => (
                                <TableRow key={invite.id} className="relative group">
                                    <TableCell className="font-medium">
                                        <div className="flex items-center gap-2">
                                            <Avatar>
                                                <AvatarImage
                                                    src={invite.created_by.avatar ?? undefined}
                                                ></AvatarImage>
                                                <AvatarFallback>
                                                    {invite.created_by.username[0].toUpperCase()}
                                                </AvatarFallback>
                                            </Avatar>
                                            {invite.created_by.username}
                                        </div>
                                    </TableCell>
                                    <TableCell className="font-mono">{invite.code}</TableCell>
                                    <TableCell>
                                        {invite.uses}
                                        {invite.max_uses ? ` / ${invite.max_uses}` : ""}
                                    </TableCell>
                                    <TableCell>{invite.role?.name ?? "—"}</TableCell>
                                    <TableCell className="text-right">
                                        <InviteCountdown expiresAt={invite.expires_at} />
                                    </TableCell>
                                    <TableCell className="text-right">
                                        <Button
                                            size="icon-lg"
                                            className={"p-0 m-0"}
                                            variant="ghost"
                                            onClick={() => {
                                                handleCopy(invite.link);
                                            }}
                                        >
                                            <HugeiconsIcon icon={Copy01Icon} />
                                        </Button>
                                    </TableCell>
                                    {/* Only invites made by someone who ranks below you (or your own). */}
                                    {canManage && invite.can_manage && <Button
                                        size="icon-sm"
                                        onClick={() => {
                                            removeInvite.mutate(invite.code);
                                        }}
                                        className={
                                            "p-0 m-0 absolute border-2 -right-3 -top-2 rounded-full hidden group-hover:flex"
                                        }
                                        variant="ghost"
                                    >
                                        <HugeiconsIcon icon={Cancel01Icon} />
                                    </Button>}
                                </TableRow>
                            ))}
                        </TableBody>
                    </Table>
                </>
            ) : (
                <>
                    <EmptyState
                        title={canManage ? "No Invites" : "Invite people"}
                        description={
                            canManage
                                ? "Ongoing invites will appear here"
                                : `Create an invite link that lasts ${DEFAULT_INVITE_DAYS} days`
                        }
                    >
                        <Button
                            onClick={() => handleCreateInvite()}
                            variant="outline"
                            className={"rounded-full"}
                            disabled={createInvite.isPending}
                        >
                            {createInvite.isPending ? (
                                <HugeiconsIcon
                                    icon={LoadingIcon}
                                    className="animate-spin"
                                    size={24}
                                />
                            ) : (
                                <HugeiconsIcon icon={Add01Icon} />
                            )}
                            Create Invite
                        </Button>
                    </EmptyState>
                </>
            )}

            {inviteDialog}
        </div>
    );
};

export default Invites;
