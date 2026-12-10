/**
 * Requirement API contracts mirrored from backend/app/schemas/requirement.py
 * and backend/app/models/enums.py. Keep these in sync with the backend.
 */

export type RequirementPriority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

/** `RequirementRead` */
export interface Requirement {
  id: string;
  project_id: string;
  title: string;
  description: string;
  priority: RequirementPriority;
  /** ISO-8601 UTC timestamps. */
  created_at: string;
  updated_at: string;
}

/** GET /projects/{id}/requirements — ordered CRITICAL → LOW, then oldest first. */
export interface RequirementList {
  items: Requirement[];
  total: number;
}

/** Body of POST /projects/{id}/requirements (`RequirementCreate`). */
export interface RequirementCreateInput {
  title: string;
  description: string;
  priority?: RequirementPriority;
}

/** Body of PATCH .../requirements/{rid} (`RequirementUpdate`). At least one field; none null. */
export interface RequirementUpdateInput {
  title?: string;
  description?: string;
  priority?: RequirementPriority;
}