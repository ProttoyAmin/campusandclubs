import { Input } from "design/components/ui/input";

/** The search box above a followers/following list. */
export function PeopleSearch({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <Input
      type="search"
      placeholder="Search"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="mb-2"
    />
  );
}

export default PeopleSearch;
