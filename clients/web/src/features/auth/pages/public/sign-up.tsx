import React from "react";
import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import type { SignUpSchemaType } from "validation/auth";
import SignUpForm from "../../components/forms/sign-up-form";
import { useSignUpMutation } from "../../mutations";
import { useAuthOutletContext } from "../../context";
import { savePendingCode } from "../../lib/pending-code";
import { authKeys } from "../../queries/keys";
import { paths } from "@/settings/routes";
import { SignInSkeletonCard } from "./sign-in";

const SignUp: React.FC = () => {
  const signUp = useSignUpMutation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { isLoading } = useAuthOutletContext();

  const handleSubmit = (form: SignUpSchemaType) => {
    signUp.mutate(
      {
        username: form.username,
        email: form.email,
        password1: form.password,
        password2: form.re_password,
      },
      {
        onSuccess: async ({ data }) => {
          if (data.verification_required) {
            savePendingCode("verify-email", data, { email: data.email });
            navigate(paths.public.auth.verifyCode("verify-email"), { replace: true });
            return;
          }
          // Verification off: the server already signed the user in.
          await queryClient.invalidateQueries({ queryKey: authKeys.session });
          navigate(paths.public.home, { replace: true });
        },
      },
    );
  };

  if (isLoading) return <SignInSkeletonCard />;

  return (
    <SignUpForm
      onSubmit={handleSubmit}
      pending={signUp.isPending}
      serverErrors={signUp.error?.response?.data ?? null}
    />
  );
};

export default SignUp;
