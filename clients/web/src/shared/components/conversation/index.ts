/**
 * Conversation UI kit: bubbles, reactions, message menus, inline edit and the
 * timeline. Feature-agnostic; DMs (features/chat) use it today, and club
 * zones / event chats can use it the same way:
 *
 *   1. map your data to ConversationMessage (or use a type with those fields)
 *   2. build a MessageActionsModel per message from your own mutations
 *      (see features/chat/components/message/use-message-actions.ts)
 *   3. render <MessageTimeline renderMessage={(m, isOwn) => <MessageRow ... />} />
 *
 * Menus are described with MenuSection (shared/components/action-menu.tsx),
 * which renders as a context menu or a dropdown from the same data.
 */
export * from "./types";
export * from "./utils";
export * from "./reaction-bar";
export * from "./reaction-chips";
export * from "./media-grid";
export * from "./message-context-menu";
export * from "./message-hover-actions";
export * from "./inline-editor";
export * from "./message-row";
export * from "./message-group";
export * from "./message-timeline";
