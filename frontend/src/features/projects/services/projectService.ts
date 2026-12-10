import { apiClient, toApiError } from "@/services/apiClient";
import type { Page } from "@/types";

import type {
  Project,
  ProjectCreateInput,
  ProjectListQuery,
  ProjectStats,
  ProjectUpdateInput,
} from "../types";

const BASE = "/projects";

/** Run a request and convert any failure into an ApiError. */
async function request<T>(call: () => Promise<{ data: T }>): Promise<T> {
  try {
    const { data } = await call();
    return data;
  } catch (error) {
    throw toApiError(error);
  }
}

function projectUrl(projectId: string): string {
  return `${BASE}/${encodeURIComponent(projectId)}`;
}

/** Convert the client query into backend query parameters (snake_case, no empties). */
export function toListParams(query: ProjectListQuery): Record<string, unknown> {
  const params: Record<string, unknown> = { page: query.page, page_size: query.pageSize };
  const search = query.search?.trim();
  if (search) params.search = search;
  if (query.statuses?.length) params.status = query.statuses;
  if (query.projectTypes?.length) params.project_type = query.projectTypes;
  if (query.includeArchived) params.include_archived = true;
  return params;
}

/** GET /projects — filtered, paginated, most recently updated first. */
export function listProjects(query: ProjectListQuery): Promise<Page<Project>> {
  return request(() => apiClient.get<Page<Project>>(BASE, { params: toListParams(query) }));
}

/** GET /projects/stats — dashboard counters. */
export function getProjectStats(): Promise<ProjectStats> {
  return request(() => apiClient.get<ProjectStats>(`${BASE}/stats`));
}

/** GET /projects/{id} */
export function getProject(projectId: string): Promise<Project> {
  return request(() => apiClient.get<Project>(projectUrl(projectId)));
}

/** POST /projects — 201 with the created project. */
export function createProject(input: ProjectCreateInput): Promise<Project> {
  return request(() => apiClient.post<Project>(BASE, input));
}

/** PATCH /projects/{id} — 409 `project_archived` if the project is archived. */
export function updateProject(projectId: string, input: ProjectUpdateInput): Promise<Project> {
  return request(() => apiClient.patch<Project>(projectUrl(projectId), input));
}

/** POST /projects/{id}/archive — 409 if already archived. */
export function archiveProject(projectId: string): Promise<Project> {
  return request(() => apiClient.post<Project>(`${projectUrl(projectId)}/archive`));
}

/** POST /projects/{id}/restore — returns the project in its previous status. */
export function restoreProject(projectId: string): Promise<Project> {
  return request(() => apiClient.post<Project>(`${projectUrl(projectId)}/restore`));
}

/**
 * DELETE /projects/{id} — 204. Only archived projects without requirements can
 * be deleted (409 `project_not_archived` / `project_has_requirements` otherwise).
 */
export async function deleteProject(projectId: string): Promise<void> {
  await request(() => apiClient.delete<void>(projectUrl(projectId)));
}

/** Service object so tests can replace individual calls with `vi.spyOn`. */
export const projectService = {
  listProjects,
  getProjectStats,
  getProject,
  createProject,
  updateProject,
  archiveProject,
  restoreProject,
  deleteProject,
};