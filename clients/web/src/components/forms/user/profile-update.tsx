import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Controller, useForm } from "react-hook-form";
import {
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { updateProfileSchema } from "validation/user";
import type { UserProfile } from "@campus/api";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectSeparator,
  SelectTrigger,
  SelectValue,
} from "design/components/ui/select";
import { Textarea } from "design/components/ui/textarea";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import { useDirtyGuard } from "@/shared/hooks/use-form-dialog";

export type ProfileUpdateValues = z.infer<typeof updateProfileSchema>;

type ProfileUpdateProps = {
  /**
   * Called on Done with the values and whether any field changed. Resolve
   * true when saved, so the form takes the values as its new baseline.
   */
  onSubmit: (data: ProfileUpdateValues, isDirty: boolean) => Promise<boolean> | boolean | void;
  isPending?: boolean;
};

const ProfileUpdateForm = (
  props: ProfileUpdateProps & { data: UserProfile },
) => {
  const form = useForm<ProfileUpdateValues>({
    resolver: zodResolver(updateProfileSchema),
    defaultValues: {
      name: props.data.name || "",
      gender: props.data.gender || null,
      bio: props.data.bio || "",
    },
  });

  const genderOptions = [
    { label: "Male", value: "male" },
    { label: "Female", value: "female" },
    { label: "Other", value: "other" },
  ] as const;

  // Unsaved fields make closing the surrounding dialog ask first.
  useDirtyGuard(form.formState.isDirty, "profile-update-form");

  const submit = async (values: ProfileUpdateValues) => {
    const saved = await props.onSubmit(values, form.formState.isDirty);
    if (saved) form.reset(values);
  }

  return (
    <form id="profile-update-form" onSubmit={form.handleSubmit(submit)}>
      <FieldGroup>
        <Controller
          name="name"
          control={form.control}
          render={({ field, fieldState }) => (
            <Field data-invalid={fieldState.invalid}>
              <FieldLabel htmlFor="profile-update-form-name">Name</FieldLabel>
              <Input
                {...field}
                value={field.value ?? ""}
                id="profile-update-form-name"
                aria-invalid={fieldState.invalid}
                placeholder="Your name"
                autoComplete="name"
              />
              {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
            </Field>
          )}
        />
        <Controller
          name="gender"
          control={form.control}
          render={({ field, fieldState }) => (
            <Field data-invalid={fieldState.invalid}>
              <FieldLabel htmlFor="profile-update-form-gender">
                Identity
              </FieldLabel>
              <Select
                name={field.name}
                value={field.value}
                onValueChange={field.onChange}
              >
                <SelectTrigger
                  id="profile-update-form-gender"
                  aria-invalid={fieldState.invalid}
                  className="min-w-30"
                >
                  <SelectValue placeholder="Select" />
                </SelectTrigger>
                <SelectContent>
                  <SelectSeparator />
                  {genderOptions.map((gender) => (
                    <SelectItem key={gender.value} value={gender.value}>
                      {gender.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
            </Field>
          )}
        />
        <Controller
          name="bio"
          control={form.control}
          render={({ field, fieldState }) => (
            <Field data-invalid={fieldState.invalid}>
              <FieldLabel htmlFor="profile-update-form-bio">Bio</FieldLabel>
              <Textarea
                {...field}
                value={field.value ?? ""}
                id="profile-update-form-bio"
                aria-invalid={fieldState.invalid}
                placeholder="Bio goes here..."
                className="min-h-30"
                maxLength={300}
              />
              {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
            </Field>
          )}
        />
        <Field orientation="horizontal">
          {/* <Button type="button" variant="outline" onClick={() => form.reset()}>
            Reset
          </Button> */}
        </Field>
      </FieldGroup>
      <Button
        type="submit"
        variant="glass"
        size="lg"
        form="profile-update-form"
        className={'w-full rounded-full'}
        disabled={props?.isPending}
      >
        {props?.isPending ? (
          <>
            <Spinner />
            <p>Saving...</p>
          </>
        ) : (
          <p>Done</p>
        )}
      </Button>
    </form>
  );
};

export default ProfileUpdateForm;
