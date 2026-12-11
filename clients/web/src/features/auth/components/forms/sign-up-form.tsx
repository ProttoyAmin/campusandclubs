import React from "react";
import { Controller, useForm } from "react-hook-form";
import { signUpSchema, type SignUpSchemaType } from "validation/auth";
import { CardContent } from "design/components/ui/card";
import { Input } from "design/components/ui/input";
import { Button } from "design/components/ui/button";
import {
  Field,
  FieldError,
  FieldGroup,
} from "design/components/ui/field";
import { Spinner } from "design/components/ui/spinner";
import type { ApiErrorBody } from "../../types";
import { zodResolver } from "@hookform/resolvers/zod";
import { Separator } from "design/components/ui/separator";
import { GoogleButton } from "../google-button";
import { Link } from "react-router-dom";
import { routes } from "@/settings/routes";
import PasswordInput from "@/shared/components/password-input";

type SignUpFormProps = {
  onSubmit: (data: SignUpSchemaType) => void;
  pending: boolean;
  serverErrors?: ApiErrorBody | null;
};

const SignUpForm: React.FC<SignUpFormProps> = (props: SignUpFormProps) => {
  const form = useForm<SignUpSchemaType>({
    resolver: zodResolver(signUpSchema),
    mode: "onChange",
    defaultValues: {
      username: "",
      email: "",
      password: "",
      re_password: "",
    },
  });

  return (
    <CardContent className="">
      <form onSubmit={form.handleSubmit(props.onSubmit)} className="">
        <FieldGroup>
          <Controller
            name="username"
            control={form.control}
            render={({ field, fieldState }) => (
              <Field data-invalid={fieldState.invalid}>
                <Input
                  {...field}
                  id="username"
                  aria-invalid={fieldState.invalid}
                  placeholder="Username"
                  autoComplete="off"
                />
                {fieldState.invalid && (
                  <FieldError errors={[fieldState.error]} />
                )}

                {props.serverErrors && (
                  <FieldError
                    errors={[
                      ...(props.serverErrors.errors || [])
                        .filter((item) => item.param === "username")
                        .map((item) => new Error(item.message || "")),
                    ]}
                  />
                )}
              </Field>
            )}
          />

          <Controller
            name="email"
            control={form.control}
            render={({ field, fieldState }) => (
              <Field data-invalid={fieldState.invalid}>
                <Input
                  {...field}
                  id="email"
                  aria-invalid={fieldState.invalid}
                  placeholder="Email"
                  autoComplete="off"
                />
                {fieldState.invalid && (
                  <FieldError errors={[fieldState.error]} />
                )}

                {props.serverErrors && (
                  <FieldError
                    errors={[
                      ...(props.serverErrors.errors || [])
                        .filter((item) => item.param === "email")
                        .map((item) => new Error(item.message || "")),
                    ]}
                  />
                )}
              </Field>
            )}
          />
          <Controller
            name="password"
            control={form.control}
            render={({ field, fieldState }) => (
              <Field data-invalid={fieldState.invalid} className="">
                <PasswordInput field={field} fieldState={fieldState} />
                {fieldState.invalid && (
                  <FieldError errors={[fieldState.error]} />
                )}
                {props.serverErrors && (
                  <FieldError
                    errors={[
                      ...(props.serverErrors.errors || [])
                        .filter(
                          (item) =>
                            item.param === "password" ||
                            item.param === "password1",
                        )
                        .map((item) => new Error(item.message || "")),
                    ]}
                  />
                )}
              </Field>
            )}
          />
          <Controller
            name="re_password"
            control={form.control}
            render={({ field, fieldState }) => (
              <Field data-invalid={fieldState.invalid} className="">
                <PasswordInput field={field} fieldState={fieldState} props={{
                  placeholder: "Confirm password",
                  autoComplete: "new-password"
                }} />
                {/* <Input
                  {...field}
                  id="re_password"
                  type="password"
                  aria-invalid={fieldState.invalid}
                  placeholder="Confirm Password"
                  autoComplete="new-password"
                /> */}
                {fieldState.invalid && (
                  <FieldError errors={[fieldState.error]} />
                )}
                {props.serverErrors && (
                  <FieldError
                    errors={[
                      ...(props.serverErrors.errors || [])
                        .filter(
                          (item) =>
                            item.param === "re_password" ||
                            item.param === "password2",
                        )
                        .map((item) => new Error(item.message || "")),
                    ]}
                  />
                )}
              </Field>
            )}
          />
          {props.serverErrors && (
            <FieldError
              errors={[
                ...(props.serverErrors.errors || [])
                  .filter(
                    (item) =>
                      !item.param
                  )
                  .map((item) => new Error(item.message || "")),
              ]}
            />
          )}
          <Link
            to={routes.auth.public.sign_in}
            className="place-items-end-safe text-primary cursor-pointer w-fit transition-all duration-200 border-b border-transparent hover:border-b hover:border-primary/50"
          >
            Already have an account?
          </Link>
          <Button
            type="submit"
            variant="glass"
            className={"rounded-full"}
            size="lg"
            disabled={props.pending}
          >
            {props.pending ? (
              <>
                <Spinner className="size-4" /> Signing up...
              </>
            ) : (
              "Sign up"
            )}
          </Button>
        </FieldGroup>
      </form>
      <Separator className="my-4" />
      <GoogleButton disabled={props.pending} label="Sign up with Google" />
    </CardContent>
  );
};

export default SignUpForm;
