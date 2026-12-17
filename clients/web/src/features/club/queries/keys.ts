/**
 * Every query key the club feature reads.
 *
 * These match the keys the current `useQuery` calls in `hooks/` already use,
 * byte for byte, so invalidating through these hits the live caches. When a
 * key changes, change it here and in the query that reads it.
 *
 * Note the mix that exists today: the club detail is keyed by slug, but
 * invites by club id, and a single role by `[clubId, roleId]` with no prefix.
 * Unifying them is a later cleanup (it must change reads and writes together).
 */
export const clubKeys = {
    /** useGetClubs */
    list: () => ["clubs"] as const,
    /** useClub(slug); also the prefix of posts and roles for that slug */
    detail: (slug: string) => ["club", slug] as const,
    /** useClubInfo(slug).getRoles */
    roles: (slug: string) => ["club", slug, "roles"] as const,
    /** useRole(clubId, roleId) */
    role: (clubId: string, roleId: string) => [clubId, roleId] as const,
    /** useClubInvites(clubId) */
    invites: (clubId: string) => ["club", clubId, "invites"] as const,
    /** useInvite(code) */
    invite: (code: string) => ["invite", code] as const,
    /** useApplications(clubId) */
    applications: (clubId: string) => ["applications", clubId] as const,
    /** useApplication(clubId).application(applicationId) */
    application: (clubId: string, applicationId: string) =>
        ["application", clubId, applicationId] as const,
    /** useApplication(clubId).applicationForms */
    applicationForms: (clubId: string) => ["application_forms", clubId] as const,
    /** useMembers(clubId) */
    members: (clubId: string) => ["members", clubId] as const,
    /** useClubSettings(clubId); prefix of the preferences key */
    settings: (clubId: string) => ["club", clubId, "settings"] as const,
    preferences: (clubId: string) => ["club", clubId, "settings", "preferences"] as const,
    modules: (clubId: string) => ["club", clubId, "settings", "modules"] as const,
    joining: (clubId: string) => ["club", clubId, "settings", "joining"] as const,
    /** useClubUnits(clubId); prefix of every unit read */
    units: (clubId: string) => ["club", clubId, "units"] as const,
    unitList: (clubId: string, archived: boolean) => ["club", clubId, "units", "list", archived] as const,
    /** useUnitMembers(clubId, unitId) */
    unitMembers: (clubId: string, unitId: number) => ["club", clubId, "units", unitId, "members"] as const,
    /** useSanctions(clubId, filters) */
    sanctions: (clubId: string) => ["club", clubId, "sanctions"] as const,
    /** useMySanctions(clubId) */
    mySanctions: (clubId: string) => ["club", clubId, "sanctions", "me"] as const,
    /** useLeaveApplications(clubId, status) */
    leaveApplications: (clubId: string) => ["club", clubId, "leave-applications"] as const,
    /** useMemberDetail(clubId, username) */
    memberDetail: (clubId: string, username: string) => ["club", clubId, "members", username] as const,
    /** Prefix of every club email read: invalidate it after a send. */
    emails: (slug: string) => ["club", slug, "emails"] as const,
    /** useClubEmails(slug, params) */
    emailList: (slug: string, params: object) => ["club", slug, "emails", "list", params] as const,
    /** useClubEmail(slug, emailId) */
    email: (slug: string, emailId: string) => ["club", slug, "emails", "detail", emailId] as const,
    /** useClubEmailStats(slug) */
    emailStats: (slug: string) => ["club", slug, "emails", "stats"] as const,
    /** useClubEmailPreview(slug, draft) */
    emailPreview: (slug: string, subject: string, body: string) =>
        ["club", slug, "emails", "preview", subject, body] as const,
};

/** Keys owned by other features that club writes affect. */
export const externalKeys = {
    /** Current user; a prefix of ["me", "clubs"], so their clubs list refreshes too. */
    me: () => ["me"] as const,
};
