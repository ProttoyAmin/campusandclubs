import { z } from "zod";
import { PrivacyOptions, ScopeOptions, AccessOptions, PresetOptions } from "./enums";
import { Privacy, Access, Scope } from "./enums";

export const privacyEnumType = z.enum(PrivacyOptions);
export const accessEnumType = z.enum(AccessOptions);
export const scopeEnumType = z.enum(ScopeOptions);
export const presetEnumType = z.enum(PresetOptions);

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
    /** Starting modules and roles (simple, university, organization). */
    preset: presetEnumType,
    name: z.string().min(1, "Please enter the club name"),
    about: z.string().min(1, "Please enter the club description"),
    privacy: privacyEnumType,
    scope: scopeEnumType,
    access: accessEnumType,
    origin: z.string().nullable().optional(),
    /** DepartmentTemplate ids (numbers, as GET /clubs/department-templates/ returns them). */
    department_templates: z.array(z.number().int()).optional(),
    avatar: imageFile.optional().nullable(),
    banner: imageFile.optional().nullable(),
  })
  .superRefine((data, ctx) => {
    if (data.privacy === "secret" && data.access !== "invite_only") {
      ctx.addIssue({
        code: "custom",
        message: "Secret clubs must be invite-only.",
        path: ["access"],
      });
    }
    if (
      data.privacy === "private" &&
      !["application", "invite_only"].includes(data.access ?? "")
    ) {
      ctx.addIssue({
        code: "custom",
        message: "Private clubs must use application or invite-only access.",
        path: ["access"],
      });
    }

    if (data.privacy === "public" && data.access === "invite_only") {
      ctx.addIssue({
        code: "custom",
        message: "Public clubs cannot be invite-only.",
        path: ["access"],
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
