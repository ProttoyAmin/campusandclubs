import type { ReactNode } from "react";
import { isRouteActive } from "@/utils/route";
import type { MenuItemType } from "./types";

export type DynamicMenuOptions = {
    id: string | number;
    label: string;
    /** Concrete URL, already built with its params (e.g. via `paths.*`). */
    path: string;
    icon?: ReactNode;
    iconActive?: ReactNode;
    description?: string;
    /**
     * Whether only the exact path counts as active. Default false, so the
     * item stays highlighted on its nested pages too.
     */
    end?: boolean;
};

/**
 * The single builder for menus generated from data (the user's clubs in the
 * sidebar, a club's roles, ...). Static menus are declared in the files next
 * to this one instead.
 */
export function dynamicMenu({ id, label, path, icon, iconActive, description, end = false }: DynamicMenuOptions): MenuItemType[] {
    return [
        {
            id,
            label,
            icon,
            iconActive,
            description,
            link: () => path,
            isActive: (currentPath) => isRouteActive(path, currentPath, end),
        },
    ];
}
