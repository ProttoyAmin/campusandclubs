/** Tabs on a club's public page (/clubs/:slug/). */
import { paths, routes } from "@/settings/routes";
import { isRouteActive } from "@/utils/route";
import type { MenuItemType } from "../types";

export const clubProfileMenu = (slug: string): MenuItemType[] => [
  {
    id: 1,
    label: "Feed",
    link: () => paths.public.club.slug(slug),
    isActive: (currentPath) => isRouteActive(routes.club.public.base, currentPath),
  },
  {
    id: 2,
    label: "Media",
    link: () => paths.private.club.media(slug),
    isActive: (currentPath) => isRouteActive(routes.club.private.media, currentPath),
  },
];
