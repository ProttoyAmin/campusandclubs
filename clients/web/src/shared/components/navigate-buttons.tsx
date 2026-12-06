import { Button } from "design/components/ui/button";
import { ArrowLeftIcon, ArrowRightIcon } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { findParentPath, normalizePath } from "@/router/hierarchy";
import { canGoBackInApp, getPreviousPathname } from "@/router/history";

/**
 * Back navigation that follows the route hierarchy.
 *
 * - Top-level route (no routed parent): `canGoBack` is false, render nothing.
 * - Child route: always has a back target.
 *   - came from the parent itself: go back in history (keeps its scroll);
 *   - came from a sibling (another child of the same parent, e.g. a tab):
 *     go up to the parent;
 *   - came from anywhere else (a deeper page like config/members, the feed,
 *     another page): go back in history;
 *   - opened directly (no in-app history): go up to the parent.
 * - Route with `handle.parent: "history"` (e.g. a profile): show back only
 *   when there is an earlier page in the app, and go back in history.
 */
export function useBackNavigation() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const parent = findParentPath(pathname);

  // Read browser history after mount so SSR and hydration render the same.
  const [hasHistory, setHasHistory] = useState(false);
  useEffect(() => setHasHistory(canGoBackInApp()), [pathname]);

  const goBack = useCallback(() => {
    if (!parent) return;
    if (parent === "history") {
      navigate(-1);
      return;
    }
    const previous = getPreviousPathname();

    if (!canGoBackInApp() || !previous) {
      navigate(parent, { replace: true });
      return;
    }
    if (normalizePath(previous) === normalizePath(parent)) {
      navigate(-1);
      return;
    }
    // A sibling under the same parent (e.g. another tab): go up, don't bounce
    // between siblings. Anything deeper or elsewhere (config/members, the feed)
    // is a real "last page", so go back to it.
    if (findParentPath(previous) === parent) {
      navigate(parent);
      return;
    }
    navigate(-1);
  }, [navigate, parent]);

  const canGoBack = parent === "history" ? hasHistory : parent !== null;
  return { canGoBack, parent, goBack };
}

type NavigateButtonsProps = {
  disableForward?: boolean;
  hideForward?: boolean;
  className?: string;
};

const NavigateButtons = ({
  disableForward = false,
  hideForward = false,
  className = "",
}: NavigateButtonsProps) => {
  const navigate = useNavigate();
  const { canGoBack, goBack } = useBackNavigation();

  if (!canGoBack && hideForward) return null;

  return (
    <div className={className}>
      {canGoBack && (
        <Button
          variant="ghost"
          className="rounded-full animate-[slideInLeft_0.3s_ease-out]"
          size="icon"
          aria-label="Go back"
          onClick={goBack}
        >
          <ArrowLeftIcon className="size-5" />
        </Button>
      )}
      {!hideForward && (
        <Button
          variant="ghost"
          disabled={disableForward}
          className="rounded-full animate-[slideInRight_0.3s_ease-out]"
          size="icon"
          aria-label="Go forward"
          onClick={() => navigate(+1)}
        >
          <ArrowRightIcon className="size-5" />
        </Button>
      )}
    </div>
  );
};

export default NavigateButtons;
