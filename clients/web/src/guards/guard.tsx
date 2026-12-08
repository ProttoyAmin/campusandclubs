import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { matchPath, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useSession } from "@/features/auth/hooks/session.hook";
import { paths, routes } from "@/settings/routes";
import { toast } from "design/components/ui/toast";
import {
  AUTH_REQUIRED_MESSAGES,
  isPublicView,
  type AuthRequiredAction,
} from "./public-access";

const PUBLIC_PATTERNS = [
  routes.auth.public.sign_in,
  routes.auth.public.sign_up,
  routes.auth.private.forgot_password,
  routes.auth.private.activation,
  routes.auth.private.reset_password,
  routes.auth.private.verify_email,
  routes.auth.public.social_callback,
  routes.auth.private.verify_email_otp,
  routes.auth.public.reset_password_otp,
];

const AUTH_PATTERNS = [
  routes.auth.public.sign_in,
  routes.auth.public.sign_up,
  routes.auth.public.reset_password_otp,
  routes.auth.private.forgot_password,
  routes.auth.private.verify_email_otp,
  routes.auth.public.social_callback,
  routes.auth.private.activation,
  routes.auth.private.reset_password,
];

const matchesAny = (patterns: string[], pathname: string) =>
  patterns.some((pattern) => matchPath(pattern, pathname));

/* ---------------------------- actions on public pages ---------------------------- */

type RequireAuth = {
  /** False for logged-out visitors (and while the session loads). */
  isAuthenticated: boolean;
  /**
   * Runs `action` when signed in. For a visitor it shows why, sends them to
   * sign in and returns them to this page afterwards; returns false.
   */
  requireAuth: (reason?: AuthRequiredAction, action?: () => void) => boolean;
};

const RequireAuthContext = createContext<RequireAuth>({
  isAuthenticated: false,
  requireAuth: () => false,
});

/** Gate an action on a public page: `if (!requireAuth("like")) return;` */
export const useRequireAuth = () => useContext(RequireAuthContext);

const RequireAuthProvider = ({ children }: { children: React.ReactNode }) => {
  const { data: session } = useSession();
  const navigate = useNavigate();
  const location = useLocation();
  const isAuthenticated = Boolean(session?.data?.authenticated);

  const requireAuth = useCallback(
    (reason: AuthRequiredAction = "default", action?: () => void) => {
      if (isAuthenticated) {
        action?.();
        return true;
      }
      toast.add({ title: AUTH_REQUIRED_MESSAGES[reason], type: "info" });
      navigate(paths.public.auth.signIn, { state: { from: location } });
      return false;
    },
    [isAuthenticated, navigate, location],
  );

  const value = useMemo(() => ({ isAuthenticated, requireAuth }), [isAuthenticated, requireAuth]);
  return <RequireAuthContext.Provider value={value}>{children}</RequireAuthContext.Provider>;
};

const Guard = ({ children }: { children: React.ReactNode }) => (
  <RequireAuthProvider>
    <RouteGuard>{children}</RouteGuard>
  </RequireAuthProvider>
);

/** Redirects visitors away from private pages; public views stay open. */
const RouteGuard = ({ children }: { children: React.ReactNode }) => {
  const { data: session, isLoading } = useSession();
  const location = useLocation();

  // On the server we skip all auth logic and just render children.
  // We must do the SAME thing on the client's first render (before
  // hydration finishes), or React will flag a hydration mismatch.
  const [isHydrated, setIsHydrated] = useState(false);
  useEffect(() => {
    setIsHydrated(true);
  }, []);

  if (!isHydrated) {
    return <>{children}</>;
  }

  // Auth pages, plus pages visitors may view (see guards/public-access.ts).
  const isPublicRoute =
    matchesAny(PUBLIC_PATTERNS, location.pathname) || isPublicView(location.pathname);
  const isAuthRoute = matchesAny(AUTH_PATTERNS, location.pathname);

  if (isLoading) {
    return <>{children}</>;
  }

  if (!session.data?.authenticated && !isPublicRoute) {
    return (
      <Navigate
        to={paths.public.auth.signIn}
        state={{ from: location }}
        replace
      />
    );
  }

  if (session.data?.authenticated && isAuthRoute) {
    return <Navigate to={paths.public.home} replace />;
  }

  return <>{children}</>;
};

export default Guard;