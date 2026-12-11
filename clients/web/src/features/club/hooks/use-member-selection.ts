import React from "react";
import type { RowSelectionState } from "design/components/ui/data-table";
import type { Member } from "@/features/club/http/membership.http";

/**
 * Row selection for the members table, keyed by Member.id so it survives
 * refetches, search and filters. Members that disappear from `members`
 * (kicked, left) drop out of `selected` on their own.
 *
 *   const selection = useMemberSelection(members);
 *   <DataTable getRowId={(m) => m.id} rowSelection={selection.rowSelection}
 *              onRowSelectionChange={selection.setRowSelection} ... />
 */
export function useMemberSelection(members: Member[]) {
    const [rowSelection, setRowSelection] = React.useState<RowSelectionState>({});

    const selected = React.useMemo(
        () => members.filter((member) => rowSelection[String(member.id)]),
        [members, rowSelection],
    );

    const clear = React.useCallback(() => setRowSelection({}), []);
    const deselect = React.useCallback((ids: Array<string | number>) => {
        setRowSelection((current) => {
            const next = { ...current };
            for (const id of ids) delete next[String(id)];
            return next;
        });
    }, []);

    return {
        rowSelection,
        setRowSelection,
        selected,
        count: selected.length,
        hasSelection: selected.length > 0,
        clear,
        deselect,
    };
}

export type MemberSelection = ReturnType<typeof useMemberSelection>;
