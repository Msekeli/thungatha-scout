import { request } from "./scout-http-client";
import type { EmployerSource } from "../shared-contracts/employer-contracts";

export const employerSourceApiClient = {
  listSources: (employerId: string) =>
    request<EmployerSource[]>(`/api/v1/employers/${employerId}/sources`),
  listAllSources: () => request<EmployerSource[]>("/api/v1/employers/sources"),
  createSource: (employerId: string, payload: Record<string, unknown>) =>
    request<EmployerSource>(`/api/v1/employers/${employerId}/sources`, {
      method: "POST",
      body: JSON.stringify({ ...payload, employer_id: employerId }),
    }),
  activateSource: (employerId: string, sourceId: string) =>
    request<EmployerSource>(`/api/v1/employers/${employerId}/sources/${sourceId}/activate`, {
      method: "POST",
      body: JSON.stringify({
        confirm_employer_identity: true,
        confirm_cape_town_presence: true,
        confirm_official_source_relationship: true,
        confirm_source_permission: true,
        evidence_note:
          "Administrator confirmed employer identity, Cape Town presence, official source relationship, and permission to retrieve.",
      }),
    }),
  updateSource: (employerId: string, sourceId: string, payload: Record<string, unknown>) =>
    request<EmployerSource>(`/api/v1/employers/${employerId}/sources/${sourceId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};
