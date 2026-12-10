/**
 * Project API contracts mirrored from backend/app/schemas/project.py and
 * backend/app/models/enums.py. Keep these in sync with the backend.
 */

export type ProjectType =
  | "WEB_APPLICATION"
  | "DESKTOP_APPLICATION"
  | "MOBILE_APPLICATION"
  | "API_BACKEND"
  | "AI_MACHINE_LEARNING"
  | "DATA_ENGINEERING"
  | "AUTOMATION"
  | "PYTHON_APPLICATION"
  | "OTHER";

export type ProjectStatus =
  | "DRAFT"
  | "PLANNING"
  | "IN_PROGRESS"
  | "PAUSED"
  | "COMPLETED"
  | "ARCHIVED";

/** Statuses a client may set directly (ARCHIVED only via the archive endpoint). */
export type EditableProjectStatus = Exclude<ProjectStatus, "ARCHIVED">;

/** `ProjectRead` — returned by every project endpoint except DELETE. */
export interface Project {
  id: string;
  name: string;
  description: string | null;
  project_type: ProjectType;
  status: ProjectStatus;
  /** Status the project had before it was archived; null when not archived. */
  status_before_archive: EditableProjectStatus | null;
  /** Reserved for future authentication; always null for now. */
  owner_id: string | null;
  requirement_count: number;
  /** ISO-8601 UTC timestamps. */
  created_at: string;
  updated_at: string;
  archived_at: string | null;
}

/** Body of POST /projects (`ProjectCreate`). */
export interface ProjectCreateInput {
  name: string;
  description?: string | null;
  project_type: ProjectType;
  status?: EditableProjectStatus;
}

/**
 * Body of PATCH /projects/{id} (`ProjectUpdate`). Only provided fields change;
 * at least one is required. `description: null` clears the description.
 */
export interface ProjectUpdateInput {
  name?: string;
  description?: string | null;
  project_type?: ProjectType;
  status?: EditableProjectStatus;
}

/** GET /projects/stats (`ProjectStats`). Active = DRAFT + PLANNING + IN_PROGRESS + PAUSED. */
export interface ProjectStats {
  total: number;
  active: number;
  completed: number;
  archived: number;
  by_status: Record<ProjectStatus, number>;
}

/** Filters and pagination for GET /projects (camelCase on the client). */
export interface ProjectListQuery {
  /** 1-based page number. */
  page: number;
  pageSize: number;
  search?: string;
  /** Any of these statuses. Including ARCHIVED shows archived projects. */
  statuses?: ProjectStatus[];
  projectTypes?: ProjectType[];
  /** Include archived projects when no status filter is given. */
  includeArchived?: boolean;
}