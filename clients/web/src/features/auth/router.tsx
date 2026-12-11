import React from "react";
import { routes } from "@/settings/routes";

const SignIn = React.lazy(() => import("./pages/public/sign-in"));
const SignUp = React.lazy(() => import("./pages/public/sign-up"));
const ForgotPassword = React.lazy(() => import("./pages/public/forgot-password"));
const VerifyCode = React.lazy(() => import("./pages/public/verify-code"));
const ResetPassword = React.lazy(() => import("./pages/public/reset-password"));
const SocialAuthCallback = React.lazy(() => import("./pages/public/social-callback"));
const ProviderSignup = React.lazy(() => import("./pages/public/provider-signup"));
const TwoFactor = React.lazy(() => import("./pages/public/two-factor"));
const LoginCode = React.lazy(() => import("./pages/public/login-code"));

/** Auth pages for the legacy route table (src/routes.tsx). Mirrors router/branches/auth.tsx. */
export const authRoutes = [
  { path: routes.auth.public.sign_in, element: <SignIn /> },
  { path: routes.auth.public.sign_up, element: <SignUp /> },
  {
    path: routes.auth.public.forgot_password,
    element: <ForgotPassword />,
    handle: { parent: routes.auth.public.sign_in },
  },
  { path: routes.auth.public.verify_code, element: <VerifyCode /> },
  { path: routes.auth.public.two_factor, element: <TwoFactor /> },
  {
    path: routes.auth.public.login_code,
    element: <LoginCode />,
    handle: { parent: routes.auth.public.sign_in },
  },
  { path: routes.auth.public.reset_password, element: <ResetPassword /> },
  { path: routes.auth.public.social_callback, element: <SocialAuthCallback /> },
  { path: routes.auth.public.provider_signup, element: <ProviderSignup /> },
];
