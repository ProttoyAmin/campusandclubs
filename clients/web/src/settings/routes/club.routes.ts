export const clubRoutes = {
  private: {
    list: "/clubs/",
    posts: "/clubs/:slug/posts/",
    media: "/clubs/:slug/media/",
    memberDetail: "/clubs/:slug/members/:username/",
    create: "/clubs/create/",
    config: {
      base: "/clubs/:slug/config/",
      info: "/clubs/:slug/config/info/",
      permissions: "/clubs/:slug/config/permissions/",
      roles: "/clubs/:slug/config/roles/",
      roleDetails: "/clubs/:slug/config/roles/details",
      roleId: "/clubs/:slug/config/roles/details/:roleId",
      roleMembers: "/clubs/:slug/config/roles/details/:roleId/members/",
      rolePermissions: "/clubs/:slug/config/roles/details/:roleId/permissions/",
      members: "/clubs/:slug/config/members/",
      emails: "/clubs/:slug/config/emails/",
      requests: {
        base: "/clubs/:slug/config/requests/",
        approved: "/clubs/:slug/config/requests/approved/",
        pendings: "/clubs/:slug/config/requests/pendings/",
        rejected: "/clubs/:slug/config/requests/rejected/",
      },
      submissions: {
        base: "/clubs/:slug/config/submissions/",
        form: "/clubs/:slug/config/submissions/form/",
        leaves: "/clubs/:slug/config/submissions/leave-applications/",
      },
      settings: {
        base: "/clubs/:slug/config/settings/",
        privacy: "/clubs/:slug/config/settings/privacy/",
        scope: "/clubs/:slug/config/settings/scope/",
        preferences: "/clubs/:slug/config/settings/preferences/",
        profile: "/clubs/:slug/config/settings/profile/",
        status: "/clubs/:slug/config/settings/status/",
        media: "/clubs/:slug/config/settings/media/",
        bans: "/clubs/:slug/config/settings/banned-members/",
      },
      invites: {
        base: "/clubs/:slug/config/invites/",
        accept: "/invitation/:invite_code/",
      }
    },
  },
  public: {
    base: "/clubs/:slug/",
  },
} as const;
