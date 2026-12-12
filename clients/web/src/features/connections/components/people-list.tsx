import { Fragment, type ReactNode } from "react";
import type { UserMinimal } from "@campus/api";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import EmptyState from "@/shared/components/empty-state";

type Props<T> = {
  items: T[];
  isLoading: boolean;
  hasNextPage?: boolean;
  isFetchingNextPage?: boolean;
  fetchNextPage?: () => void;
  emptyTitle: string;
  emptyDescription?: string;
  renderItem: (item: T) => ReactNode;
  keyOf: (item: T) => string | number;
};

/** A paged list with loading, empty and "Load more". Rows come from `renderItem` (usually a PersonRow). */
export function PeopleList<T = UserMinimal>({
  items, isLoading, hasNextPage, isFetchingNextPage, fetchNextPage,
  emptyTitle, emptyDescription, renderItem, keyOf,
}: Props<T>) {
  if (isLoading) {
    return <div className="flex justify-center p-6"><Spinner /></div>;
  }
  if (!items.length) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }
  return (
    <div className="flex flex-col">
      <ul className="flex flex-col divide-y">
        {items.map((item) => <Fragment key={keyOf(item)}>{renderItem(item)}</Fragment>)}
      </ul>
      {hasNextPage && (
        <Button variant="ghost" className="self-center mt-2" onClick={fetchNextPage} disabled={isFetchingNextPage}>
          {isFetchingNextPage ? <Spinner /> : "Load more"}
        </Button>
      )}
    </div>
  );
}

export default PeopleList;
