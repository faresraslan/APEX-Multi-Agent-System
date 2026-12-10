import { useCallback } from "react";

import { useAsyncResource, type AsyncResource } from "@/hooks/useAsyncResource";
import type { Page } from "@/types";

import { projectService } from "../services/projectService";
import type { Project, ProjectListQuery, ProjectStats } from "../types";

/** Stable identity of a list query, so equal filters do not trigger a refetch. */
function queryKey(query: ProjectListQuery): string {
  return JSON.stringify({
    page: query.page,
    pageSize: query.pageSize,
    search: query.search?.trim() ?? "",
    statuses: [...(query.statuses ?? [])].sort(),
    projectTypes: [...(query.projectTypes ?? [])].sort(),
    includeArchived: query.includeArchived ?? false,
  });
}

/** One page of projects for the given filters; refetches when the filters change. */
export function useProjectList(query: ProjectListQuery): AsyncResource<Page<Project>> {
  const key = queryKey(query);
  const fetcher = useCallback(
    () => projectService.listProjects(JSON.parse(key) as ProjectListQuery),
    [key],
  );
  return useAsyncResource(fetcher, { key, keepPreviousData: true });
}

/** Dashboard counters (total / active / completed / archived). */
export function useProjectStats(): AsyncResource<ProjectStats> {
  return useAsyncResource(projectService.getProjectStats);
}

/**
 * A single project. Refetches when `projectId` changes; use `setData` with the
 * body returned by a mutation so the page never shows stale details.
 */
export function useProject(projectId: string): AsyncResource<Project> {
  const fetcher = useCallback(() => projectService.getProject(projectId), [projectId]);
  return useAsyncResource(fetcher, { key: projectId });
}
