import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "design/components/ui/empty";

/** Placeholder for a category tab that has a room but isn't built yet. */
export function ComingSoon({ label }: { label: string }) {
    return (
        <Empty>
            <EmptyHeader>
                <EmptyTitle>{label} notifications</EmptyTitle>
                <EmptyDescription>Coming soon. For now they show under All.</EmptyDescription>
            </EmptyHeader>
        </Empty>
    );
}

export default ComingSoon;
