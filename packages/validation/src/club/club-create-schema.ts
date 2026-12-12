import { z } from "zod";
import { PrivacyOptions, ScopeOptions, JoinModeOptions } from "./enums";
import { Privacy, JoinMode, Scope } from "./enums";

export const privacyEnumType = z.enum(PrivacyOptions);
export const joinEnumType = z.enum(JoinModeOptions);
export const scopeEnumType = z.enum(ScopeOptions);

const imageFile = z
  .instanceof(File)
  .refine(
    (file) => ["image/jpeg", "image/png", "image/webp"].includes(file.type),
    "Only JPEG, PNG, and WebP images are allowed.",
  )
  .refine(
    (file) => file.size <= 5 * 1024 * 1024,
    "Image must be smaller than 5 MB.",
  );

export const clubCreateSchema = z
  .object({
    name: z.string().min(1, "Please enter the club name"),
    about: z.string().min(1, "Please enter the club description"),
    privacy: privacyEnumType,
    scope: scopeEnumType,
    join_mode: joinEnumType,
    origin: z.string().nullable().optional(),
    /** DepartmentTemplate ids (numbers, as GET /clubs/department-templates/ returns them). */
    department_templates: z.array(z.number().int()).optional(),
    avatar: imageFile.optional().nullable(),
    banner: imageFile.optional().nullable(),
  })
  .superRefine((data, ctx) => {
    if (data.privacy === "secret" && data.join_mode !== "invite_only") {
      ctx.addIssue({
        code: "custom",
        message: "Secret clubs must be invite-only.",
        path: ["join_mode"],
      });
    }
    if (
      data.privacy === "private" &&
      !["application", "invite_only"].includes(data.join_mode ?? "")
    ) {
      ctx.addIssue({
        code: "custom",
        message: "Private clubs must use application or invite-only join mode.",
        path: ["join_mode"],
      });
    }

    if (data.privacy === "public" && data.join_mode === "invite_only") {
      ctx.addIssue({
        code: "custom",
        message: "Public clubs cannot use invite only join mode.",
        path: ["join_mode"],
      });
    }

    if (!data.origin && data.scope !== "open") {
      ctx.addIssue({
        code: "custom",
        message: "Local clubs must have open scope.",
        path: ["scope"],
      });
    }

    if (data.origin && data.scope === "open") {
      ctx.addIssue({
        code: "custom",
        message: "Originating clubs must have a scope other than open.",
        path: ["scope"],
      });
    }
  });

export type ClubCreateSchemaType = z.infer<typeof clubCreateSchema>;
export type ClubCreateOutputType = z.output<typeof clubCreateSchema>;
