import { matchRoutes, generatePath } from "react-router-dom";
import type { RouteHandle } from "./types";

/**
 * URL hierarchy of the app, used by the back button.
 *
 * A route's *parent* is the closest route whose URL is a prefix of it:
 * `/settings/account/password/` -> `/settings/account/` -> `/settings/`.
 * Home (`/`) and the catch-all never count as a parent, so a route with no
 * routed ancestor (`/settings/`, `/clubs/`, `/@/:username/`, ...) is
 * *top-level* and shows no back button.
 *
 * A route can override this with `handle.parent`: a path pattern (params are
 * filled from the current URL) or `false` to force it top-level.
 */

type Entry = { path: string; parent?: RouteHandle["parent"] };

let entries: Entry[] = [];
let lookup: Array<{ path: string; entry: Entry }> = [];

/** Anything route-shaped: authoring `RouteNode`s or React Router `RouteObject`s. */
type HierarchyNode = {
    path?: string;
    handle?: unknown;
    children?: HierarchyNode[];
};

/**
 * Collect every routed path in the tree. Call once per runtime with the same
 * routes the router is built from (server and browser), so both render the
 * same back button.
 */
export function registerRouteHierarchy(nodes: HierarchyNode[]): void {
    const out: Entry[] = [];
    const walk = (list: HierarchyNode[]) => {
        for (const node of list) {
            if (node.path && node.path !== "*" && node.path !== "/") {
                out.push({ path: node.path, parent: (node.handle as RouteHandle | undefined)?.parent });
            }
            if (node.children) walk(node.children);
        }
    };
    walk(nodes);
    entries = out;
    lookup = out.map((entry) => ({ path: entry.path, entry }));
}

function match(pathname: string) {
    const found = matchRoutes(lookup, pathname);
    if (!found?.length) return null;
    const last = found[found.length - 1]!;
    return { entry: (last.route as (typeof lookup)[number]).entry, params: last.params };
}

/** Normalise `/a/b/` and `/a/b` to the same key. */
export function normalizePath(pathname: string): string {
    const trimmed = pathname.replace(/\/+$/, "");
    return trimmed === "" ? "/" : trimmed;
}

/**
 * The parent URL of `pathname`, `"history"` when the route only goes back in
 * history, or `null` when it is a top-level route.
 */
export function findParentPath(pathname: string): string | "history" | null {
    if (!entries.length) return null;
    const self = match(pathname);

    const override = self?.entry.parent;
    if (override === false) return null;
    if (override === "history") return "history";
    if (typeof override === "string") {
        try {
            return generatePath(override, self!.params as Record<string, string>);
        } catch {
            return null;
        }
    }

    const segments = normalizePath(pathname).split("/").filter(Boolean);
    for (let i = segments.length - 1; i > 0; i--) {
        const candidate = `/${segments.slice(0, i).join("/")}/`;
        const found = match(candidate);
        if (found) return candidate;
    }
    return null;
}

/** True when `pathname` is `parent` itself or somewhere below it. */
export function isWithin(pathname: string, parent: string): boolean {
    const p = normalizePath(pathname);
    const base = normalizePath(parent);
    return p === base || p.startsWith(base === "/" ? "/" : `${base}/`);
}
