import { z } from "zod";
import { PrivacyOptions, ScopeOptions, AccessOptions } from "./enums";

/**
 * Which access each privacy allows. Mirrors `_ALLOWED_ACCESS` in
 * backend/api/apps/clubs/models/club/club.py; change both together.
 */
export const ALLOWED_ACCESS_BY_PRIVACY = {
  public: ["instant", "application"],
  private: ["application", "invite_only"],
  secret: ["invite_only"],
} as const satisfies Record<(typeof PrivacyOptions)[number], readonly (typeof AccessOptions)[number][]>;

const ACCESS_RULE_MESSAGES: Record<(typeof PrivacyOptions)[number], string> = {
  public: "Public clubs can use instant or application access.",
  private: "Private clubs must use application or invite-only access.",
  secret: "Secret clubs must be invite-only.",
};

export const ApplicationDecisionOptions = ["manual", "auto_accept"] as const;

/**
 * GET/PATCH /clubs/:id/settings/joining/: who sees the club, who can join,
 * how they join, the application options and leaving, saved together.
 */
export const clubJoiningSchema = z
  .object({
    privacy: z.enum(PrivacyOptions),
    scope: z.enum(ScopeOptions),
    access: z.enum(AccessOptions),
    /** These apply while access is "application". */
    application_decision: z.enum(ApplicationDecisionOptions),
    allow_reapplication: z.boolean(),
    requires_interview: z.boolean(),
    /** Members ask to leave and reviewers decide. */
    leave_application: z.boolean(),
  })
  .superRefine((data, ctx) => {
    const allowed: readonly string[] = ALLOWED_ACCESS_BY_PRIVACY[data.privacy];
    if (!allowed.includes(data.access)) {
      ctx.addIssue({
        code: "custom",
        message: ACCESS_RULE_MESSAGES[data.privacy],
        path: ["access"],
      });
    }
  });

export type ClubJoiningValues = z.infer<typeof clubJoiningSchema>;
