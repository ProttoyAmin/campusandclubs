import React from "react";
import { useMembers } from "../../hooks/membership.hooks";
import { Checkbox } from "design/components/ui/checkbox";
import { useDebouncedValue } from "@/shared/hooks/use-debounced";
import MembersSearchInput, { filterMembers } from "./member-search-input";
import type { Member } from "../../http/membership.http";

/**
 * Pick members for a role: a search box that shows the picked members as
 * chips, then a checkbox per matching member. Chips and checkboxes are one
 * selection, by membership id (Member.id), and it survives searching; "Select
 * all" covers only the members the search shows. Search is local. Members who already hold
 * the role (`assignedUserIds`, user ids) show checked and can't be picked.
 */
const AddMembersToRole = ({
    clubId,
    onChange,
    assignedUserIds,
}: {
    clubId: string;
    /** Called with the selected members whenever the selection changes. */
    onChange?: (members: Member[]) => void;
    assignedUserIds?: ReadonlySet<string>;
}) => {
    const { data, isPending, isError } = useMembers(clubId);
    const [selected, setSelected] = React.useState<Set<string>>(new Set());
    const [query, setQuery] = React.useState("");
    const debouncedQuery = useDebouncedValue(query, 300);

    const allMembers = React.useMemo(() => data?.results?.members ?? [], [data]);
    const isAssigned = React.useCallback(
        (m: Member) => assignedUserIds?.has(String(m.user_id)) ?? false,
        [assignedUserIds],
    );

    // Report the picked members to the parent whenever the pick changes.
    const onChangeRef = React.useRef(onChange);
    onChangeRef.current = onChange;
    React.useEffect(() => {
        onChangeRef.current?.(allMembers.filter((m) => selected.has(String(m.id))));
    }, [selected, allMembers]);

    const filtered = React.useMemo(
        () => filterMembers(allMembers, debouncedQuery),
        [allMembers, debouncedQuery],
    );
    const selectedMembers = React.useMemo(
        () => allMembers.filter((m) => selected.has(String(m.id))),
        [allMembers, selected],
    );

    // Only members who can still get the role take part in selection.
    const pickable = filtered.filter((m) => !isAssigned(m));

    const toggle = (id: string, checked: boolean) => {
        setSelected((prev) => {
            const next = new Set(prev);
            if (checked) next.add(id);
            else next.delete(id);
            return next;
        });
    };

    // "Select all" applies only to the currently visible (filtered) members
    const selectedInView = pickable.filter((m) => selected.has(String(m.id))).length;
    const allInViewSelected = pickable.length > 0 && selectedInView === pickable.length;
    const someInViewSelected = selectedInView > 0 && !allInViewSelected;

    const toggleAllInView = (checked: boolean) => {
        setSelected((prev) => {
            const next = new Set(prev);
            pickable.forEach((m) => (checked ? next.add(String(m.id)) : next.delete(String(m.id))));
            return next;
        });
    };

    return (
        <div className="flex flex-col gap-3">
            <MembersSearchInput
                clubId={clubId}
                value={selectedMembers}
                onValueChange={(next) =>
                    setSelected(new Set(next.filter((m) => !isAssigned(m)).map((m) => String(m.id))))
                }
                query={query}
                onQueryChange={setQuery}
                showResults={false}
                autoFocus
            />

            <div className="flex items-center justify-between text-sm text-muted-foreground">
                <label className="flex items-center gap-2.5 cursor-pointer">
                    <Checkbox
                        checked={allInViewSelected}
                        indeterminate={someInViewSelected}
                        onCheckedChange={toggleAllInView}
                        disabled={pickable.length === 0}
                    />
                    Select all
                </label>
                <span>{selected.size} selected</span>
            </div>

            <ul className="flex flex-col gap-2.5">
                {isPending ? (
                    <li className="text-sm text-muted-foreground text-center py-4">
                        Loading members...
                    </li>
                ) : isError ? (
                    <li className="text-sm text-destructive text-center py-4">
                        Couldn't load members
                    </li>
                ) : filtered.length === 0 ? (
                    <li className="text-sm text-muted-foreground text-center py-4">
                        No members found
                    </li>
                ) : (
                    filtered.map((member) => {
                        const assigned = isAssigned(member);
                        return (
                            <li key={member.id}>
                                <label className="border rounded-md flex items-center gap-2.5 p-2 cursor-pointer hover:bg-accent/50">
                                    <Checkbox
                                        checked={assigned || selected.has(String(member.id))}
                                        disabled={assigned}
                                        onCheckedChange={(checked) => toggle(String(member.id), checked)}
                                    />
                                    {member.username}
                                    {assigned && (
                                        <span className="ml-auto text-xs text-muted-foreground">Has role</span>
                                    )}
                                </label>
                            </li>
                        );
                    })
                )}
            </ul>
        </div>
    );
};

export default AddMembersToRole;