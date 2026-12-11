// DEMO DATA ONLY — used when the FastAPI backend is unreachable.
// Every page that falls back to this shows a "Demo data" banner.
import { AnalyticsSummary, Approval, Channel, MediaAsset, Notification, PipelineStage, Project, ScheduledVideo, Script, StoryboardScene, TeamMember, Thumbnail, Upload, UsageSummary } from "./types";

export const demoProjects: Project[] = [
  { id: "proj-1", title: "How AI Automates YouTube in 2026", topic: "AI automation", status: "in_review", stage: PipelineStage.PUBLISH_APPROVAL, channel_id: "ch-1", channel_name: "AI Explained", progress: 92, created_at: "2026-12-08T10:00:00Z", updated_at: "2026-12-10T08:00:00Z", scheduled_at: "2026-12-12T15:00:00Z", views: 0 },
  { id: "proj-2", title: "5 Free Tools to Edit Videos Faster", topic: "Video editing", status: "in_progress", stage: PipelineStage.EDITING, channel_id: "ch-1", channel_name: "AI Explained", progress: 64, created_at: "2026-12-09T09:00:00Z", updated_at: "2026-12-10T07:30:00Z", views: 0 },
  { id: "proj-3", title: "The Beginner's Guide to Passive Income", topic: "Finance", status: "published", stage: PipelineStage.PUBLISHED, channel_id: "ch-2", channel_name: "Money Lab", progress: 100, created_at: "2026-12-01T09:00:00Z", updated_at: "2026-12-05T12:00:00Z", views: 48200 },
  { id: "proj-4", title: "Why Your First 100 Subscribers Matter", topic: "Creator growth", status: "draft", stage: PipelineStage.SCRIPT, channel_id: "ch-1", channel_name: "AI Explained", progress: 28, created_at: "2026-12-10T06:00:00Z", updated_at: "2026-12-10T06:00:00Z", views: 0 },
];
export const demoAnalytics: AnalyticsSummary = { views: 128400, watch_hours: 9210, subscribers_gained: 1840, ctr: 6.8, videos_published: 24, revenue_estimate: 412.5 };
export const demoChannels: Channel[] = [
  { id: "ch-1", name: "AI Explained", handle: "@aiexplained", subscribers: 48200, connected: true },
  { id: "ch-2", name: "Money Lab", handle: "@moneylab", subscribers: 12900, connected: true },
  { id: "ch-3", name: "Tech Shorts", handle: "@techshorts", subscribers: 3200, connected: false },
];
export const demoScript: Script = {
  id: "script-1", project_id: "proj-1", title: "How AI Automates YouTube in 2026",
  content: "[HOOK — 0:00]\nWhat if your next YouTube video wrote, voiced, and edited itself?\n\n[INTRO — 0:15]\nIn this video we walk through a 12-stage AI pipeline — from idea to publish — with a human approving every step.\n\n[MAIN — 1:00]\nFirst, research. Then script. Then storyboard, voiceover, visuals, and edit. Nothing goes live without you.",
  word_count: 68, status: "pending",
  versions: [
    { id: "v1", version: 1, content: "First draft generated from topic.", created_at: "2026-12-08T10:30:00Z", author: "AI (gpt-4o)", note: "Initial draft" },
    { id: "v2", version: 2, content: "Revised hook and intro.", created_at: "2026-12-09T11:00:00Z", author: "Editor", note: "Stronger hook" },
  ],
  updated_at: "2026-12-09T11:00:00Z",
};
export const demoScenes: StoryboardScene[] = [
  { id: "sc-1", order: 1, title: "Hook", narration: "What if your next video made itself?", visual_prompt: "Futuristic studio, robot arm editing a timeline", duration_sec: 12 },
  { id: "sc-2", order: 2, title: "Pipeline overview", narration: "Twelve stages, one human in control.", visual_prompt: "Clean diagram of a 12-step pipeline", duration_sec: 20 },
  { id: "sc-3", order: 3, title: "Approval gate", narration: "Nothing publishes without your approval.", visual_prompt: "Hand pressing a green approve button", duration_sec: 15 },
];
export const demoMedia: MediaAsset[] = [
  { id: "m-1", name: "intro-broll.mp4", kind: "video", url: "#", size_bytes: 48200000, duration_sec: 24, created_at: "2026-12-09T10:00:00Z", tags: ["b-roll", "intro"] },
  { id: "m-2", name: "voiceover-v2.mp3", kind: "audio", url: "#", size_bytes: 8400000, duration_sec: 182, created_at: "2026-12-09T11:00:00Z", tags: ["voiceover"] },
  { id: "m-3", name: "thumbnail-a.png", kind: "image", url: "#", size_bytes: 1200000, created_at: "2026-12-09T12:00:00Z", tags: ["thumbnail"] },
];
export const demoThumbnails: Thumbnail[] = [
  { id: "t-1", project_id: "proj-1", image_url: "", ctr_estimate: 8.1, score: 91, selected: true },
  { id: "t-2", project_id: "proj-1", image_url: "", ctr_estimate: 6.4, score: 78, selected: false },
  { id: "t-3", project_id: "proj-1", image_url: "", ctr_estimate: 5.9, score: 71, selected: false },
];
export const demoUploads: Upload[] = [
  { id: "u-1", project_id: "proj-3", title: "The Beginner's Guide to Passive Income", status: "published", progress: 100, youtube_video_id: "dQw4w9WgXcQ", created_at: "2026-12-05T12:00:00Z" },
  { id: "u-2", project_id: "proj-1", title: "How AI Automates YouTube in 2026", status: "draft", progress: 100, created_at: "2026-12-10T08:00:00Z" },
];
export const demoSchedule: ScheduledVideo[] = [
  { id: "s-1", project_id: "proj-1", title: "How AI Automates YouTube in 2026", scheduled_at: "2026-12-12T15:00:00Z", channel_name: "AI Explained", status: "scheduled" },
  { id: "s-2", project_id: "proj-2", title: "5 Free Tools to Edit Videos Faster", scheduled_at: "2026-12-15T15:00:00Z", channel_name: "AI Explained", status: "scheduled" },
];
export const demoApprovals: Approval[] = [
  { id: "ap-1", project_id: "proj-1", stage: PipelineStage.PUBLISH_APPROVAL, kind: "publish", status: "pending", requested_by: "pipeline", created_at: "2026-12-10T08:00:00Z" },
  { id: "ap-2", project_id: "proj-1", stage: PipelineStage.UPLOAD, kind: "upload", status: "approved", requested_by: "pipeline", created_at: "2026-12-09T16:00:00Z", decided_at: "2026-12-09T17:00:00Z" },
  { id: "ap-3", project_id: "proj-2", stage: PipelineStage.SCRIPT, kind: "script", status: "revision_requested", requested_by: "editor", note: "Tighten the intro.", created_at: "2026-12-09T09:00:00Z" },
];
export const demoTeam: TeamMember[] = [
  { id: "tm-1", name: "Amina Khan", email: "amina@example.com", role: "editor", status: "active" },
  { id: "tm-2", name: "Bilal Ahmed", email: "bilal@example.com", role: "viewer", status: "invited" },
];
export const demoNotifications: Notification[] = [
  { id: "n-1", title: "Publish approval requested", body: "“How AI Automates YouTube in 2026” is waiting for your publish approval.", kind: "approval", read: false, created_at: "2026-12-10T08:00:00Z" },
  { id: "n-2", title: "Render complete", body: "“5 Free Tools to Edit Videos Faster” finished rendering.", kind: "render", read: false, created_at: "2026-12-10T07:30:00Z" },
  { id: "n-3", title: "Video published", body: "“The Beginner's Guide to Passive Income” is live.", kind: "publish", read: true, created_at: "2026-12-05T12:00:00Z" },
];
export const demoUsage: UsageSummary = { period: "December 2026", videos_generated: 24, minutes_rendered: 312, tokens_used: 1840000, api_calls: 1290, quota: 100, used: 62 };
