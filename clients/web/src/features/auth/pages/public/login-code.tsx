import React from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "design/components/ui/card";
import { Button } from "design/components/ui/button";
import { Field, FieldError } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { Spinner } from "design/components/ui/spinner";
import NavigateButtons from "@/shared/components/navigate-buttons";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import { paths } from "@/settings/routes";
import { useRequestLoginCodeMutation } from "../../mutations";
import { savePendingCode } from "../../lib/pending-code";
import { fromLocation } from "../../lib/redirect";

/**
 * Sign in without a password: email a one-time code, then enter it on the
 * code page (`/auth/verify/login-code`). The server answers the same way
 * whether or not the email has an account.
 */
const LoginCodePage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const from = fromLocation(location.state);
  const pageHeader = usePageHeader();
  const request = useRequestLoginCodeMutation();
  const [email, setEmail] = React.useState("");
  const errors = (request.error?.response?.data?.errors ?? []).map((e) => new Error(e.message));

  React.useEffect(() => {
    const id = pageHeader.push(<NavigateButtons hideForward />);
    return () => pageHeader.pop(id);
  }, [pageHeader.push, pageHeader.pop]);

  return (
    <form
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        const address = email.trim();
        if (!address) return;
        request.mutate(address, {
          onSuccess: ({ data }) => {
            savePendingCode("login-code", data, { email: address, redirectTo: from });
            navigate(paths.public.auth.verifyCode("login-code"), { replace: true });
          },
        });
      }}
    >
      <CardHeader>
        <CardTitle>Sign in with a code</CardTitle>
        <CardDescription>
          Enter your account email and we'll send you a 6-digit code. No password needed.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Field data-invalid={errors.length > 0}>
          <Input
            type="email"
            placeholder="Email"
            autoComplete="email"
            autoFocus
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          {errors.length > 0 && <FieldError errors={errors} />}
        </Field>
      </CardContent>
      <CardFooter>
        <Button type="submit" size="lg" className="w-full rounded-full" variant="glass" disabled={request.isPending}>
          {request.isPending && <Spinner className="size-4" data-icon="inline-start" />}
          {request.isPending ? "Sending code..." : "Email me a code"}
        </Button>
      </CardFooter>
    </form>
  );
};

export default LoginCodePage;
