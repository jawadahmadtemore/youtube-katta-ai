import axios, { AxiosError } from "axios";
import type { AnalyticsSummary, ApiKey, Approval, ApprovalStatus, Channel, MediaAsset, Notification, PipelineStage, Project, Provider, ScheduledVideo, Script, SeoAnalysis, StoryboardScene, TeamMember, Thumbnail, Upload, UsageSummary, User } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const api = axios.create({ baseURL: `${API_URL}/api/v1`, timeout: 30000, headers: { "Content-Type": "application/json" } });

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("yt_autopilot_token");
}
export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) localStorage.setItem("yt_autopilot_token", token);
  else localStorage.removeItem("yt_autopilot_token");
}
api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
api.interceptors.response.use((r) => r, (err: AxiosError) => {
  if (err.response?.status === 401 && typeof window !== "undefined") {
    setToken(null);
    if (!window.location.pathname.startsWith("/login")) window.location.href = "/login";
  }
  return Promise.reject(err);
});
export function apiErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { detail?: string | { msg?: string }[] } | undefined;
    if (typeof data?.detail === "string") return data.detail;
    if (Array.isArray(data?.detail)) return data.detail[0]?.msg || "Validation error";
    if (err.code === "ERR_NETWORK" || !err.response) return "Cannot reach the API — check NEXT_PUBLIC_API_URL and that the backend is running.";
    return `Request failed (${err.response?.status})`;
  }
  return err instanceof Error ? err.message : "Something went wrong";
}

// --- Auth ---
export const authApi = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; token_type: string; user: User }>("/auth/login", { email, password }),
  register: (name: string, email: string, password: string) =>
    api.post<{ access_token: string; token_type: string; user: User }>("/auth/register", { name, email, password }),
  me: () => api.get<User>("/auth/me"),
  logout: () => { setToken(null); },
};
// --- Projects ---
export const projectsApi = {
  list: (params?: { status?: string; search?: string }) => api.get<Project[]>("/projects", { params }),
  get: (id: string) => api.get<Project>(`/projects/${id}`),
  create: (data: { title: string; topic: string; description?: string; channel_id?: string }) => api.post<Project>("/projects", data),
  update: (id: string, data: Partial<Project>) => api.patch<Project>(`/projects/${id}`, data),
  remove: (id: string) => api.delete(`/projects/${id}`),
  advance: (id: string, stage: PipelineStage) => api.post<Project>(`/projects/${id}/advance`, { stage }),
};
// --- Research / Studio ---
export const researchApi = {
  generateIdeas: (data: { topic: string; channel_id?: string; count?: number }) => api.post<{ ideas: string[] }>("/research/ideas", data),
  researchTopic: (data: { topic: string; source_url?: string; youtube_url?: string; article_url?: string }) =>
    api.post<{ summary: string; facts: string[]; sources: string[] }>("/research/topic", data),
  generateFromUrl: (data: { url: string; kind: "website" | "article" | "youtube" }) =>
    api.post<{ title: string; outline: string[] }>("/research/from-url", data),
};
// --- Scripts ---
export const scriptsApi = {
  list: (projectId?: string) => api.get<Script[]>("/scripts", { params: projectId ? { project_id: projectId } : undefined }),
  get: (id: string) => api.get<Script>(`/scripts/${id}`),
  generate: (data: { project_id: string; prompt: string; provider?: string; model?: string; tone?: string; length?: string }) =>
    api.post<Script>("/scripts/generate", data),
  update: (id: string, data: { content: string; note?: string }) => api.put<Script>(`/scripts/${id}`, data),
  versions: (id: string) => api.get<Script["versions"]>(`/scripts/${id}/versions`),
  restoreVersion: (id: string, version: number) => api.post<Script>(`/scripts/${id}/versions/${version}/restore`),
};
// --- Storyboard / voice / visuals / rendering ---
export const storyboardApi = {
  get: (projectId: string) => api.get<StoryboardScene[]>(`/storyboards/${projectId}`),
  generate: (projectId: string) => api.post<StoryboardScene[]>(`/storyboards/${projectId}/generate`),
  updateScene: (projectId: string, sceneId: string, data: Partial<StoryboardScene>) => api.patch<StoryboardScene>(`/storyboards/${projectId}/scenes/${sceneId}`, data),
};
export const voiceApi = {
  generate: (data: { project_id: string; script_id: string; voice?: string; provider?: string; model?: string }) =>
    api.post<{ audio_url: string; duration_sec: number }>("/voice/generate", data),
  listVoices: () => api.get<{ id: string; name: string; language: string }[]>("/voice/voices"),
};
export const visualsApi = {
  generate: (data: { project_id: string; prompt: string; provider?: string; model?: string }) =>
    api.post<MediaAsset[]>("/visuals/generate", data),
  list: (projectId: string) => api.get<MediaAsset[]>(`/visuals/${projectId}`),
};
export const renderApi = {
  start: (projectId: string) => api.post<{ job_id: string; status: string }>(`/render/${projectId}/start`),
  status: (jobId: string) => api.get<{ status: string; progress: number; video_url?: string }>(`/render/jobs/${jobId}`),
};
// --- Thumbnails / SEO ---
export const thumbnailsApi = {
  list: (projectId: string) => api.get<Thumbnail[]>(`/thumbnails/${projectId}`),
  generate: (data: { project_id: string; title: string; provider?: string; model?: string }) => api.post<Thumbnail[]>("/thumbnails/generate", data),
  select: (id: string) => api.post<Thumbnail>(`/thumbnails/${id}/select`),
};
export const seoApi = {
  analyze: (data: { project_id: string; title: string; description?: string }) => api.post<SeoAnalysis>("/seo/analyze", data),
  suggestTitles: (topic: string) => api.post<{ titles: string[] }>("/seo/titles", { topic }),
};
// --- Channels / uploads / scheduling ---
export const channelsApi = {
  list: () => api.get<Channel[]>("/channels"),
  connect: (data: { youtube_channel_id: string; name: string }) => api.post<Channel>("/channels/connect", data),
  disconnect: (id: string) => api.delete(`/channels/${id}`),
};
export const uploadsApi = {
  list: () => api.get<Upload[]>("/uploads"),
  uploadDraft: (projectId: string) => api.post<Upload>(`/uploads/${projectId}/draft`),
  publish: (uploadId: string) => api.post<Upload>(`/uploads/${uploadId}/publish`),
};
export const schedulingApi = {
  list: () => api.get<ScheduledVideo[]>("/schedule"),
  schedule: (data: { project_id: string; scheduled_at: string }) => api.post<ScheduledVideo>("/schedule", data),
  cancel: (id: string) => api.delete(`/schedule/${id}`),
};
// --- Approvals (mandatory human gate; upload and publish are separate) ---
export const approvalsApi = {
  list: (projectId?: string) => api.get<Approval[]>("/approvals", { params: projectId ? { project_id: projectId } : undefined }),
  decide: (id: string, decision: ApprovalStatus, note?: string) =>
    api.post<Approval>(`/approvals/${id}/decide`, { decision, note }),
  request: (data: { project_id: string; stage: PipelineStage; kind: Approval["kind"]; note?: string }) =>
    api.post<Approval>("/approvals", data),
};
// --- Analytics / providers / settings / usage / notifications / team / keys / media ---
export const analyticsApi = {
  summary: (params?: { channel_id?: string; days?: number }) => api.get<AnalyticsSummary>("/analytics/summary", { params }),
  timeseries: (days = 30) => api.get<{ date: string; views: number; subscribers: number }[]>(`/analytics/timeseries?days=${days}`),
};
export const providersApi = {
  list: () => api.get<Provider[]>("/providers"),
  update: (id: string, data: Partial<Provider>) => api.patch<Provider>(`/providers/${id}`, data),
  test: (id: string) => api.post<{ ok: boolean; latency_ms: number }>(`/providers/${id}/test`),
};
export const settingsApi = {
  get: () => api.get<{ default_channel_id?: string; auto_schedule: boolean; language: string; timezone: string }>("/settings"),
  update: (data: Record<string, unknown>) => api.put("/settings", data),
};
export const usageApi = { summary: () => api.get<UsageSummary>("/usage") };
export const notificationsApi = {
  list: () => api.get<Notification[]>("/notifications"),
  markRead: (id: string) => api.post(`/notifications/${id}/read`),
  markAllRead: () => api.post("/notifications/read-all"),
};
export const teamApi = {
  list: () => api.get<TeamMember[]>("/team"),
  invite: (email: string, role: string) => api.post<TeamMember>("/team/invite", { email, role }),
  remove: (id: string) => api.delete(`/team/${id}`),
};
export const apiKeysApi = {
  list: () => api.get<ApiKey[]>("/api-keys"),
  create: (name: string) => api.post<ApiKey & { key: string }>("/api-keys", { name }),
  revoke: (id: string) => api.delete(`/api-keys/${id}`),
};
export const mediaApi = {
  list: (projectId?: string) => api.get<MediaAsset[]>("/media", { params: projectId ? { project_id: projectId } : undefined }),
  upload: (file: File, projectId?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (projectId) form.append("project_id", projectId);
    return api.post<MediaAsset>("/media/upload", form, { headers: { "Content-Type": "multipart/form-data" } });
  },
  remove: (id: string) => api.delete(`/media/${id}`),
};
