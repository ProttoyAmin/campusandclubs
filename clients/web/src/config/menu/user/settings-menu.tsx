/**
 * The user's own settings (/settings/...): the top-level sections, then one
 * menu per section page.
 */
import { paths, routes } from "@/settings/routes";
import { isRouteActive } from "@/utils/route";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  Key01Icon,
  Link04Icon,
  Settings02Icon,
  Mail01Icon,
  MessagesSquare,
  SquareLock01Icon,
  ThreeDScaleIcon,
  UserRemove01FreeIcons,
  UserRoundPenIcon,
} from "@hugeicons/core-free-icons";
import type { MenuItemType } from "../types";

/** Sections of /settings/ (sidebar of the settings layout). */
export const userSettingsMenu = (): MenuItemType[] => [
  {
    id: 1,
    label: "Accounts",
    icon: <HugeiconsIcon icon={UserRoundPenIcon} size={18} />,
    iconActive: <HugeiconsIcon icon={UserRoundPenIcon} size={18} />,
    description: "Manage your account settings",
    link: () => paths.private.settings.account.base,
    isActive: (currentPath) => isRouteActive(routes.settings.account.base, currentPath),
  },
  {
    id: 2,
    label: "Privacy",
    icon: <HugeiconsIcon icon={SquareLock01Icon} size={18} />,
    iconActive: <HugeiconsIcon icon={SquareLock01Icon} size={18} />,
    description: "Manage your privacy settings",
    link: () => paths.private.settings.privacy.base,
    isActive: (currentPath) => isRouteActive(routes.settings.privacy.base, currentPath),
  },
  {
    id: 3,
    label: "Affiliations",
    icon: <HugeiconsIcon icon={ThreeDScaleIcon} size={18} />,
    iconActive: <HugeiconsIcon icon={ThreeDScaleIcon} size={18} />,
    description: "Manage your affiliations",
    link: () => paths.private.settings.affiliations,
    isActive: (currentPath) => isRouteActive(routes.settings.affiliations, currentPath),
  },
];

/** /settings/account/ */
export const userAccountSettingsMenu = (): MenuItemType[] => [
  {
    id: 1,
    label: "Emails",
    description: "Manage emails in one place",
    icon: <HugeiconsIcon icon={Mail01Icon} />,
    iconActive: <HugeiconsIcon icon={Mail01Icon} />,
    link: () => routes.settings.account.email,
    isActive: (currentPath) => isRouteActive(routes.settings.account.email, currentPath),
  },
  {
    id: 2,
    label: "Password & Security",
    icon: <HugeiconsIcon icon={Key01Icon} />,
    iconActive: <HugeiconsIcon icon={Key01Icon} />,
    link: () => routes.settings.account.password,
    isActive: (currentPath) => isRouteActive(routes.settings.account.password, currentPath),
  },
  {
    id: 3,
    label: "Sessions & Devices",
    icon: <HugeiconsIcon icon={Key01Icon} />,
    iconActive: <HugeiconsIcon icon={Key01Icon} />,
    link: () => routes.settings.account.sessions,
    isActive: (currentPath) => isRouteActive(routes.settings.account.sessions, currentPath),
  },
  {
    id: 4,
    label: "Connected accounts",
    description: "Sign in with Google",
    icon: <HugeiconsIcon icon={Link04Icon} />,
    iconActive: <HugeiconsIcon icon={Link04Icon} />,
    link: () => routes.settings.account.connections,
    isActive: (currentPath) => isRouteActive(routes.settings.account.connections, currentPath),
  },
  {
    id: 5,
    label: "Preferences",
    description: "Search visibility and who sees new posts",
    icon: <HugeiconsIcon icon={Settings02Icon} />,
    iconActive: <HugeiconsIcon icon={Settings02Icon} />,
    link: () => routes.settings.account.preference,
    isActive: (currentPath) => isRouteActive(routes.settings.account.preference, currentPath),
  },
];

/** /settings/privacy/ */
export const userPrivacySettingsMenu = (): MenuItemType[] => [
  {
    id: 1,
    label: "Private Profile",
    icon: <HugeiconsIcon icon={SquareLock01Icon} size={18} />,
    iconActive: <HugeiconsIcon icon={SquareLock01Icon} size={18} />,
    link: () => routes.settings.privacy.account,
    isActive: (currentPath) => isRouteActive(routes.settings.privacy.account, currentPath),
  },
  {
    id: 2,
    label: "Online Status",
    icon: <HugeiconsIcon icon={Key01Icon} />,
    iconActive: <HugeiconsIcon icon={Key01Icon} />,
    link: () => routes.settings.privacy.onlineStatus,
    isActive: (currentPath) => isRouteActive(routes.settings.privacy.onlineStatus, currentPath),
  },
  {
    id: 3,
    label: "Messages",
    icon: <HugeiconsIcon icon={MessagesSquare} size={18} />,
    iconActive: <HugeiconsIcon icon={MessagesSquare} size={18} />,
    link: () => routes.settings.privacy.messages,
    isActive: (currentPath) => isRouteActive(routes.settings.privacy.messages, currentPath),
  },
  {
    id: 4,
    label: "Blocked profiles",
    icon: <HugeiconsIcon icon={UserRemove01FreeIcons} size={18} />,
    iconActive: <HugeiconsIcon icon={UserRemove01FreeIcons} size={18} />,
    link: () => routes.settings.privacy.blockedUsers,
    isActive: (currentPath) => isRouteActive(routes.settings.privacy.blockedUsers, currentPath),
  },
];
