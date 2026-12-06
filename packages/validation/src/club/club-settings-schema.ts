import { z } from "zod";
import type { ClubDetail } from "@campus/api";
import {
  StatusOptions,
  PrivacyOptions,
  ScopeOptions,
  JoinModeOptions,
} from "./enums";

export interface ClubSettingsRequest extends Pick<ClubDetail, "status" | "privacy" | "scope"> {
  access?: "instant" | "application" | "invite_only";
}

export const clubSettingsSchema: z.ZodType<ClubSettingsRequest> = z
  .object({
    status: z.enum(StatusOptions).optional(),
    access: z.enum(JoinModeOptions).optional(),
    privacy: z.enum(PrivacyOptions).optional(),
    scope: z.enum(ScopeOptions).optional(),
  })
  .superRefine((_data, _ctx) => {
    // if (data.privacy === "secret" && data.join_mode !== "invite_only") {
    //   ctx.addIssue({
    //     code: "custom",
    //     message: "Secret clubs must be invite-only.",
    //     path: ["join_mode"],
    //   });
    // }
    // if (
    //   data.privacy === "private" &&
    //   !["application", "invite_only"].includes(data.join_mode ?? "")
    // ) {
    //   ctx.addIssue({
    //     code: "custom",
    //     message: "Private clubs must use application or invite-only join mode.",
    //     path: ["join_mode"],
    //   });
    // }

    // if (data.privacy === "public" && data.join_mode === "invite_only") {
    //   ctx.addIssue({
    //     code: "custom",
    //     message: "Public clubs cannot use invite only join mode.",
    //     path: ["join_mode"],
    //   });
    // }

    // if (data.scope !== "global") {
    //   ctx.addIssue({
    //     code: "custom",
    //     message: "Scope must be global",
    //     path: ["scope"],
    //   });
    // }
  });



/**
 * Which access each privacy allows. Mirrors `_ALLOWED_JOIN_MODES` in
 * backend/api/apps/clubs/models/club/club.py; change both together.
 */
export const ALLOWED_ACCESS_BY_PRIVACY = {
  public: ["instant", "application"],
  private: ["application", "invite_only"],
  secret: ["invite_only"],
} as const satisfies Record<(typeof PrivacyOptions)[number], readonly (typeof JoinModeOptions)[number][]>;

const ACCESS_RULE_MESSAGES: Record<(typeof PrivacyOptions)[number], string> = {
  public: "Public clubs can use instant or application access.",
  private: "Private clubs must use application or invite-only access.",
  secret: "Secret clubs must be invite-only.",
};

/** PATCH /clubs/:id/settings/privacy-join-mode/ — `{ privacy, access }`. */
export const clubPrivacySecuritySchema = z
  .object({
    privacy: z.enum(PrivacyOptions),
    access: z.enum(JoinModeOptions),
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

export type ClubSettingsRequestInput = z.input<typeof clubSettingsSchema>;
export type ClubSettingsRequestOutput = z.output<typeof clubSettingsSchema>;

export type ClubPrivacySecurityRequestInput = z.input<typeof clubPrivacySecuritySchema>;
export type ClubPrivacySecurityRequestOutput = z.output<typeof clubPrivacySecuritySchema>;
