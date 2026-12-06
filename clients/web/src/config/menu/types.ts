import type { ReactNode } from "react";

/** One entry in any menu (sidebar, bottom bar, tabs, list menus). */
export type MenuItemType = {
    id: number | string;
    label: string;
    icon?: ReactNode;
    description?: string;
    iconActive?: ReactNode | ((icon: string) => ReactNode);
    link: string | ((id: string) => string);
    isActive: (currentPath: string) => boolean;
};

/** A menu is a function so it can take params (slug, username, ...). */
export type MenuFactory<TArgs extends unknown[] = []> = (...args: TArgs) => MenuItemType[];
