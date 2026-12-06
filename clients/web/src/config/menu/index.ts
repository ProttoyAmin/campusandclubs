/**
 * Every menu in the app. Import from "@/config/menu", never from a file.
 *
 *   types.ts            MenuItemType
 *   dynamic-menu.tsx    dynamicMenu(): menus built from data
 *   app/main-menu       main navigation + settings shortcut
 *   user/profile-menu   tabs on a user profile
 *   user/settings-menu  /settings sections and their sub-menus
 *   club/profile-menu   tabs on a club page
 *   club/config-menu    /clubs/:slug/config sections and their sub-menus
 */
export type { MenuItemType, MenuFactory } from "./types";
export { dynamicMenu, type DynamicMenuOptions } from "./dynamic-menu";
export { mainMenu, settingsShortcutMenu } from "./app/main-menu";
export { userProfileMenu } from "./user/profile-menu";
export {
  userSettingsMenu,
  userAccountSettingsMenu,
  userPrivacySettingsMenu,
} from "./user/settings-menu";
export { clubProfileMenu } from "./club/profile-menu";
export {
  clubConfigMenu,
  clubConfigSettingsMenu,
  clubConfigRequestsMenu,
  clubConfigRoleMenu,
} from "./club/config-menu";
