import type { PaginationQuery, SortDirection } from "../../../shared-contracts/src/index.ts";

export interface ResolvedPagination {
  page: number;
  pageSize: number;
  skip: number;
  take: number;
  sortBy?: string;
  sortDir: SortDirection;
}

export function resolvePagination(
  query: PaginationQuery | undefined,
  options?: {
    defaultPageSize?: number;
    maxPageSize?: number;
    allowedSortBy?: readonly string[];
  },
): ResolvedPagination {
  const defaultPageSize = options?.defaultPageSize ?? 20;
  const maxPageSize = options?.maxPageSize ?? 100;
  const page = Math.max(1, Math.trunc(query?.page ?? 1));
  const requestedPageSize = Math.max(1, Math.trunc(query?.pageSize ?? defaultPageSize));
  const pageSize = Math.min(maxPageSize, requestedPageSize);
  const sortBy = options?.allowedSortBy?.includes(query?.sortBy ?? "") ? query?.sortBy : undefined;
  const sortDir: SortDirection = query?.sortDir === "ASC" ? "ASC" : "DESC";

  return {
    page,
    pageSize,
    skip: (page - 1) * pageSize,
    take: pageSize,
    sortBy,
    sortDir,
  };
}

export function toPagedResponse<T>(resolved: ResolvedPagination, total: number, items: T[]) {
  return {
    page: resolved.page,
    pageSize: resolved.pageSize,
    total,
    hasMore: resolved.skip + items.length < total,
    items,
  };
}
