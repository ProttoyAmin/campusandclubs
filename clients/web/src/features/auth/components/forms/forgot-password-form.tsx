import React from "react";
import { CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "design/components/ui/card";
import { Field, FieldError } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import type { ApiErrorBody } from "../../types";

type Props = {
  onSubmit: (email: string) => void;
  pending: boolean;
  serverErrors?: ApiErrorBody | null;
  defaultEmail?: string;
  /** Hide the card header when the page renders its own title. */
  hideHeader?: boolean;
};

/** Asks for the account email; the server emails a reset code if it exists. */
const ForgotPasswordForm = ({ onSubmit, pending, serverErrors, defaultEmail, hideHeader }: Props) => {
  const [email, setEmail] = React.useState(defaultEmail || "");
  const errors = (serverErrors?.errors ?? []).map((e) => new Error(e.message));

  return (
    <form
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (email.trim()) onSubmit(email.trim());
      }}
    >
      {!hideHeader && (
        <CardHeader>
          <CardTitle>Forgot password</CardTitle>
          <CardDescription>
            Enter your account email. If it belongs to an account, we'll email you a code to reset your password.
          </CardDescription>
        </CardHeader>
      )}
      <CardContent>
        <Field data-invalid={errors.length > 0}>
          <Input
            type="email"
            placeholder="Email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          {errors.length > 0 && <FieldError errors={errors} />}
        </Field>
      </CardContent>
      <CardFooter>
        <Button type="submit" size="lg" className="w-full rounded-full" variant="glass" disabled={pending}>
          {pending && <Spinner className="size-4" data-icon="inline-start" />}
          {pending ? "Sending code..." : "Send reset code"}
        </Button>
      </CardFooter>
    </form>
  );
};

export default ForgotPasswordForm;
