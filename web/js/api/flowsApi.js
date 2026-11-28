import { getJson, postJson } from "./client.js";

export async function getFlowStatus() {
  return getJson("/api/flows/status");
}

export async function getFlowIntegrations() {
  return getJson("/api/flows/integrations");
}

export async function getFlowHistory() {
  return getJson("/api/flows/history");
}

export async function getFlowsState() {
  const [status, integrations, history] = await Promise.all([
    getFlowStatus(),
    getFlowIntegrations(),
    getFlowHistory(),
  ]);
  if (!status.response.ok || !status.payload?.success) {
    throw new Error(status.payload?.error || "Não foi possível carregar o fluxo.");
  }
  return {
    status: status.payload,
    integrations: integrations.payload,
    history: history.payload,
  };
}

export function startWorkflow(payload) {
  return postJson("/api/flows/start", payload);
}

export function runFlowStage(stageId, payload = {}) {
  return postJson(`/api/flows/stages/${stageId}/run`, payload);
}

export function cancelWorkflowRun() {
  return postJson("/api/flows/cancel");
}
