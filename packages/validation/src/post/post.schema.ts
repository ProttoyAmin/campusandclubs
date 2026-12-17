import { z } from "zod";

/** Most files one post can carry (backend MAX_FILES_PER_POST). */
export const MAX_POST_FILES = 10;
export const MAX_POST_LENGTH = 3000;

const isFile = (value: unknown): value is File =>
  typeof File !== "undefined" && value instanceof File;

export const ReplyPolicySchema = z.enum(["everyone", "following", "mentioned", "members"]);

export const PostCreateSchema = z
  .object({
    content: z
      .string()
      .max(MAX_POST_LENGTH, `Post content cannot exceed ${MAX_POST_LENGTH} characters`)
      .optional(),
    media: z
      .array(z.custom<File>(isFile, "Not a file"))
      .max(MAX_POST_FILES, `A post can have at most ${MAX_POST_FILES} files`)
      .optional(),
    /** Club ids; empty = a personal post. One post is made per club. */
    clubs: z.array(z.number()).optional(),
    reply_policy: ReplyPolicySchema.optional(),
  })
  .superRefine((data, ctx) => {
    if (!data.content?.trim() && !data.media?.length) {
      ctx.addIssue({
        code: "custom",
        path: ["content"],
        message: "Please provide content or media",
      });
    }
  });

export type PostCreateInput = z.infer<typeof PostCreateSchema>;
