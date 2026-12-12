/**
 * Pick users by searching the whole site (GET accounts search), shown as
 * chips. Each search replaces the dropdown's results, so nobody is listed
 * twice; picked users stay as chips across searches.
 */
import React from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { isAvailable, type LinkableUser } from "@/utils/unavailable-user";
import { useDebouncedValue } from "@/shared/hooks/use-debounced";
import { accounts } from "@/features/user/services/account.service";
import PeopleChipsInput from "@/shared/components/people-chips-input";

interface UserSearchInputProps {
    selectedUsers: LinkableUser[];
    setSelectedUsers: (users: LinkableUser[]) => void;
    placeholder?: string;
    autoFocus?: boolean;
}

const UsersSearchInput = ({
    selectedUsers,
    setSelectedUsers,
    placeholder = "Search...",
    autoFocus = true,
}: UserSearchInputProps) => {
    const [query, setQuery] = React.useState("");
    const debouncedQuery = useDebouncedValue(query.trim(), 400);
    // The API needs at least 2 characters (accounts/search/).
    const searching = debouncedQuery.length >= 2;

    const { data, isFetching } = useQuery({
        queryKey: ["users", "search", debouncedQuery],
        queryFn: () => accounts.search(debouncedQuery),
        enabled: searching,
        placeholderData: keepPreviousData,
    });

    return (
        <PeopleChipsInput<LinkableUser>
            value={selectedUsers}
            onValueChange={setSelectedUsers}
            query={query}
            onQueryChange={setQuery}
            results={searching ? (data?.results ?? []).filter(isAvailable) : []}
            loading={isFetching || query.trim() !== debouncedQuery}
            placeholder={placeholder}
            emptyText={searching ? "No users found" : "Type to search users"}
            autoFocus={autoFocus}
        />
    );
};

export default UsersSearchInput;
