import type { RequirementPriority } from "./types";

/** Validation limits — must match backend/app/models/requirement.py. */
export const REQUIREMENT_TITLE_MAX_LENGTH = 200;
export const REQUIREMENT_DESCRIPTION_MAX_LENGTH = 10000;

export const REQUIREMENT_PRIORITY_LABELS: Record<RequirementPriority, string> = {
  CRITICAL: "Critical",
  HIGH: "High",
  MEDIUM: "Medium",
  LOW: "Low",
};

/** Highest first — the same order the backend uses for listing. */
export const REQUIREMENT_PRIORITIES = Object.keys(
  REQUIREMENT_PRIORITY_LABELS,
) as RequirementPriority[];

export const DEFAULT_REQUIREMENT_PRIORITY: RequirementPriority = "MEDIUM";

export function isRequirementPriority(value: unknown): value is RequirementPriority {
  return typeof value === "string" && value in REQUIREMENT_PRIORITY_LABELS;
}