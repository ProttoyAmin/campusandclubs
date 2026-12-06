import { routes } from "@/settings/routes";
import React from "react";
import VerifyEmail from "./pages/private/verify-email";
import SocialAuthCallback from "./pages/public/social-callback";
import VerifyEmailOTP from "./pages/private/verify-email-otp";

const SignIn = React.lazy(() => import("./pages/public/sign-in"));

const SignUp = React.lazy(() => import("./pages/public/sign-up"));

const Activation = React.lazy(() => import("./pages/private/activation"));

const ForgotPassword = React.lazy(
  () => import("./pages/private/forgot-password"),
);

const ResetPassword = React.lazy(
  () => import("./pages/private/reset-password"),
);

const ResetPasswordVerifyOtp = React.lazy(
  () => import("./pages/public/verify-password-reset-otp"),
);

export const authRoutes = [
  {
    path: routes.auth.public.sign_in,
    element: <SignIn />,
  },
  {
    path: routes.auth.public.sign_up,
    element: <SignUp />,
  },
  {
    path: routes.auth.public.social_callback,
    element: <SocialAuthCallback />,
  },

  {
    path: routes.auth.private.activation,
    element: <Activation />,
  },
  {
    path: routes.auth.private.forgot_password,
    element: <ForgotPassword />,
    handle: { parent: routes.auth.public.sign_in },
  },
  {
    path: routes.auth.private.reset_password,
    element: <ResetPassword />,
  },
  {
    path: routes.auth.public.reset_password_otp,
    element: <ResetPasswordVerifyOtp />,
  },
  {
    path: routes.auth.private.verify_email,
    element: <VerifyEmail />,
  },
  {
    path: routes.auth.private.verify_email_otp,
    element: <VerifyEmailOTP />,
  },
];
