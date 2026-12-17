/** Tabs on a user's profile page. */
import { paths, routes } from "@/settings/routes";
import { isRouteActive } from "@/utils/route";
import type { MenuItemType } from "../types";

export const userProfileMenu = (username: string): MenuItemType[] => [
  {
    id: 1,
    label: "Posts",
    link: () => paths.private.user.profile(username),
    isActive: (currentPath) => isRouteActive(routes.user.private.profile.username, currentPath),
  },
  {
    id: 2,
    label: "Media",
    link: () => paths.private.user.media(username),
    isActive: (currentPath) => isRouteActive(routes.user.private.profile.media, currentPath),
  },
  {
    id: 3,
    label: "Reposts",
    link: () => paths.private.user.reposts(username),
    isActive: (currentPath) => isRouteActive(routes.user.private.profile.reposts, currentPath),
  },
  // {
  //   id: 4,
  //   label: "Saved",
  //   // TODO: no saved route yet; points at reposts like before.
  //   link: () => paths.private.user.reposts(username),
  //   isActive: (currentPath) => isRouteActive(routes.user.private.profile.reposts, currentPath),
  // },
];
