/**
 * Club feature: every write (create / update / delete) in one place.
 *
 * Each hook owns its `mutationFn` AND the query keys it invalidates
 * (see ../queries/keys.ts), and uses the app's QueryClient via
 * `useQueryClient()`. Components add their own UI reactions (toast, navigate,
 * close dialog) through the optional `overrides` argument or `mutate(vars, { onSuccess })`.
 *
 * MIGRATION TRACK — old hook (still in ../hooks, still used) -> new hook -> callers
 * Nothing below has been switched yet; move one caller at a time.
 *
 *  useClubs().create                         -> useCreateClubMutation
 *      components/header.tsx, components/sidebar.tsx, shared/components/app-sidebar.tsx
 *  useUpdateClub(slug).update(id)            -> useUpdateClubMutation(id, slug)
 *      features/club/pages/private/config-club/settings-page.tsx
 *  useUpdateClub(slug).updatePrivacyJoinMode -> useUpdateClubPrivacyMutation(id, slug)
 *      DONE (c-settings/privacy.tsx); old hook removed
 *  useUpdateClub(slug).updateScope           -> useUpdateClubScopeMutation(id, slug)
 *      (no caller found)
 *  useUpdateClub(slug).leave(id)             -> useLeaveClubMutation(id, slug)
 *      features/club/components/layout/layout-header.tsx
 *  useJoin(id, slug)                         -> useJoinClubMutation(id, slug)
 *      layouts/club/shell.tsx
 *  useApplyToClub(id, slug)                  -> useApplyToClubMutation(id, slug)
 *      features/club/components/club/club-apply-dialog.tsx
 *  useWithdraw(id, applicationId, slug)      -> useWithdrawApplicationMutation(id, slug), mutate(applicationId)
 *      features/club/components/club/club-withdraw-dialog.tsx
 *  useClubInvites(id).createInvite           -> useCreateInviteMutation(id)
 *  useClubInvites(id).removeInvite           -> useRemoveInviteMutation(id)
 *      features/club/pages/private/config-club/invite/index.tsx
 *  useClubInvites(id).acceptInvite,
 *  useInvite(code).acceptInvite(clubId)      -> useAcceptInviteMutation(clubId), mutate(code)
 *      features/club/pages/public/invitation-page.tsx
 *  useCreateRole / useUpdateRole            -> useCreateRoleMutation / useUpdateRoleMutation
 *      DONE (layouts/club/club-config/role-layout.tsx); old hooks removed
 *  (none)                                    -> useAssignRoleMutation(clubId, roleId, slug)
 *  useApplication(clubId).approve(id)        -> useApproveApplicationMutation(clubId), mutate(id)
 *  useApplication(clubId).reject(id)         -> useRejectApplicationMutation(clubId), mutate(id)
 *      features/club/components/club/application-card.tsx
 *  useApplicationBulkActions(clubId).*       -> useBulkApprove/RejectApplicationsMutation(clubId)
 *      features/club/pages/private/config-club/submissions/index.tsx
 *  useApplication(clubId).createApplicationForm() -> useCreateApplicationFormMutation(clubId)
 *      features/club/pages/private/config-club/submissions/submission-form.tsx
 *
 * Once every caller has moved, delete the mutation parts of ../hooks so they
 * only hold reads (useQuery).
 */
export * from "./club.mutations";
export * from "./invite.mutations";
export * from "./role.mutations";
export * from "./application.mutations";
export * from "./admin.mutations";
export * from "./email.mutations";
