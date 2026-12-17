import { routes } from "./__main__";
import { generateRouteFromPath } from "./utils";

export const paths = {
  private: {
    user: {
      me: routes.user.private.me,
      profile: (username: string) =>
        generateRouteFromPath(routes.user.private.profile.username, {
          username,
        }),
      posts: {
        list: (username: string) =>
          generateRouteFromPath(routes.user.private.profile.posts.list, {
            username,
          }),
        detail: (username: string, postId: string) =>
          generateRouteFromPath(routes.user.private.profile.posts.detail, {
            username,
            postId,
          }),
        activity: (
          username: string,
          postId: string,
          tab: "likes" | "reposts" | "quotes" = "likes",
        ) =>
          generateRouteFromPath(routes.user.private.profile.posts.activity, {
            username,
            postId,
            tab,
          }),
      },
      reels: (username: string) =>
        generateRouteFromPath(routes.user.private.profile.reels, {
          username,
        }),
      reposts: (username: string) =>
        generateRouteFromPath(routes.user.private.profile.reposts, {
          username,
        }),

      media: (username: string) =>
        generateRouteFromPath(routes.user.private.profile.media, {
          username,
        }),

      settings: {
        base: (username: string) =>
          generateRouteFromPath(routes.user.private.settings.base, {
            username,
          }),
        account: (username: string) =>
          generateRouteFromPath(routes.user.private.settings.account, {
            username,
          }),

        affilications: (username: string) =>
          generateRouteFromPath(routes.user.private.settings.affilications, {
            username,
          }),

        privacy: (username: string) =>
          generateRouteFromPath(routes.user.private.settings.privacy, {
            username,
          }),
      },
    },

    settings: {
      base: routes.settings.base,
      account: routes.settings.account,
      sessions: routes.settings.account.sessions,
      privacy: {
        base: routes.settings.privacy.base,
        account: routes.settings.privacy.account,
        messages: routes.settings.privacy.messages,
        onlineStatus: routes.settings.privacy.onlineStatus,
        blockedUsers: routes.settings.privacy.blockedUsers,
      },
      affiliations: routes.settings.affiliations,
    },

    activity: {
      base: routes.activity.base,
      follows: routes.activity.follows,
      likes: routes.activity.likes,
      replies: routes.activity.comments,
    },

    notification: {
      base: routes.notification.base,
      unread: routes.notification.unread,
      read: routes.notification.read,
      requests: {
        base: routes.notification.requests.base,
      },
      clubs: routes.notification.clubs,
      likes: routes.notification.likes,
      comments: routes.notification.comments,
      mentions: routes.notification.mentions,
    },

    club: {
      list: routes.club.private.list,
      create: routes.club.private.create,
      invites: {
        base: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.invites.base, {
            slug,
          }),
        accept: (inviteCode: string) =>
          generateRouteFromPath(routes.club.private.config.invites.accept, {
            invite_code: inviteCode,
          }),
      },
      posts: (slug: string) =>
        generateRouteFromPath(routes.club.private.posts, {
          slug,
        }),
      media: (slug: string) =>
        generateRouteFromPath(routes.club.private.media, {
          slug,
        }),
      config: (slug: string) =>
        generateRouteFromPath(routes.club.private.config.base, {
          slug,
        }),
      info: (slug: string) =>
        generateRouteFromPath(routes.club.private.config.info, {
          slug,
        }),
      roles: (slug: string) =>
        generateRouteFromPath(routes.club.private.config.roles, {
          slug,
        }),
      roleDetail: (roleId: string, slug: string) =>
        generateRouteFromPath(routes.club.private.config.roleId, {
          roleId: roleId,
          slug: slug,
        }),
      roleMembers: (roleId: string, slug: string) =>
        generateRouteFromPath(routes.club.private.config.roleMembers, {
          roleId: roleId,
          slug: slug,
        }),
      rolePermissions: (roleId: string, slug: string) =>
        generateRouteFromPath(routes.club.private.config.rolePermissions, {
          roleId: roleId,
          slug: slug,
        }),
      permissions: (slug: string) =>
        generateRouteFromPath(routes.club.private.config.permissions, {
          slug,
        }),
      members: (slug: string) =>
        generateRouteFromPath(routes.club.private.config.members, {
          slug,
        }),
      emails: (slug: string) =>
        generateRouteFromPath(routes.club.private.config.emails, {
          slug,
        }),
      units: (slug: string) =>
        generateRouteFromPath(routes.club.private.config.units, {
          slug,
        }),

      submissions: {
        base: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.submissions.base, {
            slug
          }),
        form: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.submissions.form, {
            slug
          }),
        leaves: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.submissions.leaves, {
            slug,
          }),
      },

      requests: {
        base: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.requests.base, {
            slug,
          }),
        approved: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.requests.approved, {
            slug,
          }),
        pendings: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.requests.pendings, {
            slug,
          }),
        rejected: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.requests.rejected, {
            slug,
          }),
      },
      settings: {
        base: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.base, {
            slug,
          }),
        joining: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.joining, {
            slug,
          }),
        preferences: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.preferences, {
            slug,
          }),
        modules: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.modules, {
            slug,
          }),
        profile: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.profile, {
            slug,
          }),
        status: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.status, {
            slug,
          }),
        media: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.media, {
            slug,
          }),
        bans: (slug: string) =>
          generateRouteFromPath(routes.club.private.config.settings.bans, {
            slug,
          }),
      },

    },

    chat: {
      chats: routes.chat.chats,
      requests: routes.chat.requests,
      archived: routes.chat.archived,
      new: routes.chat.new,
      requestInbox: (id: string) =>
        generateRouteFromPath(routes.chat.requestInbox, {
          id,
        }),
      archivedInbox: (id: string) =>
        generateRouteFromPath(routes.chat.archivedInbox, {
          id,
        }),
      /** The conversation URL for a chat opened from a given list. */
      folderInbox: (folder: "inbox" | "requests" | "archived", id: string) =>
        generateRouteFromPath(
          folder === "requests" ? routes.chat.requestInbox : folder === "archived" ? routes.chat.archivedInbox : routes.chat.inbox,
          { id },
        ),
      inbox: (id: string) =>
        generateRouteFromPath(routes.chat.inbox, {
          id,
        }),
      info: (id: string) =>
        generateRouteFromPath(routes.chat.info, {
          id,
        }),

      media: (id: string) =>
        generateRouteFromPath(routes.chat.media, {
          id,
        }),

      members: (id: string) =>
        generateRouteFromPath(routes.chat.members, {
          id,
        }),

      settings: (id: string) =>
        generateRouteFromPath(routes.chat.settings, {
          id,
        }),
    },

  },

  public: {
    home: routes.home,
    auth: {
      signIn: routes.auth.public.sign_in,
      signUp: routes.auth.public.sign_up,
      loginCode: routes.auth.public.login_code,
      forgotPassword: routes.auth.public.forgot_password,
      verifyCode: (flow: string) =>
        generateRouteFromPath(routes.auth.public.verify_code, { flow }),
      resetPassword: routes.auth.public.reset_password,
      socialCallback: routes.auth.public.social_callback,
      providerSignup: routes.auth.public.provider_signup,
      twoFactor: routes.auth.public.two_factor,
    },

    club: {
      slug: (slug: string) =>
        generateRouteFromPath(routes.club.public.base, {
          slug,
        }),
    },
  },
} as const;
