import { z } from "zod";
import type { PatchedUserUpdateRequest } from "@campus/api";

/** PATCH accounts/me/ (PatchedUserUpdateRequest): every field optional. */
export const updateProfileSchema = z.object({
  name: z.string().trim().max(150).optional().nullable(),
  gender: z.enum(["male", "female", "other"]).optional().nullable(),
  bio: z.string().max(255).optional().nullable(),
  location: z.string().max(255).optional().nullable(),
  website: z.string().max(200).optional().nullable(),
  date_of_birth: z.string().optional().nullable(),
}) satisfies z.ZodType<PatchedUserUpdateRequest>;
