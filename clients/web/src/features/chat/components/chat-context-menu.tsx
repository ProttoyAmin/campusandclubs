import {
    ContextMenu,
    ContextMenuCheckboxItem,
    ContextMenuContent,
    ContextMenuGroup,
    ContextMenuItem,
    ContextMenuLabel,
    ContextMenuRadioGroup,
    ContextMenuRadioItem,
    ContextMenuSeparator,
    ContextMenuShortcut,
    ContextMenuSub,
    ContextMenuSubContent,
    ContextMenuSubTrigger,
    ContextMenuTrigger,
} from "design/components/ui/context-menu";
import type { ChatResponse } from "../http/chat.http";
import { HugeiconsIcon } from "@hugeicons/react";
import { BellOffIcon, Delete02Icon, LinkSquare01Icon, MessageDone02Icon, MessageNotification02Icon, Pin02Icon } from "@hugeicons/core-free-icons";

export type ContextMenuProps = {
    chat: ChatResponse;
    children?: React.ReactNode;
    trigger?: React.ReactNode;
    className?: string;
}

export function ChatContextMenu(props: ContextMenuProps) {
    return (
        <ContextMenu>
            <ContextMenuTrigger className="">
                {props.trigger ? props.trigger : <><span className="hidden pointer-fine:inline-block">
                    Right click here
                </span>
                    <span className="hidden pointer-coarse:inline-block">
                        Long press here
                    </span></>}
            </ContextMenuTrigger>
            <ContextMenuContent className="bg-background">
                <ContextMenuGroup>
                    <ContextMenuItem className={'md:p-3 cursor-pointer'}>
                        <HugeiconsIcon icon={LinkSquare01Icon} />
                        Open in a new tab
                    </ContextMenuItem>
                    <ContextMenuItem className={'md:p-3 cursor-pointer'}>
                        {props.chat.last_message.has_user_seen ? (
                            <>
                                <HugeiconsIcon icon={MessageNotification02Icon} />
                                <span>Mark as unread</span>
                            </>
                        ) : (
                            <>
                                <HugeiconsIcon icon={MessageDone02Icon} />
                                <span>Mark as read</span>
                            </>
                        )}
                    </ContextMenuItem>
                    <ContextMenuItem className={'md:p-3 cursor-pointer'}>
                        <HugeiconsIcon icon={Pin02Icon} />
                        Pin
                    </ContextMenuItem>
                    <ContextMenuItem className={'md:p-3 cursor-pointer'}>
                        <HugeiconsIcon icon={BellOffIcon} />
                        Mute
                    </ContextMenuItem>
                    {/* <ContextMenuSub>
                        <ContextMenuSubTrigger>More Tools</ContextMenuSubTrigger>
                        <ContextMenuSubContent className="w-44">
                            <ContextMenuGroup>
                                <ContextMenuItem>Save Page...</ContextMenuItem>
                                <ContextMenuItem>Create Shortcut...</ContextMenuItem>
                                <ContextMenuItem>Name Window...</ContextMenuItem>
                            </ContextMenuGroup>
                            <ContextMenuSeparator />
                            <ContextMenuGroup>
                                <ContextMenuItem>Developer Tools</ContextMenuItem>
                            </ContextMenuGroup>
                            <ContextMenuSeparator />
                            <ContextMenuGroup>
                                <ContextMenuItem variant="destructive">Delete</ContextMenuItem>
                            </ContextMenuGroup>
                        </ContextMenuSubContent>
                    </ContextMenuSub> */}
                </ContextMenuGroup>
                <ContextMenuSeparator />
                <ContextMenuGroup>
                    <ContextMenuItem variant="destructive" className={'md:p-3 cursor-pointer'}>
                        <HugeiconsIcon icon={Delete02Icon} />
                        <span>Delete conversation</span>
                    </ContextMenuItem>
                </ContextMenuGroup>
            </ContextMenuContent>
        </ContextMenu>
    )
}
