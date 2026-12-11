import React from "react";
import { useNavigate } from "react-router-dom";
import { CardContent, CardDescription, CardHeader, CardTitle } from "design/components/ui/card";
import { Field, FieldError, FieldGroup } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import { paths } from "@/settings/routes";
import { useCompleteProviderSignupMutation, usePendingProviderSignup } from "../../mutations";
import { nextStepFor } from "../../lib/next-step";
import { errorMessage } from "../../components/otp/otp-verification";

/**
 * A Google account with no matching user yet, and allauth could not pick a
 * username on its own. Ask for one, then finish the sign up.
 */
const ProviderSignupPage = () => {
  const navigate = useNavigate();
  const pending = usePendingProviderSignup();
  const complete = useCompleteProviderSignupMutation();
  const [username, setUsername] = React.useState("");

  if (pending.isLoading) {
    return (
      <div className="flex justify-center p-10">
        <Spinner className="size-6" />
      </div>
    );
  }

  if (pending.isError || !pending.data) {
    return (
      <div className="flex flex-col items-center p-6 gap-4 text-center">
        <p>This sign up has expired. Please start again.</p>
        <Button variant="glass" className="rounded-full" onClick={() => navigate(paths.public.auth.signIn, { replace: true })}>
          Back to sign in
        </Button>
      </div>
    );
  }

  const { provider, email } = pending.data.data;
  const errors = (complete.error?.response?.data?.errors ?? []).map((e) => new Error(e.message));

  return (
    <>
      <CardHeader>
        <CardTitle>Pick a username</CardTitle>
        <CardDescription>
          You're signing up with {provider}
          {email ? <> as <span className="text-foreground">{email}</span></> : null}.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            complete.mutate(
              { username: username.trim(), ...(email ? { email } : {}) },
              { onSuccess: (session) => navigate(nextStepFor(session.data), { replace: true }) },
            );
          }}
        >
          <FieldGroup>
            <Field data-invalid={errors.length > 0}>
              <Input
                placeholder="Username"
                autoComplete="username"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
              {errors.length > 0 && <FieldError errors={errors} />}
            </Field>
            <Button type="submit" variant="glass" size="lg" className="rounded-full" disabled={complete.isPending}>
              {complete.isPending && <Spinner className="size-4" data-icon="inline-start" />}
              Finish sign up
            </Button>
            {complete.isError && errors.length === 0 && (
              <p role="alert" className="text-destructive text-sm">{errorMessage(complete.error)}</p>
            )}
          </FieldGroup>
        </form>
      </CardContent>
    </>
  );
};

export default ProviderSignupPage;
