/**
 * Club config area (/clubs/:slug/config/...): the section list, then one
 * menu per section page that has sub-pages.
 *
 * Who sees which section is not decided here: the config layout filters
 * `clubConfigMenu` through `features/club/access` (see sections.ts there).
 */
import { paths, routes } from "@/settings/routes";
import { isRouteActive } from "@/utils/route";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  BubbleChatDelayIcon,
  CheckCheckIcon,
  FileXCornerIcon,
  FolderUploadIcon,
  LockKeyholeIcon,
} from "@hugeicons/core-free-icons";
import {
  BanIcon,
  BlocksIcon,
  FilesIcon,
  MailIcon,
  NetworkIcon,
  IdCardIcon,
  ImageIcon,
  InfoIcon,
  PowerIcon,
  Settings2Icon,
  ShieldCheckIcon,
  SlidersHorizontalIcon,
  Users2Icon,
} from "lucide-react";
import type { MenuItemType } from "../types";

const config = routes.club.private.config;

/** Sections of the config area (sidebar on desktop, list on mobile). */
export const clubConfigMenu = (slug: string): MenuItemType[] => [
  {
    id: 1,
    label: "Info",
    icon: <InfoIcon size={18} />,
    iconActive: <InfoIcon size={18} fill="currentColor" stroke="currentColor" />,
    description: "Club Information",
    link: () => paths.private.club.info(slug),
    isActive: (currentPath) => isRouteActive(config.info, currentPath),
  },
  {
    id: 2,
    label: "Roles & Permissions",
    icon: <ShieldCheckIcon size={18} />,
    iconActive: <ShieldCheckIcon size={18} fill="currentColor" stroke="currentColor" />,
    description: "Roles & Permissions",
    link: () => paths.private.club.roles(slug),
    isActive: (currentPath) => isRouteActive(config.roles, currentPath),
  },
  {
    id: 3,
    label: "Submissions",
    icon: <HugeiconsIcon icon={FolderUploadIcon} size={18} />,
    iconActive: <HugeiconsIcon icon={FolderUploadIcon} size={18} />,
    description: "Submissions",
    link: () => paths.private.club.submissions.base(slug),
    isActive: (currentPath) => isRouteActive(config.submissions.base, currentPath),
  },
  {
    id: 4,
    label: "Invites",
    icon: <FilesIcon size={18} />,
    iconActive: <FilesIcon size={18} fill="currentColor" stroke="currentColor" />,
    description: "Invites",
    link: () => paths.private.club.invites.base(slug),
    isActive: (currentPath) => isRouteActive(config.invites.base, currentPath),
  },
  {
    id: 5,
    label: "Members",
    icon: <Users2Icon size={18} />,
    iconActive: <Users2Icon size={18} fill="currentColor" stroke="currentColor" />,
    description: "Members",
    link: () => paths.private.club.members(slug),
    isActive: (currentPath) => isRouteActive(config.members, currentPath),
  },
  // {
  //   id: 7,
  //   label: "Emails",
  //   icon: <MailIcon size={18} />,
  //   iconActive: <MailIcon size={18} fill="currentColor" stroke="currentColor" />,
  //   description: "Emails sent to members",
  //   link: () => paths.private.club.emails(slug),
  //   isActive: (currentPath) => isRouteActive(config.emails, currentPath),
  // },
  {
    id: 8,
    // Only listed while the Units module is on (see access/sections.ts).
    label: "Units",
    icon: <NetworkIcon size={18} />,
    iconActive: <NetworkIcon size={18} />,
    description: "Departments, teams and their members",
    link: () => paths.private.club.units(slug),
    isActive: (currentPath) => isRouteActive(config.units, currentPath),
  },
  {
    id: 6,
    label: "Settings",
    icon: <Settings2Icon size={18} />,
    iconActive: <Settings2Icon size={18} fill="currentColor" stroke="currentColor" />,
    description: "Settings",
    link: () => paths.private.club.settings.base(slug),
    isActive: (currentPath) => isRouteActive(config.settings.base, currentPath),
  },
];

/** /config/settings/ */
export const clubConfigSettingsMenu = (slug: string): MenuItemType[] => [
  {
    id: 1,
    label: "Joining",
    icon: <HugeiconsIcon icon={LockKeyholeIcon} />,
    description: "Privacy, who can join, access, applications and leaving",
    iconActive: <HugeiconsIcon icon={LockKeyholeIcon} />,
    link: () => paths.private.club.settings.joining(slug),
    isActive: (currentPath) => isRouteActive(config.settings.joining, currentPath),
  },
  {
    id: 2,
    label: "Notifications",
    description: "What the club tells you about",
    icon: <SlidersHorizontalIcon size={18} />,
    iconActive: <SlidersHorizontalIcon size={18} />,
    link: () => paths.private.club.settings.preferences(slug),
    isActive: (currentPath) => isRouteActive(config.settings.preferences, currentPath),
  },
  {
    id: 7,
    label: "Modules",
    description: "Features you add to the club, such as units",
    icon: <BlocksIcon size={18} />,
    iconActive: <BlocksIcon size={18} />,
    link: () => paths.private.club.settings.modules(slug),
    isActive: (currentPath) => isRouteActive(config.settings.modules, currentPath),
  },
  {
    id: 3,
    label: "Profile",
    description: "Name, Avatar, description, and other profile details",
    icon: <IdCardIcon size={18} />,
    iconActive: <IdCardIcon size={18} />,
    link: () => paths.private.club.settings.profile(slug),
    isActive: (currentPath) => isRouteActive(config.settings.profile, currentPath),
  },
  // {
  //   id: 4,
  //   label: "Media",
  //   description: "Avatar, banner, and other media settings.",
  //   icon: <ImageIcon size={18} />,
  //   iconActive: <ImageIcon size={18} />,
  //   link: () => paths.private.club.settings.media(slug),
  //   isActive: (currentPath) => isRouteActive(config.settings.media, currentPath),
  // },
  {
    id: 4,
    label: "Status",
    description: "Manage club status",
    icon: <PowerIcon size={18} />,
    iconActive: <PowerIcon size={18} />,
    link: () => paths.private.club.settings.status(slug),
    isActive: (currentPath) => isRouteActive(config.settings.status, currentPath),
  },
  {
    id: 6,
    label: "Banned Members",
    description: "See banned members",
    icon: <BanIcon size={18} />,
    iconActive: <BanIcon size={18} />,
    link: () => paths.private.club.settings.bans(slug),
    isActive: (currentPath) => isRouteActive(config.settings.bans, currentPath),
  },
];

/** /config/requests/ */
export const clubConfigRequestsMenu = (slug: string): MenuItemType[] => [
  {
    id: 1,
    label: "Pending",
    icon: <HugeiconsIcon icon={BubbleChatDelayIcon} />,
    iconActive: <HugeiconsIcon icon={BubbleChatDelayIcon} />,
    link: () => paths.private.club.requests.pendings(slug),
    isActive: (currentPath) => isRouteActive(config.requests.pendings, currentPath),
  },
  {
    id: 2,
    label: "Approved",
    icon: <HugeiconsIcon icon={CheckCheckIcon} />,
    iconActive: <HugeiconsIcon icon={CheckCheckIcon} />,
    link: () => paths.private.club.requests.approved(slug),
    isActive: (currentPath) => isRouteActive(config.requests.approved, currentPath),
  },
  {
    id: 3,
    label: "Rejected",
    icon: <HugeiconsIcon icon={FileXCornerIcon} />,
    iconActive: <HugeiconsIcon icon={FileXCornerIcon} />,
    link: () => paths.private.club.requests.rejected(slug),
    isActive: (currentPath) => isRouteActive(config.requests.rejected, currentPath),
  },
];

/** Tabs of one role: /config/roles/:roleId/... */
export const clubConfigRoleMenu = (slug: string, roleId: string): MenuItemType[] => [
  {
    id: 1,
    label: "Display",
    link: () => paths.private.club.roleDetail(roleId, slug),
    isActive: (currentPath) => isRouteActive(config.roleId, currentPath),
  },
  {
    id: 2,
    label: "Permissions",
    link: () => paths.private.club.rolePermissions(roleId, slug),
    isActive: (currentPath) => isRouteActive(config.rolePermissions, currentPath),
  },
  {
    id: 3,
    label: "Members",
    link: () => paths.private.club.roleMembers(roleId, slug),
    isActive: (currentPath) => isRouteActive(config.roleMembers, currentPath),
  },
];
