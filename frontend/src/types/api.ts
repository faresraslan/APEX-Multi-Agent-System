/**
 * Generic API contracts mirrored from backend/app/schemas/common.py.
 * Keep these in sync with the Pydantic schemas.
 */

/** One page of a paginated collection (backend `Page[T]`). */
export interface Page<T> {
  items: T[];
  total: number;
  /** 1-based page number. */
  page: number;
  page_size: number;
  /** 0 when the collection is empty. */
  total_pages: number;
}