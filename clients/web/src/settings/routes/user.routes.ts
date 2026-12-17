export const userRoutes = {
  private: {
    me: "/me/",
    profile: {
      username: "/@/:username/",
      posts: {
        list: "/@/:username/posts/",
        detail: "/@/:username/posts/:postId/",
        /** Who liked / reposted / quoted it; :tab is likes | reposts | quotes. */
        activity: "/@/:username/posts/:postId/activity/:tab/",
      },
      reels: "/@/:username/reels/",
      reposts: "/@/:username/reposts/",
      media: "/@/:username/media/",
    },
    settings: {
      base: "/@/u/:username/settings/",
      account: "/@/u/:username/settings/account/",
      affilications: "/@/u/:username/settings/affilications/",
      privacy: "/@/u/:username/settings/privacy/",
    },
  },
  public: {
    profile: "/@/:username/",
  },
} as const;
