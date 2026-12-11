/**
 * A search box that keeps the people you picked as chips (avatar + name).
 * One look for every "pick people" field: club members, users for a chat...
 *
 * Two ways to use it:
 * - With `results`: a dropdown lists them under the box and picking one adds
 *   a chip. Search happens outside (a server query or a local filter); the
 *   component never filters on its own, it only drops duplicate ids.
 * - Without `results`: just the chips and the box, for when the matches are
 *   shown elsewhere (a checkbox list below it). Typing only reports the query.
 *
 * Both the picked people (`value`) and the text (`query`) are controlled.
 */
import React from "react";
import {
    Combobox,
    ComboboxChip,
    ComboboxChips,
    ComboboxChipsInput,
    ComboboxContent,
    ComboboxEmpty,
    ComboboxItem,
    ComboboxList,
    ComboboxValue,
    useComboboxAnchor,
} from "design/components/ui/combobox";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { cn } from "design/lib/utils";

/** What a chip needs to show someone. */
export type ChipPerson = {
    id: string | number;
    username: string;
    avatar?: string | null;
};

export type PeopleChipsInputProps<T extends ChipPerson> = {
    value: T[];
    onValueChange: (next: T[]) => void;
    query: string;
    onQueryChange: (query: string) => void;
    /** Matches to offer in a dropdown. Leave out for chips + box only. */
    results?: T[];
    /** Shown in the dropdown while `results` is loading. */
    loading?: boolean;
    placeholder?: string;
    /** Dropdown text when there's nothing to show. */
    emptyText?: string;
    autoFocus?: boolean;
    disabled?: boolean;
    className?: string;
};

const keyOf = (person: ChipPerson) => String(person.id);

/** Keeps the first of each id: results from several pages or searches can repeat people. */
export function uniqueById<T extends ChipPerson>(people: readonly T[]): T[] {
    const seen = new Set<string>();
    return people.filter((p) => {
        const key = keyOf(p);
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
    });
}

const PersonAvatar = ({ person, className, size }: {
    person: ChipPerson;
    className?: string;
    size?: "lg";
}) => (
    <Avatar className={className} size={size}>
        <AvatarImage src={person.avatar ?? undefined} />
        <AvatarFallback>{person.username[0]?.toUpperCase()}</AvatarFallback>
    </Avatar>
);

function PeopleChipsInput<T extends ChipPerson>({
    value,
    onValueChange,
    query,
    onQueryChange,
    results,
    loading = false,
    placeholder = "Search...",
    emptyText = "No one found",
    autoFocus,
    disabled,
    className,
}: PeopleChipsInputProps<T>) {
    const anchor = useComboboxAnchor();
    const withDropdown = results !== undefined;
    const items = React.useMemo(() => uniqueById(results ?? []), [results]);

    return (
        <Combobox
            multiple
            autoHighlight
            disabled={disabled}
            items={items}
            // The caller searches; the combobox must not filter a second time.
            filter={null}
            value={value}
            onValueChange={(next: T[]) => onValueChange(uniqueById(next))}
            inputValue={query}
            onInputValueChange={(next: string) => onQueryChange(next)}
            itemToStringValue={(person: T) => person.username}
            isItemEqualToValue={(a: T, b: T) => keyOf(a) === keyOf(b)}
            {...(!withDropdown && { open: false })}
        >
            <ComboboxChips ref={anchor} className={cn("w-full rounded-full", className)}>
                <ComboboxValue>
                    {(picked: T[]) => (
                        <>
                            {picked.map((person) => (
                                <ComboboxChip key={keyOf(person)} className="gap-2 border rounded-4xl md:h-10">
                                    <PersonAvatar person={person} className="md:size-8 size-5" />
                                    <span className="text-xs">{person.username}</span>
                                </ComboboxChip>
                            ))}
                            <ComboboxChipsInput
                                placeholder={picked.length === 0 ? placeholder : ""}
                                className="md:h-full h-10 w-full text-lg md:rounded-none rounded-4xl"
                                autoFocus={autoFocus}
                            />
                        </>
                    )}
                </ComboboxValue>
            </ComboboxChips>

            {withDropdown && (
                <ComboboxContent anchor={anchor} className="md:max-h-96 max-h-40">
                    <ComboboxEmpty>{loading ? "Searching..." : emptyText}</ComboboxEmpty>
                    <ComboboxList className="animate-[revealFromTop_0.3s_ease-out]">
                        {(person: T) => (
                            <ComboboxItem key={keyOf(person)} value={person} className="md:h-16">
                                <PersonAvatar person={person} size="lg" />
                                {person.username}
                            </ComboboxItem>
                        )}
                    </ComboboxList>
                </ComboboxContent>
            )}
        </Combobox>
    );
}

export default PeopleChipsInput;
