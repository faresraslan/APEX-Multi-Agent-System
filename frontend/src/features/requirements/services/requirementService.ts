import { apiClient, toApiError } from "@/services/apiClient";

import type {
  Requirement,
  RequirementCreateInput,
  RequirementList,
  RequirementUpdateInput,
} from "../types";

/** Run a request and convert any failure into an ApiError. */
async function request<T>(call: () => Promise<{ data: T }>): Promise<T> {
  try {
    const { data } = await call();
    return data;
  } catch (error) {
    throw toApiError(error);
  }
}

function requirementsUrl(projectId: string): string {
  return `/projects/${encodeURIComponent(projectId)}/requirements`;
}

function requirementUrl(projectId: string, requirementId: string): string {
  return `${requirementsUrl(projectId)}/${encodeURIComponent(requirementId)}`;
}

/** GET /projects/{id}/requirements — readable for archived projects too. */
export function listRequirements(projectId: string): Promise<RequirementList> {
  return request(() => apiClient.get<RequirementList>(requirementsUrl(projectId)));
}

/** GET /projects/{id}/requirements/{rid} — 404 if it belongs to another project. */
export function getRequirement(projectId: string, requirementId: string): Promise<Requirement> {
  return request(() => apiClient.get<Requirement>(requirementUrl(projectId, requirementId)));
}

/** POST /projects/{id}/requirements — 409 `project_archived` for archived projects. */
export function createRequirement(
  projectId: string,
  input: RequirementCreateInput,
): Promise<Requirement> {
  return request(() => apiClient.post<Requirement>(requirementsUrl(projectId), input));
}

/** PATCH /projects/{id}/requirements/{rid} */
export function updateRequirement(
  projectId: string,
  requirementId: string,
  input: RequirementUpdateInput,
): Promise<Requirement> {
  return request(() =>
    apiClient.patch<Requirement>(requirementUrl(projectId, requirementId), input),
  );
}

/** DELETE /projects/{id}/requirements/{rid} — 204. */
export async function deleteRequirement(projectId: string, requirementId: string): Promise<void> {
  await request(() => apiClient.delete<void>(requirementUrl(projectId, requirementId)));
}

/** Service object so tests can replace individual calls with `vi.spyOn`. */
export const requirementService = {
  listRequirements,
  getRequirement,
  createRequirement,
  updateRequirement,
  deleteRequirement,
};