/**
 * In the post composer, with exactly one club picked: file the post under
 * one of the club's units. Lists the units the author may post in: all of
 * them with "Create posts" club-wide, otherwise the ones a unit role (or
 * leading the unit) allows. Hidden while the club has Units off.
 */
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "design/components/ui/select";
import { clubCan, clubCanIn } from "@/features/club/access";
import { useClub } from "@/features/club/hooks/club.hooks";
import { useClubUnits } from "@/features/club/hooks/units.hooks";

const NONE = "none";

type Props = {
    club: { id: string | number; slug: string };
    value: number | null;
    onChange: (unitId: number | null) => void;
};

const UnitPostPicker = ({ club, value, onChange }: Props) => {
    const { data: detail } = useClub(club.slug);
    const unitsOn = Boolean(detail?.modules?.includes("units"));
    const { data } = useClubUnits(String(club.id), { enabled: unitsOn });
    if (!unitsOn || !detail || !data) return null;

    const clubWide = clubCan(detail, "posts.create");
    const units = data.units.filter((u) => clubWide || clubCanIn(detail, "posts.create", u.id));
    if (units.length === 0) return null;

    const items = [
        ...(clubWide ? [{ value: NONE, label: `No ${data.unit_label.replace(/s$/, "").toLowerCase()}` }] : []),
        ...units.map((u) => ({ value: String(u.id), label: `${"– ".repeat(u.depth - 1)}${u.name}` })),
    ];

    return (
        <div className="flex flex-col gap-1">
            <Select
                items={items}
                value={value ? String(value) : clubWide ? NONE : null}
                onValueChange={(v) => onChange(!v || v === NONE ? null : Number(v))}
            >
                <SelectTrigger size="sm" className="w-fit text-xs" aria-label={`Post in a ${data.unit_label}`}>
                    <SelectValue placeholder={`Pick a ${data.unit_label.replace(/s$/, "").toLowerCase()}`} />
                </SelectTrigger>
                <SelectContent alignItemWithTrigger={false}>
                    {items.map((item) => (
                        <SelectItem key={item.value} value={item.value}>
                            {item.label}
                        </SelectItem>
                    ))}
                </SelectContent>
            </Select>
            {!clubWide && !value && (
                <span className="text-xs text-muted-foreground">
                    You can post in this club only inside your {data.unit_label.toLowerCase()}.
                </span>
            )}
        </div>
    );
};

export default UnitPostPicker;
