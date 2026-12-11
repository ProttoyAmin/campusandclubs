/**
 * DataTable, after https://ui.shadcn.com/docs/components/base/data-table
 * (TanStack Table v9). No pagination: the caller passes the rows it has
 * (a "Load more" button can append to `data` later).
 *
 * Usage:
 *   const col = createDataTableColumnHelper<Member>();
 *   const columns = col.columns([col.accessor("username", { ... }), ...]);
 *   <DataTable columns={columns} data={members} searchColumn="username" />
 */
import * as React from "react"
import {
  columnFilteringFeature,
  createColumnHelper,
  createFilteredRowModel,
  createSortedRowModel,
  filterFn_includesString,
  rowSortingFeature,
  rowSelectionFeature,
  sortFn_alphanumeric,
  sortFn_text,
  tableFeatures,
  useTable,
  type Column,
  type ColumnDef,
  type RowData,
  type RowSelectionState,
  type Updater,
} from "@tanstack/react-table"
import { ArrowDown, ArrowUp, ArrowUpDown, Search } from "lucide-react"

import { cn } from "../../lib/utils"
import { Button } from "./button"
import { Input } from "./input"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "./table"

/* -------------------------------------------------------------------------- */
/*                                  Features                                  */
/* -------------------------------------------------------------------------- */

/** Sorting and per-column filtering. Add features here, not per table. */
export const dataTableFeatures = tableFeatures({
  rowSortingFeature,
  columnFilteringFeature,
  rowSelectionFeature,
  sortedRowModel: createSortedRowModel(),
  filteredRowModel: createFilteredRowModel(),
  sortFns: {
    alphanumeric: sortFn_alphanumeric,
    text: sortFn_text,
  },
  filterFns: {
    includesString: filterFn_includesString,
  },
})

export type DataTableFeatures = typeof dataTableFeatures

/** Column helper bound to the DataTable's features. */
export function createDataTableColumnHelper<TData extends RowData>() {
  return createColumnHelper<DataTableFeatures, TData>()
}

/* -------------------------------------------------------------------------- */
/*                                Column header                               */
/* -------------------------------------------------------------------------- */

/** A header that sorts its column on click (asc -> desc -> asc ...). */
export function DataTableColumnHeader<TData extends RowData, TValue>({
  column,
  title,
  className,
}: {
  column: Column<DataTableFeatures, TData, TValue>
  title: string
  className?: string
}) {
  if (!column.getCanSort()) {
    return <div className={cn("text-sm font-medium", className)}>{title}</div>
  }

  const sorted = column.getIsSorted()
  const Icon = sorted === "asc" ? ArrowUp : sorted === "desc" ? ArrowDown : ArrowUpDown

  return (
    <Button
      variant="ghost"
      size="sm"
      className={cn("-ml-3 h-8", className)}
      onClick={() => column.toggleSorting(sorted === "asc")}
    >
      {title}
      <Icon className="ml-1 size-3.5" />
    </Button>
  )
}

/* -------------------------------------------------------------------------- */
/*                                  DataTable                                 */
/* -------------------------------------------------------------------------- */

/** `{ [rowId]: true }` for each ticked row. */
export type { RowSelectionState }

export type DataTableProps<TData extends RowData> = {
  columns: ColumnDef<DataTableFeatures, TData>[]
  data: TData[]
  /** Column id whose filter the search box drives (needs a `filterFn`). */
  searchColumn?: string
  searchPlaceholder?: string
  /** Extra controls next to the search box. */
  toolbar?: React.ReactNode
  /** Under the table, e.g. a "Load more" button or a count. */
  footer?: React.ReactNode
  onRowClick?: (row: TData) => void
  emptyMessage?: React.ReactNode
  className?: string
  /**
   * A stable id per row (e.g. `(m) => m.id`). Selection is keyed by it, so
   * it survives refetches and filtering. Defaults to the row index.
   */
  getRowId?: (row: TData, index: number) => string
  /** Controlled selection: `{ [rowId]: true }`. Leave out to let the table own it. */
  rowSelection?: RowSelectionState
  onRowSelectionChange?: (selection: RowSelectionState) => void
  /** Which rows can be ticked (default: all). */
  enableRowSelection?: boolean | ((row: TData) => boolean)
}

export function DataTable<TData extends RowData>({
  columns,
  data,
  searchColumn,
  searchPlaceholder = "Search…",
  toolbar,
  footer,
  onRowClick,
  emptyMessage = "No results.",
  className,
  getRowId,
  rowSelection,
  onRowSelectionChange,
  enableRowSelection,
}: DataTableProps<TData>) {
  const selectionRef = React.useRef(rowSelection)
  selectionRef.current = rowSelection
  const handleSelectionChange = React.useCallback(
    (updater: Updater<RowSelectionState>) => {
      const next = typeof updater === "function" ? updater(selectionRef.current ?? {}) : updater
      onRowSelectionChange?.(next)
    },
    [onRowSelectionChange],
  )

  const table = useTable(
    {
      features: dataTableFeatures,
      columns,
      data,
      ...(getRowId ? { getRowId: (row: TData, index: number) => getRowId(row, index) } : {}),
      ...(enableRowSelection !== undefined
        ? {
            enableRowSelection:
              typeof enableRowSelection === "function"
                ? (row: { original: TData }) => enableRowSelection(row.original)
                : enableRowSelection,
          }
        : {}),
      ...(rowSelection !== undefined
        ? { state: { rowSelection }, onRowSelectionChange: handleSelectionChange }
        : {}),
    },
    (state) => state,
  )

  const searchable = searchColumn ? table.getColumn(searchColumn) : undefined
  const rows = table.getRowModel().rows

  return (
    <div className={cn("space-y-3", className)}>
      {(searchable || toolbar) && (
        <div className="flex items-center gap-2">
          {searchable && (
            <div className="relative w-full max-w-sm">
              <Search className="text-muted-foreground pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2" />
              <Input
                value={(searchable.getFilterValue() as string | undefined) ?? ""}
                onChange={(event) => searchable.setFilterValue(event.target.value)}
                placeholder={searchPlaceholder}
                className="pl-8"
              />
            </div>
          )}
          {toolbar}
        </div>
      )}

      <div className="rounded-md border">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <TableHead key={header.id}>
                    {header.isPlaceholder ? null : <table.FlexRender header={header} />}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {rows.length > 0 ? (
              rows.map((row) => (
                <TableRow
                  key={row.id}
                  data-state={row.getIsSelected() ? "selected" : undefined}
                  className={onRowClick ? "cursor-pointer" : undefined}
                  onClick={onRowClick ? () => onRowClick(row.original) : undefined}
                >
                  {row.getAllCells().map((cell) => (
                    <TableCell key={cell.id}>
                      <table.FlexRender cell={cell} />
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell colSpan={columns.length} className="h-24 text-center text-muted-foreground">
                  {emptyMessage}
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {footer}
    </div>
  )
}
