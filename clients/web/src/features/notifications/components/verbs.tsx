/**
 * Verb registry: how each verb looks. The backend sends the sentence
 * (`message`), so a verb only adds an icon and, optionally, something under
 * the message (`Extra`). A verb missing here still renders with the default.
 */
import type { ComponentType } from "react";
import {
    AtIcon,
    Comment01Icon,
    FavouriteIcon,
    Notification01Icon,
    RepeatIcon,
    Share01Icon,
    UserAdd01Icon,
    UserCheck01Icon,
    UserGroupIcon,
} from "@hugeicons/core-free-icons";
import type { Notification, NotificationVerb } from "../types";
import FollowRequestActions from "./extras/follow-request-actions";
import TargetPreview from "./extras/target-preview";

type IconData = typeof Notification01Icon;

export type VerbView = {
    icon: IconData;
    /** Tailwind text colour for the small icon badge. */
    tone: string;
    Extra?: ComponentType<{ notification: Notification }>;
};

const DEFAULT: VerbView = { icon: Notification01Icon, tone: "text-muted-foreground" };
const CLUB: VerbView = { icon: UserGroupIcon, tone: "text-primary" };

const VIEWS: Partial<Record<NotificationVerb, VerbView>> = {
    like: { icon: FavouriteIcon, tone: "text-rose-500", Extra: TargetPreview },
    post_like: { icon: FavouriteIcon, tone: "text-rose-500", Extra: TargetPreview },
    comment: { icon: Comment01Icon, tone: "text-sky-500", Extra: TargetPreview },
    reply: { icon: Comment01Icon, tone: "text-sky-500", Extra: TargetPreview },
    mention: { icon: AtIcon, tone: "text-violet-500", Extra: TargetPreview },
    share: { icon: Share01Icon, tone: "text-emerald-500" },
    repost: { icon: RepeatIcon, tone: "text-emerald-500" },
    post: { icon: Notification01Icon, tone: "text-primary", Extra: TargetPreview },
    follow_request: { icon: UserAdd01Icon, tone: "text-primary", Extra: FollowRequestActions },
    follow_accept: { icon: UserCheck01Icon, tone: "text-primary" },
    new_follower: { icon: UserAdd01Icon, tone: "text-primary" },
};

export function verbView(verb: NotificationVerb): VerbView {
    if (VIEWS[verb]) return VIEWS[verb]!;
    return verb.startsWith("club_") ? CLUB : DEFAULT;
}
