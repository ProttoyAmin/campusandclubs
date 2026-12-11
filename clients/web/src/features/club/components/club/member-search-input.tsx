/**
 * Pick club members as chips. Searches the members already loaded for the
 * club (useMembers), by username or email, so typing never calls the API.
 *
 * `showResults={false}` drops the dropdown, for screens that list the matches
 * themselves (add-members-to-role shows checkboxes under it). Value and query
 * can be controlled; the query is kept inside when `query` isn't passed.
 */
import React from "react";
import { useMembers } from "../../hooks/membership.hooks";
import type { Member } from "../../http/membership.http";
import PeopleChipsInput from "@/shared/components/people-chips-input";

/** Members whose username or email contains `query` (case-insensitive). */
export function filterMembers(members: readonly Member[], query: string): Member[] {
    const q = query.trim().toLowerCase();
    if (!q) return [...members];
    return members.filter(
        (m) => m.username.toLowerCase().includes(q) || m.email?.toLowerCase().includes(q),
    );
}

type MembersSearchInputProps = {
    clubId: string;
    value: Member[];
    onValueChange: (members: Member[]) => void;
    query?: string;
    onQueryChange?: (query: string) => void;
    /** Offer matches in a dropdown (default). Off when the page lists them. */
    showResults?: boolean;
    placeholder?: string;
    autoFocus?: boolean;
};

const MembersSearchInput = ({
    clubId,
    value,
    onValueChange,
    query: controlledQuery,
    onQueryChange,
    showResults = true,
    placeholder = "Search members...",
    autoFocus,
}: MembersSearchInputProps) => {
    const [ownQuery, setOwnQuery] = React.useState("");
    const query = controlledQuery ?? ownQuery;
    const setQuery = (next: string) => {
        if (controlledQuery === undefined) setOwnQuery(next);
        onQueryChange?.(next);
    };

    const { data, isPending } = useMembers(clubId);
    const members = React.useMemo(() => data?.results?.members ?? [], [data]);
    const results = React.useMemo(() => filterMembers(members, query), [members, query]);

    return (
        <PeopleChipsInput<Member>
            value={value}
            onValueChange={onValueChange}
            query={query}
            onQueryChange={setQuery}
            results={showResults ? results : undefined}
            loading={isPending}
            placeholder={placeholder}
            emptyText="No members found"
            autoFocus={autoFocus}
        />
    );
};

export default MembersSearchInput;
