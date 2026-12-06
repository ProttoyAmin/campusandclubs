/**
 * App-wide navigation: the main sidebar (desktop), the bottom bar (mobile)
 * and the settings shortcut in the sidebar dropdown.
 */
import { paths, routes } from "@/settings/routes";
import { isRouteActive } from "@/utils/route";
import { HugeiconsIcon } from "@hugeicons/react";
import { BellRingIcon, Home01Icon, MessageCircleIcon, UserRoundIcon } from "@hugeicons/core-free-icons";
import { House } from "lucide-react";
import type { MenuItemType } from "../types";

export const mainMenu = (username: string): MenuItemType[] => [
  {
    id: 1,
    label: "Home",
    icon: <HugeiconsIcon icon={Home01Icon} size={20} />,
    iconActive: <HugeiconsIcon icon={Home01Icon} size={20} color="currentColor" strokeWidth={2} stroke="currentColor" fill="currentColor" />,
    link: () => paths.public.home,
    isActive: (currentPath) => isRouteActive(routes.home, currentPath),
  },
  {
    id: 2,
    label: "Profile",
    icon: <HugeiconsIcon icon={UserRoundIcon} size={20} />,
    iconActive: <HugeiconsIcon icon={UserRoundIcon} size={20} color="currentColor" stroke="currentColor" fill="currentColor" />,
    link: () => paths.private.user.profile(username),
    isActive: (currentPath) =>
      isRouteActive(routes.user.public.profile, currentPath) &&
      currentPath === `/@/${username}`,
  },
  {
    id: 3,
    label: "Chats",
    icon: <HugeiconsIcon icon={MessageCircleIcon} size={20} />,
    iconActive: <HugeiconsIcon icon={MessageCircleIcon} size={20} color="currentColor" strokeWidth={2} stroke="currentColor" fill="currentColor" />,
    link: () => paths.private.chat.chats,
    isActive: (currentPath) => isRouteActive(routes.chat.chats, currentPath),
  },
  {
    id: 4,
    label: "Notifications",
    icon: <HugeiconsIcon icon={BellRingIcon} size={20} />,
    iconActive: <HugeiconsIcon icon={BellRingIcon} size={20} color="currentColor" stroke="currentColor" fill="currentColor" />,
    link: () => paths.private.notification.base,
    isActive: (currentPath) => isRouteActive(routes.notification.base, currentPath),
  },
];

/** The "Settings" entry in the sidebar dropdown. */
export const settingsShortcutMenu = (): MenuItemType[] => [
  {
    id: 1,
    label: "Settings",
    icon: <House size={18} />,
    iconActive: <House size={18} fill="currentColor" stroke="currentColor" />,
    link: () => routes.settings.account.base,
    isActive: (currentPath) => isRouteActive(routes.settings.account.base, currentPath),
  },
];
