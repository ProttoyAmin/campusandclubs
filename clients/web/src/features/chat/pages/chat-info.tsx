import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { HugeiconsIcon } from '@hugeicons/react';
import {
    Archive02Icon,
    ArrowRight01Icon,
    BellOffIcon,
    Cancel01Icon,
    Delete02Icon,
    EraserIcon,
    Image01Icon,
    Notification01Icon,
    PencilEdit01Icon,
    Tick02Icon,
    Unarchive03Icon,
    UserGroupIcon,
    UserIcon,
} from '@hugeicons/core-free-icons';
import type { IconSvgElement } from '@hugeicons/react';
import type { UserMinimal } from '@campus/api';
import { Button } from 'design/components/ui/button';
import { Input } from 'design/components/ui/input';
import { Skeleton } from 'design/components/ui/skeleton';
import { toast } from 'design/components/ui/toast';
import { cn } from 'design/lib/utils';
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from 'design/components/ui/dropdown-menu';
import {
    AlertDialog,
    AlertDialogAction,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
} from 'design/components/ui/alert-dialog';
import { paths } from '@/settings/routes';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import NavigateButtons from '@/shared/components/navigate-buttons';
import AppAvatarGroup from '@/features/user/components/profile/avatar-bubble';
import { useDMOutlet } from '../context/use-chat-outlet';
import { useChatMe } from '../hooks/use-chat-me';
import { MUTE_OPTIONS } from '../components/chat-context-menu';
import { canDeleteChatForEveryone, chatTitle, otherParticipants } from '../utils';
import {
    useArchiveChatMutation,
    useClearChatMutation,
    useDeleteChatMutation,
    useMuteChatMutation,
    useRenameChatMutation,
    useUnmuteChatMutation,
} from '../mutations';
import type { ChatResponse } from '../http/chat.http';

type Confirm = 'clear' | 'delete' | 'delete-everyone' | null;

const CONFIRM_COPY: Record<Exclude<Confirm, null>, { title: string; body: string; action: string }> = {
    clear: {
        title: 'Clear this conversation?',
        body: 'Every message so far is removed for you only. The chat stays in your inbox and new messages show up as usual.',
        action: 'Clear',
    },
    delete: {
        title: 'Delete this conversation?',
        body: 'The conversation and its history are removed for you only. If someone sends a new message, the chat comes back without the old messages.',
        action: 'Delete',
    },
    'delete-everyone': {
        title: 'Delete this group for everyone?',
        body: 'The group and all of its messages are deleted for every member. This cannot be undone.',
        action: 'Delete for everyone',
    },
};

/** One tappable row of the info page: a link or a button. */
function InfoRow({
    icon,
    label,
    hint,
    to,
    onClick,
    destructive,
    disabled,
}: {
    icon: IconSvgElement;
    label: React.ReactNode;
    hint?: React.ReactNode;
    to?: string;
    onClick?: () => void;
    destructive?: boolean;
    disabled?: boolean;
}) {
    const body = (
        <>
            <HugeiconsIcon icon={icon} className="size-5 shrink-0" />
            <span className="flex-1 text-left">{label}</span>
            {hint && <span className="text-xs text-muted-foreground">{hint}</span>}
            {to && <HugeiconsIcon icon={ArrowRight01Icon} className="size-4 text-muted-foreground" />}
        </>
    );
    const className = cn(
        'flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition-colors hover:bg-muted disabled:pointer-events-none disabled:opacity-50',
        destructive && 'text-destructive',
    );
    if (to) return <Link to={to} className={className}>{body}</Link>;
    return <button type="button" className={className} onClick={onClick} disabled={disabled}>{body}</button>;
}

function Section({ title, children }: { title?: string; children: React.ReactNode }) {
    return (
        <section className="flex flex-col gap-0.5">
            {title && <h2 className="px-3 pb-1 text-xs font-medium uppercase tracking-wide text-muted-foreground">{title}</h2>}
            {children}
        </section>
    );
}

/** Name of the chat, with inline rename for members (not club chats). */
function ChatName({ chat, title }: { chat: ChatResponse; title: string }) {
    const rename = useRenameChatMutation();
    const [editing, setEditing] = React.useState(false);
    const [value, setValue] = React.useState(chat.name ?? '');
    const canRename = chat.type !== 'CLUB' && chat.me?.status === 'accepted';

    React.useEffect(() => {
        if (!editing) setValue(chat.name ?? '');
    }, [chat.name, editing]);

    const save = () => {
        const next = value.trim();
        if (next === (chat.name ?? '').trim()) return setEditing(false);
        rename.mutate(
            { chatId: chat.id, name: next },
            {
                onSuccess: () => setEditing(false),
                onError: () => toast.add({ title: "Couldn't rename the chat", type: 'error' }),
            },
        );
    };

    if (editing) {
        return (
            <form
                className="flex w-full max-w-sm items-center gap-1.5"
                onSubmit={(e) => {
                    e.preventDefault();
                    save();
                }}
            >
                <Input
                    autoFocus
                    value={value}
                    maxLength={100}
                    placeholder="Name this chat"
                    onChange={(e) => setValue(e.target.value)}
                    onKeyDown={(e) => e.key === 'Escape' && setEditing(false)}
                />
                <Button type="submit" size="icon" variant="ghost" aria-label="Save name" disabled={rename.isPending}>
                    <HugeiconsIcon icon={Tick02Icon} className="size-5" />
                </Button>
                <Button type="button" size="icon" variant="ghost" aria-label="Cancel" onClick={() => setEditing(false)}>
                    <HugeiconsIcon icon={Cancel01Icon} className="size-5" />
                </Button>
            </form>
        );
    }

    return (
        <div className="flex max-w-full items-center gap-1">
            <h1 className="truncate text-lg font-semibold">{title}</h1>
            {canRename && (
                <Button size="icon" variant="ghost" className="rounded-full" aria-label="Rename chat" onClick={() => setEditing(true)}>
                    <HugeiconsIcon icon={PencilEdit01Icon} className="size-4" />
                </Button>
            )}
        </div>
    );
}

function ChatInfoSkeleton() {
    return (
        <div className="flex flex-col items-center gap-3 p-6">
            <Skeleton className="size-12 rounded-full" />
            <Skeleton className="h-5 w-40" />
            <Skeleton className="h-4 w-24" />
            <div className="mt-6 flex w-full max-w-lg flex-col gap-2">
                {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-11 w-full rounded-xl" />)}
            </div>
        </div>
    );
}

const ChatInfo = () => {
    const { chat, isLoading } = useDMOutlet();
    const me = useChatMe();
    const navigate = useNavigate();
    const pageHeader = usePageHeader();
    const [confirm, setConfirm] = React.useState<Confirm>(null);

    const archive = useArchiveChatMutation();
    const mute = useMuteChatMutation();
    const unmute = useUnmuteChatMutation();
    const clear = useClearChatMutation();
    const remove = useDeleteChatMutation();

    React.useEffect(() => {
        const id = pageHeader.push(
            <div className="flex items-center gap-2.5">
                <NavigateButtons hideForward />
                <h1 className="text-lg font-semibold">Info</h1>
            </div>,
        );
        return () => pageHeader.pop(id);
    }, [pageHeader.push, pageHeader.pop]);

    const others = React.useMemo(() => otherParticipants(chat, me?.id), [chat, me?.id]);
    const users = React.useMemo(() => others.map((p) => p.user as UserMinimal), [others]);

    if (isLoading) return <ChatInfoSkeleton />;
    if (!chat) {
        return <p className="p-6 text-center text-sm text-muted-foreground">This conversation isn't available.</p>;
    }

    const isDirect = chat.type === 'DIRECT';
    const isRequest = chat.me?.status === 'pending';
    const title = chatTitle(chat, me?.id);
    // A DM shows the other person's profile; groups and club chats have no single profile.
    const profileUser = isDirect ? others[0]?.user : undefined;
    const memberCount = chat.participants.filter((p) => p.status === 'accepted').length;

    const runConfirm = () => {
        const done = { onSuccess: () => setConfirm(null) };
        if (confirm === 'clear') {
            clear.mutate({ chatId: chat.id }, done);
        } else if (confirm === 'delete' || confirm === 'delete-everyone') {
            remove.mutate(
                { chatId: chat.id, everyone: confirm === 'delete-everyone' },
                {
                    onSuccess: () => {
                        setConfirm(null);
                        navigate(paths.private.chat.chats, { replace: true });
                    },
                },
            );
        }
    };

    return (
        <div className="h-full overflow-y-auto">
            <div className="mx-auto flex w-full max-w-lg flex-col gap-6 px-4 py-6">
                {/* Avatars, name, subtitle */}
                <div className="flex flex-col items-center gap-2 text-center">
                    <AppAvatarGroup users={users} max={3} size="2xl" />
                    <ChatName chat={chat} title={title} />
                    <p className="text-sm text-muted-foreground">
                        {isDirect
                            ? profileUser?.username && `@${profileUser.username}`
                            : `${memberCount} ${memberCount === 1 ? 'member' : 'members'}`}
                    </p>
                    {profileUser?.username && (
                        <Button
                            variant="outline"
                            className="mt-1 rounded-full"
                            render={<Link to={paths.private.user.profile(profileUser.username)} />}
                        >
                            <HugeiconsIcon icon={UserIcon} className="size-4" />
                            View profile
                        </Button>
                    )}
                </div>

                <Section>
                    <InfoRow icon={Image01Icon} label="Media" to={paths.private.chat.media(chat.id)} />
                    {!isDirect && (
                        <InfoRow
                            icon={UserGroupIcon}
                            label="Members"
                            hint={memberCount}
                            to={paths.private.chat.members(chat.id)}
                        />
                    )}
                </Section>

                {!isRequest && (
                    <Section title="Options">
                        {chat.me?.is_muted ? (
                            <InfoRow
                                icon={Notification01Icon}
                                label="Unmute"
                                hint={chat.me.muted_until ? `until ${new Date(chat.me.muted_until).toLocaleString()}` : 'muted'}
                                onClick={() => unmute.mutate({ chatId: chat.id })}
                            />
                        ) : (
                            <DropdownMenu>
                                <DropdownMenuTrigger
                                    render={
                                        <button
                                            type="button"
                                            className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition-colors hover:bg-muted"
                                        />
                                    }
                                >
                                    <HugeiconsIcon icon={BellOffIcon} className="size-5 shrink-0" />
                                    <span className="flex-1 text-left">Mute</span>
                                    <HugeiconsIcon icon={ArrowRight01Icon} className="size-4 text-muted-foreground" />
                                </DropdownMenuTrigger>
                                <DropdownMenuContent align="end" className="min-w-52">
                                    {MUTE_OPTIONS.map((o) => (
                                        <DropdownMenuItem
                                            key={o.hours ?? 'forever'}
                                            onClick={() => mute.mutate({ chatId: chat.id, hours: o.hours })}
                                        >
                                            {o.label}
                                        </DropdownMenuItem>
                                    ))}
                                </DropdownMenuContent>
                            </DropdownMenu>
                        )}
                        <InfoRow
                            icon={chat.me?.is_archived ? Unarchive03Icon : Archive02Icon}
                            label={chat.me?.is_archived ? 'Unarchive' : 'Archive'}
                            disabled={archive.isPending}
                            onClick={() => archive.mutate({ chatId: chat.id, value: !chat.me?.is_archived })}
                        />
                        <InfoRow icon={EraserIcon} label="Clear conversation" onClick={() => setConfirm('clear')} />
                    </Section>
                )}

                <Section>
                    <InfoRow
                        icon={Delete02Icon}
                        label="Delete conversation"
                        destructive
                        onClick={() => setConfirm('delete')}
                    />
                    {canDeleteChatForEveryone(chat) && (
                        <InfoRow
                            icon={Delete02Icon}
                            label="Delete group for everyone"
                            destructive
                            onClick={() => setConfirm('delete-everyone')}
                        />
                    )}
                </Section>
            </div>

            <AlertDialog open={confirm !== null} onOpenChange={(open) => !open && setConfirm(null)}>
                <AlertDialogContent>
                    {confirm && (
                        <>
                            <AlertDialogHeader>
                                <AlertDialogTitle>{CONFIRM_COPY[confirm].title}</AlertDialogTitle>
                                <AlertDialogDescription>{CONFIRM_COPY[confirm].body}</AlertDialogDescription>
                            </AlertDialogHeader>
                            <AlertDialogFooter>
                                <AlertDialogCancel>Cancel</AlertDialogCancel>
                                <AlertDialogAction
                                    variant="destructive"
                                    disabled={clear.isPending || remove.isPending}
                                    onClick={runConfirm}
                                >
                                    {CONFIRM_COPY[confirm].action}
                                </AlertDialogAction>
                            </AlertDialogFooter>
                        </>
                    )}
                </AlertDialogContent>
            </AlertDialog>
        </div>
    );
};

export default ChatInfo;
