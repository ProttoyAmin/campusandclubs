import { routes } from "@/settings/routes";
import { pageTitle } from "../meta";
import type { RouteNode } from "../types";

const noindex = { robots: "noindex,nofollow" } as const;

/** Children of the pathless AuthLayout branch. */
export const authBranch: RouteNode[] = [
    {
        id: "auth-sign-in",
        path: routes.auth.public.sign_in,
        page: () => import("@/features/auth/pages/public/sign-in"),
        meta: { title: pageTitle("Sign in"), description: "Sign in to Campus and Clubs." },
    },
    {
        id: "auth-sign-up",
        path: routes.auth.public.sign_up,
        page: () => import("@/features/auth/pages/public/sign-up"),
        meta: { title: pageTitle("Sign up"), description: "Create your Campus and Clubs account." },
    },
    {
        id: "auth-forgot-password",
        path: routes.auth.public.forgot_password,
        page: () => import("@/features/auth/pages/public/forgot-password"),
        handle: { parent: routes.auth.public.sign_in },
        meta: { title: pageTitle("Forgot password"), ...noindex },
    },
    {
        id: "auth-verify-code",
        path: routes.auth.public.verify_code,
        page: () => import("@/features/auth/pages/public/verify-code"),
        meta: { title: pageTitle("Enter code"), ...noindex },
    },
    {
        id: "auth-login-code",
        path: routes.auth.public.login_code,
        page: () => import("@/features/auth/pages/public/login-code"),
        handle: { parent: routes.auth.public.sign_in },
        meta: { title: pageTitle("Sign in with a code"), ...noindex },
    },
    {
        id: "auth-two-factor",
        path: routes.auth.public.two_factor,
        page: () => import("@/features/auth/pages/public/two-factor"),
        meta: { title: pageTitle("Two-factor sign-in"), ...noindex },
    },
    {
        id: "auth-reset-password",
        path: routes.auth.public.reset_password,
        page: () => import("@/features/auth/pages/public/reset-password"),
        meta: { title: pageTitle("New password"), ...noindex },
    },
    {
        id: "auth-social-callback",
        path: routes.auth.public.social_callback,
        page: () => import("@/features/auth/pages/public/social-callback"),
        meta: { title: pageTitle("Signing you in"), ...noindex },
    },
    {
        id: "auth-provider-signup",
        path: routes.auth.public.provider_signup,
        page: () => import("@/features/auth/pages/public/provider-signup"),
        meta: { title: pageTitle("Finish sign up"), ...noindex },
    },
];
