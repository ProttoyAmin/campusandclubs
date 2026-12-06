import ChatsLayout from "./chats-layout";

// Chat socket events (chat:message, chat:start, chat:message:seen) are handled
// globally in src/realtime/use-global-socket-events.ts so they also arrive
// when the user is on another page.
const ChatsShell = () => {
    return <ChatsLayout />;
};

export default ChatsShell
