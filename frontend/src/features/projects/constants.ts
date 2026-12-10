import type { EditableProjectStatus, ProjectStatus, ProjectType } from "./types";

/** Validation limits — must match backend/app/models/project.py. */
export const PROJECT_NAME_MAX_LENGTH = 120;
export const PROJECT_DESCRIPTION_MAX_LENGTH = 5000;
/** Backend limit for the `search` query parameter. */
export const PROJECT_SEARCH_MAX_LENGTH = 120;

/** Pagination — backend default is 20, maximum is 100. */
export const PROJECT_LIST_DEFAULT_PAGE_SIZE = 20;
export const PROJECT_LIST_MAX_PAGE_SIZE = 100;

export const PROJECT_TYPE_LABELS: Record<ProjectType, string> = {
  WEB_APPLICATION: "Web Application",
  DESKTOP_APPLICATION: "Desktop Application",
  MOBILE_APPLICATION: "Mobile Application",
  API_BACKEND: "API / Backend",
  AI_MACHINE_LEARNING: "AI / Machine Learning",
  DATA_ENGINEERING: "Data Engineering",
  AUTOMATION: "Automation",
  PYTHON_APPLICATION: "Python Application",
  OTHER: "Other",
};

export const PROJECT_STATUS_LABELS: Record<ProjectStatus, string> = {
  DRAFT: "Draft",
  PLANNING: "Planning",
  IN_PROGRESS: "In Progress",
  PAUSED: "Paused",
  COMPLETED: "Completed",
  ARCHIVED: "Archived",
};

/** Display order for selects and filters. */
export const PROJECT_TYPES = Object.keys(PROJECT_TYPE_LABELS) as ProjectType[];
export const PROJECT_STATUSES = Object.keys(PROJECT_STATUS_LABELS) as ProjectStatus[];

/** Statuses selectable in create/edit forms (ARCHIVED is set by the archive action). */
export const EDITABLE_PROJECT_STATUSES: EditableProjectStatus[] = [
  "DRAFT",
  "PLANNING",
  "IN_PROGRESS",
  "PAUSED",
  "COMPLETED",
];

export function isProjectType(value: unknown): value is ProjectType {
  return typeof value === "string" && value in PROJECT_TYPE_LABELS;
}

export function isProjectStatus(value: unknown): value is ProjectStatus {
  return typeof value === "string" && value in PROJECT_STATUS_LABELS;
}

export function isEditableProjectStatus(value: unknown): value is EditableProjectStatus {
  return isProjectStatus(value) && value !== "ARCHIVED";
}