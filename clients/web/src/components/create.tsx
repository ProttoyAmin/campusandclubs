import { ChevronRightIcon, CircleEllipsisIcon, PlusIcon, Trash2Icon } from "lucide-react";
import { Button } from "design/components/ui/button";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { useMe, useProfile } from "@/features/user/hooks/user.hooks";
import { DialogClose } from "design/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import {
  Combobox,
  ComboboxChip,
  ComboboxChips,
  ComboboxChipsInput,
  ComboboxContent,
  ComboboxEmpty,
  ComboboxItem,
  ComboboxList,
  ComboboxValue,
} from "design/components/ui/combobox";
import {
  Avatar,
  AvatarImage,
  AvatarFallback,
} from "design/components/ui/avatar";
import React from "react";
import PostCreateForm, { type PostCreateFormHandle } from "./forms/post/create-post";
import UnitPostPicker from "@/features/club/components/units/unit-post-picker";
import type { PostCreateInput } from "validation/post";
import { useCreatePostMutation } from "@/features/posts/mutations";
import { usePostDrafts } from "@/features/posts/drafts/post-drafts";
import { toast } from "design/components/ui/toast";
import { Spinner } from "design/components/ui/spinner";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { getTimeAgo } from "@/utils/format-date";

const Create = () => {
  const { data: user } = useMe();
  const { clubs } = useProfile();
  const create = useCreatePostMutation(user?.username);
  const { drafts, save, remove } = usePostDrafts(user?.username);
  const formRef = React.useRef<PostCreateFormHandle>(null);
  const [dialogOpen, setDialogOpen] = React.useState(false);
  // Selected club ids, as strings for the combobox. Each club gets its own post.
  const [value, setValue] = React.useState<string[]>([]);
  // Optional unit of the one picked club (see UnitPostPicker).
  const [unit, setUnit] = React.useState<number | null>(null);
  // The draft being edited: saving again updates it, posting removes it.
  const [draftId, setDraftId] = React.useState<string | null>(null);

  const reset = () => {
    setValue([]);
    setUnit(null);
    setDraftId(null);
  };

  const handleSubmit = (data: PostCreateInput) => {
    create.mutate(
      {
        content: data.content?.trim() || undefined,
        media: data.media,
        clubs: value.map(Number),
        reply_policy: data.reply_policy,
        ...(unit && value.length === 1 ? { unit } : {}),
      },
      {
        onSuccess(created) {
          toast.add({
            title: created.length > 1 ? `Posted to ${created.length} clubs` : "Posted",
            type: "success",
          });
          if (draftId) remove(draftId);
          formRef.current?.clear();
          reset();
          setDialogOpen(false);
        },
        onError(error) {
          toast.add({
            title: "Couldn't post",
            description: apiErrorMessage(error, "Try again in a moment."),
            type: "error",
          });
        },
      },
    );
  };

  const saveDraft = () => {
    const values = formRef.current?.values();
    if (!values?.content?.trim() && !value.length) return;
    save({ id: draftId, content: values?.content ?? "", clubs: value, reply_policy: values?.reply_policy });
    toast.add({
      title: "Draft saved",
      description: values?.media?.length ? "Photos and videos aren't kept in drafts." : undefined,
      type: "success",
    });
    formRef.current?.clear();
    reset();
  };

  const clubOptions = (clubs.data ?? []).map((club) => ({
    id: String(club.id),
    label: club.name,
  }));

  return (
    <ResponsiveDialog
      open={dialogOpen}
      onOpenChange={setDialogOpen}
      size="lg"
      trigger={
        <Button variant={"glass"} className={"shadow-2xl w-16 h-12"}>
          <PlusIcon className="size-6" />
        </Button>
      }
      title={
        <div className="flex items-center justify-between">
          <DialogClose
            render={
              <Button variant={"outline"} className={"rounded-full"}>
                Cancel
              </Button>
            }
          />
          <h1 className="font-semibold text-base">New Post</h1>
          <DropdownMenu>
            <DropdownMenuTrigger
              render={
                <Button variant={"ghost"} size="icon" className={"rounded-full"} aria-label="Drafts">
                  <CircleEllipsisIcon className="size-6" />
                </Button>
              }
            />
            <DropdownMenuContent align="end" className="w-72">
              <DropdownMenuGroup>
                <DropdownMenuItem onClick={saveDraft}>
                  {draftId ? "Update draft" : "Save as draft"}
                </DropdownMenuItem>
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
              <DropdownMenuGroup>
                <DropdownMenuLabel>Drafts</DropdownMenuLabel>
                {drafts.length === 0 && (
                  <DropdownMenuItem disabled>No drafts yet</DropdownMenuItem>
                )}
                {drafts.map((draft) => (
                  <DropdownMenuItem
                    key={draft.id}
                    className="flex items-start justify-between gap-2"
                    onClick={() => {
                      formRef.current?.load({ content: draft.content, reply_policy: draft.reply_policy });
                      setValue(draft.clubs.filter((id) => clubOptions.some((c) => c.id === id)));
                      setDraftId(draft.id);
                    }}
                  >
                    <span className="min-w-0 flex-1">
                      <span className="line-clamp-2 text-sm">{draft.content || "(no text)"}</span>
                      <span className="text-xs text-muted-foreground">{getTimeAgo(draft.savedAt)}</span>
                    </span>
                    <Button
                      variant="ghost"
                      size="icon-xs"
                      aria-label="Delete draft"
                      onClick={(e: React.MouseEvent) => {
                        e.stopPropagation();
                        remove(draft.id);
                        if (draftId === draft.id) setDraftId(null);
                      }}
                    >
                      <Trash2Icon className="size-4" />
                    </Button>
                  </DropdownMenuItem>
                ))}
              </DropdownMenuGroup>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      }
      footer={
        <Button
          type="submit"
          form="post-create-form"
          variant={"outline"}
          size={"lg"}
          disabled={create.isPending}
          className="shadow-2xl w-full rounded-full"
        >
          {create.isPending ? (
            <>
              <Spinner /> Posting...
            </>
          ) : (
            "Post"
          )}
        </Button>
      }
      showCloseButton={false}
    >
      <div className="flex flex-col gap-4">
        <div className="flex min-w-0 gap-2 items-center">
          <Avatar size="lg" className="shrink-0">
            <AvatarImage src={user?.avatar ?? undefined} />
            <AvatarFallback>
              {user?.username?.[0]?.toUpperCase()}
            </AvatarFallback>
          </Avatar>
          <ChevronRightIcon className="size-4 shrink-0 text-gray-400" />
          <div className="min-w-0 flex-1">
            <Combobox
              items={clubOptions}
              multiple
              value={value}
              onValueChange={(v) => {
                setValue(v);
                setUnit(null); // a unit belongs to one club
              }}
            >
              <ComboboxChips>
                <ComboboxValue>
                  {value.map((id) => {
                    const club = clubOptions.find((club) => club.id === id);
                    if (!club) return null;
                    return (
                      <ComboboxChip key={club.id}>{club.label}</ComboboxChip>
                    );
                  })}
                </ComboboxValue>
                <ComboboxChipsInput
                  placeholder={value.length === 0 ? "Club" : ""}
                  className="border-none focus:outline-none focus-visible:ring-transparent w-full"
                />
              </ComboboxChips>
              <ComboboxContent>
                <ComboboxEmpty>No items found.</ComboboxEmpty>
                <ComboboxList>
                  {(item) => (
                    <ComboboxItem key={item.id} value={item.id}>
                      {item.label}
                    </ComboboxItem>
                  )}
                </ComboboxList>
              </ComboboxContent>
            </Combobox>

          </div>
        </div>
        {value.length === 1 && (() => {
          const picked = (clubs.data ?? []).find((c) => String(c.id) === value[0]);
          return picked?.slug ? (
            <UnitPostPicker club={{ id: picked.id, slug: picked.slug }} value={unit} onChange={setUnit} />
          ) : null;
        })()}
        <PostCreateForm
          ref={formRef}
          onSubmit={handleSubmit}
          isPending={create.isPending}
          hasClubs={value.length > 0}
          externalDirty={value.length > 0}
        />
      </div>
    </ResponsiveDialog>
  );
};

export default Create;
