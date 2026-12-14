import { Fragment, type ReactNode } from "react";
import type { UserMinimal } from "@campus/api";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import EmptyState from "@/shared/components/empty-state";
// import { Skeleton } from "design/components/ui/skeleton";
import { Skeleton } from "design/components/ui/skeleton";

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

export function PeopleListSkeleton() {
  return (
    <div className="h-14 w-full flex justify-between items-center">
      <div className="flex items-center gap-2.5">
        <Skeleton className="h-12 w-12 rounded-full" />
        <div className="w-30 flex flex-col gap-1">
          <Skeleton className="h-4 w-40" />
          <Skeleton className="h-4 w-1/2" />
        </div>
      </div>
      <Skeleton className="h-8 w-18 rounded-md" />
    </div>
  )
}

/** A paged list with loading, empty and "Load more". Rows come from `renderItem` (usually a PersonRow). */
export function PeopleList<T = UserMinimal>({
  items, isLoading, hasNextPage, isFetchingNextPage, fetchNextPage,
  emptyTitle, emptyDescription, renderItem, keyOf,
}: Props<T>) {
  if (isLoading) {
    return (
      <div>
        {Array(10).fill(0).map((_, index) => (
          <PeopleListSkeleton key={index} />
        ))}
      </div>
    );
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
