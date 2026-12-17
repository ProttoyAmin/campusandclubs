import { zodResolver } from "@hookform/resolvers/zod";
import { Textarea } from "design/components/ui/textarea";
import React from "react";
import { Controller, useForm } from "react-hook-form";
import { MAX_POST_FILES, MAX_POST_LENGTH, PostCreateSchema, type PostCreateInput } from "validation/post";
import { Field, FieldError, FieldGroup } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "design/components/ui/select";
import { XIcon } from "lucide-react";
import { HugeiconsIcon } from "@hugeicons/react";
import { Image03Icon } from "@hugeicons/core-free-icons";
import { useDirtyGuard } from "@/shared/hooks/use-form-dialog";
import type { ReplyPolicy } from "@/features/posts/types";
import { cn } from "design/lib/utils";
import { Label } from "design/components/ui/label";

/** What the dialog can do with the form from outside (drafts). */
export type PostCreateFormHandle = {
    values: () => PostCreateInput;
    load: (values: Pick<PostCreateInput, "content" | "reply_policy">) => void;
    clear: () => void;
};

interface PostCreateFormProps {
    /** `media` holds every picked file, in order. */
    onSubmit: (data: PostCreateInput) => void;
    isPending?: boolean;
    /** Clubs are picked: offer "Club members" and say that is the default. */
    hasClubs?: boolean;
    /** Something outside the form (the club picker) is filled in too. */
    externalDirty?: boolean;
}

const REPLY_POLICIES: { value: ReplyPolicy; label: string; clubOnly?: boolean }[] = [
    { value: "everyone", label: "Everyone" },
    { value: "following", label: "People you follow" },
    { value: "mentioned", label: "Only people you mention" },
    { value: "members", label: "Club members", clubOnly: true },
];

const PostCreateForm = React.forwardRef<PostCreateFormHandle, PostCreateFormProps>(
    ({ onSubmit, hasClubs = false, externalDirty = false }, ref) => {
        const form = useForm<PostCreateInput>({
            resolver: zodResolver(PostCreateSchema),
            mode: "onChange",
            defaultValues: { content: "", media: [], reply_policy: undefined },
        });

        // The guard reads what is actually in the form, not RHF's isDirty
        // (which can be true on an empty form).
        const content = form.watch("content");
        const media = form.watch("media") ?? [];
        useDirtyGuard(Boolean(content?.trim()) || media.length > 0 || externalDirty);

        React.useImperativeHandle(ref, () => ({
            values: () => form.getValues(),
            load: (values) =>
                form.reset({ content: values.content ?? "", media: [], reply_policy: values.reply_policy }),
            clear: () => form.reset({ content: "", media: [], reply_policy: undefined }),
        }), [form]);

        // "Club members" only makes sense for club posts.
        const replyPolicy = form.watch("reply_policy");
        React.useEffect(() => {
            if (!hasClubs && replyPolicy === "members") form.setValue("reply_policy", undefined);
        }, [hasClubs, replyPolicy, form]);

        // One object URL per file, revoked when the file goes away.
        const previews = React.useMemo(() => media.map((file) => URL.createObjectURL(file)), [media]);
        React.useEffect(() => () => previews.forEach((url) => URL.revokeObjectURL(url)), [previews]);

        const setMedia = (next: File[]) =>
            form.setValue("media", next, { shouldDirty: true, shouldValidate: true });

        const handleMediaUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
            const files = e.target.files;
            if (files?.length) setMedia([...media, ...Array.from(files)].slice(0, MAX_POST_FILES));
            e.target.value = ""; // picking the same file again still fires onChange
        };

        const defaultPolicyLabel = hasClubs ? "Club members" : "Everyone";
        const hasMedia = media.length > 0;

        return (
            <form id="post-create-form" onSubmit={form.handleSubmit(onSubmit)}>
                <FieldGroup className="gap-3">
                    <Controller
                        name="content"
                        control={form.control}
                        render={({ field, fieldState }) => (
                            <Field data-invalid={fieldState.invalid}>
                                {/* Grows with the text up to a cap, then scrolls; the
                                    cap drops when files are attached so they stay in view. */}
                                <Textarea
                                    {...field}
                                    id="post-create-form-content"
                                    aria-invalid={fieldState.invalid}
                                    placeholder="What's new?"
                                    autoComplete="off"
                                    autoFocus
                                    className={cn(
                                        "min-h-24 overflow-y-auto bg-transparent px-2 shadow-none resize-none focus-visible:ring-0 dark:bg-transparent dark:border-input/50",
                                        hasMedia ? "max-h-[18dvh]" : "max-h-[45dvh]",
                                    )}
                                />
                                <div className="flex justify-between">
                                    <span className="text-xs">
                                        {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                                    </span>
                                    <span className="text-xs text-muted-foreground">
                                        {field.value?.length ?? 0}/{MAX_POST_LENGTH}
                                    </span>
                                </div>
                            </Field>
                        )}
                    />

                    {hasMedia && (
                        <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 scrollbar-none">
                            {media.map((file, index) => (
                                <div
                                    key={`${file.name}-${file.lastModified}-${index}`}
                                    className="relative h-56 w-44 shrink-0 overflow-hidden rounded-xl border bg-muted sm:h-64 sm:w-52"
                                >
                                    {file.type.startsWith("video/") ? (
                                        <video src={previews[index]} className="size-full object-cover" muted playsInline />
                                    ) : (
                                        <img src={previews[index]} alt={file.name} className="size-full object-cover" />
                                    )}
                                    <button
                                        type="button"
                                        aria-label={`Remove ${file.name}`}
                                        onClick={() => setMedia(media.filter((_item, i) => i !== index))}
                                        className="absolute top-2 right-2 flex size-7 items-center justify-center rounded-full bg-black/60 text-white hover:bg-black/80"
                                    >
                                        <XIcon className="size-4" />
                                    </button>
                                </div>
                            ))}
                        </div>
                    )}

                    <div className="flex items-center justify-between gap-2">
                        <Controller
                            name="media"
                            control={form.control}
                            render={({ field, fieldState }) => (
                                <Field data-invalid={fieldState.invalid} className="w-10">
                                    <Label
                                        htmlFor="post-create-form-media"
                                        className="flex size-10 cursor-pointer items-center justify-center rounded-md border hover:bg-accent"
                                        aria-label="Add photos or videos"
                                    >
                                        <HugeiconsIcon icon={Image03Icon} className="size-5" />
                                    </Label>
                                    <Input
                                        name={field.name}
                                        id="post-create-form-media"
                                        type="file"
                                        accept="image/*,video/*"
                                        className="hidden"
                                        onChange={handleMediaUpload}
                                        multiple
                                    />
                                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                                </Field>
                            )}
                        />
                        <Controller
                            name="reply_policy"
                            control={form.control}
                            render={({ field }) => (
                                <Select
                                    value={field.value ?? null}
                                    onValueChange={(value) => field.onChange(value ?? undefined)}
                                >
                                    <SelectTrigger size="sm" className="min-w-0 max-w-[65%] text-xs" aria-label="Who can reply">
                                        <SelectValue placeholder={`Replies: ${defaultPolicyLabel}`}>
                                            {(value: ReplyPolicy | null) =>
                                                `Replies: ${REPLY_POLICIES.find((p) => p.value === value)?.label ?? defaultPolicyLabel}`}
                                        </SelectValue>
                                    </SelectTrigger>
                                    <SelectContent alignItemWithTrigger={false}>
                                        {REPLY_POLICIES.filter((p) => !p.clubOnly || hasClubs).map((p) => (
                                            <SelectItem key={p.value} value={p.value}>
                                                {p.label}
                                            </SelectItem>
                                        ))}
                                    </SelectContent>
                                </Select>
                            )}
                        />
                    </div>
                </FieldGroup>
            </form>
        );
    },
);

PostCreateForm.displayName = "PostCreateForm";

export default PostCreateForm;
