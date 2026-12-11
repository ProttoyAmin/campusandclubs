/**
 * One description of a menu, rendered as either a context menu (right click /
 * long press) or a dropdown menu. Build the sections once (e.g. in a
 * use-*-actions hook) and hand them to whichever renderer fits the trigger.
 */
import type { ReactNode } from "react";
import { HugeiconsIcon, type IconSvgElement } from "@hugeicons/react";
import {
    ContextMenuGroup,
    ContextMenuItem,
    ContextMenuLabel,
    ContextMenuSeparator,
    ContextMenuSub,
    ContextMenuSubContent,
    ContextMenuSubTrigger,
} from "design/components/ui/context-menu";
import {
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuSub,
    DropdownMenuSubContent,
    DropdownMenuSubTrigger,
} from "design/components/ui/dropdown-menu";

export type MenuAction = {
    id: string;
    label: ReactNode;
    icon?: IconSvgElement;
    onSelect?: () => void;
    variant?: "default" | "destructive";
    disabled?: boolean;
    /** Nested items render as a submenu. */
    submenu?: MenuAction[];
};

export type MenuSection = {
    id: string;
    /** Optional non-clickable label above the section (e.g. sent time). */
    label?: ReactNode;
    items: MenuAction[];
};

/** Drop empty sections so separators don't double up. */
export const compactSections = (sections: (MenuSection | false | null | undefined)[]) =>
    sections.filter((s): s is MenuSection => !!s && (s.items.length > 0 || !!s.label));

const ITEM_CLASS = "md:p-2.5 cursor-pointer";

const Icon = ({ icon }: { icon?: IconSvgElement }) =>
    icon ? <HugeiconsIcon icon={icon} className="size-4" /> : null;

export function ContextMenuActions({ sections }: { sections: MenuSection[] }) {
    return (
        <>
            {sections.map((section, i) => (
                <ContextMenuGroup key={section.id}>
                    {i > 0 && <ContextMenuSeparator />}
                    {section.label && (
                        <ContextMenuLabel className="text-xs text-muted-foreground">{section.label}</ContextMenuLabel>
                    )}
                    {section.items.map((item) =>
                        item.submenu ? (
                            <ContextMenuSub key={item.id}>
                                <ContextMenuSubTrigger className={ITEM_CLASS} disabled={item.disabled}>
                                    <Icon icon={item.icon} />
                                    {item.label}
                                </ContextMenuSubTrigger>
                                <ContextMenuSubContent className="bg-background">
                                    {item.submenu.map((sub) => (
                                        <ContextMenuItem
                                            key={sub.id}
                                            className={ITEM_CLASS}
                                            variant={sub.variant}
                                            disabled={sub.disabled}
                                            onClick={sub.onSelect}
                                        >
                                            <Icon icon={sub.icon} />
                                            {sub.label}
                                        </ContextMenuItem>
                                    ))}
                                </ContextMenuSubContent>
                            </ContextMenuSub>
                        ) : (
                            <ContextMenuItem
                                key={item.id}
                                className={ITEM_CLASS}
                                variant={item.variant}
                                disabled={item.disabled}
                                onClick={item.onSelect}
                            >
                                <Icon icon={item.icon} />
                                {item.label}
                            </ContextMenuItem>
                        ),
                    )}
                </ContextMenuGroup>
            ))}
        </>
    );
}

export function DropdownMenuActions({ sections }: { sections: MenuSection[] }) {
    return (
        <>
            {sections.map((section, i) => (
                <DropdownMenuGroup key={section.id}>
                    {i > 0 && <DropdownMenuSeparator />}
                    {section.label && (
                        <DropdownMenuLabel className="text-xs text-muted-foreground">{section.label}</DropdownMenuLabel>
                    )}
                    {section.items.map((item) =>
                        item.submenu ? (
                            <DropdownMenuSub key={item.id}>
                                <DropdownMenuSubTrigger className={ITEM_CLASS} disabled={item.disabled}>
                                    <Icon icon={item.icon} />
                                    {item.label}
                                </DropdownMenuSubTrigger>
                                <DropdownMenuSubContent>
                                    {item.submenu.map((sub) => (
                                        <DropdownMenuItem
                                            key={sub.id}
                                            className={ITEM_CLASS}
                                            variant={sub.variant}
                                            disabled={sub.disabled}
                                            onClick={sub.onSelect}
                                        >
                                            <Icon icon={sub.icon} />
                                            {sub.label}
                                        </DropdownMenuItem>
                                    ))}
                                </DropdownMenuSubContent>
                            </DropdownMenuSub>
                        ) : (
                            <DropdownMenuItem
                                key={item.id}
                                className={ITEM_CLASS}
                                variant={item.variant}
                                disabled={item.disabled}
                                onClick={item.onSelect}
                            >
                                <Icon icon={item.icon} />
                                {item.label}
                            </DropdownMenuItem>
                        ),
                    )}
                </DropdownMenuGroup>
            ))}
        </>
    );
}
