import React from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Skeleton } from "design/components/ui/skeleton";
import SignInForm from "../../components/forms/sign-in";
import { useLoginMutation } from "../../mutations";
import { useAuthOutletContext } from "../../context";
import { fromLocation } from "../../lib/redirect";
import { codeFlowForStage, nextStepFor } from "../../lib/next-step";
import { savePendingCode } from "../../lib/pending-code";
import type { LoginRequest } from "../../types";

export function SignInSkeletonCard() {
  return (
    <div className="w-full bg-background flex flex-col gap-6 p-4">
      <div className="flex flex-col gap-2">
        <Skeleton className="h-4 w-2/3" />
        <Skeleton className="h-4 w-1/2" />
      </div>
      <div className="flex flex-col gap-2">
        <Skeleton className="h-8 w-full" />
      </div>
    </div>
  );
}

const SignIn: React.FC = () => {
  const login = useLoginMutation();
  const navigate = useNavigate();
  const location = useLocation();
  // Set by the guard / useRequireAuth: the page the visitor was on.
  const from = fromLocation(location.state);
  const { isLoading } = useAuthOutletContext();

  const handleSignIn = (data: LoginRequest) => {
    login.mutate(data, {
      onSuccess: (session) => {
        const state = session.data;
        // An unverified email: the server already emailed a code.
        const flow = codeFlowForStage(state.pending_stage);
        if (flow) savePendingCode(flow, undefined, { redirectTo: from });
        navigate(nextStepFor(state, from), { replace: true });
      },
    });
  };

  if (isLoading) return <SignInSkeletonCard />;

  return (
    <SignInForm
      onSubmit={handleSignIn}
      pending={login.isPending}
      serverErrors={login.error?.response?.data}
    />
  );
};

export default SignIn;
