export enum PipelineStage {
  IDEA = "IDEA", RESEARCH = "RESEARCH", SCRIPT = "SCRIPT", STORYBOARD = "STORYBOARD",
  VOICEOVER = "VOICEOVER", VISUALS = "VISUALS", EDITING = "EDITING", THUMBNAIL = "THUMBNAIL",
  SEO = "SEO", UPLOAD = "UPLOAD", PUBLISH_APPROVAL = "PUBLISH_APPROVAL", PUBLISHED = "PUBLISHED",
}
export const PIPELINE_STAGES: { stage: PipelineStage; label: string; description: string }[] = [
  { stage: PipelineStage.IDEA, label: "Idea", description: "Topic & angle" },
  { stage: PipelineStage.RESEARCH, label: "Research", description: "Sources & facts" },
  { stage: PipelineStage.SCRIPT, label: "Script", description: "AI draft + human edit" },
  { stage: PipelineStage.STORYBOARD, label: "Storyboard", description: "Scenes & shots" },
  { stage: PipelineStage.VOICEOVER, label: "Voiceover", description: "TTS / narration" },
  { stage: PipelineStage.VISUALS, label: "Visuals", description: "Clips & images" },
  { stage: PipelineStage.EDITING, label: "Editing", description: "Timeline render" },
  { stage: PipelineStage.THUMBNAIL, label: "Thumbnail", description: "AI thumbnails" },
  { stage: PipelineStage.SEO, label: "SEO", description: "Title, tags, description" },
  { stage: PipelineStage.UPLOAD, label: "Upload", description: "Draft upload to YouTube" },
  { stage: PipelineStage.PUBLISH_APPROVAL, label: "Publish approval", description: "Final human gate" },
  { stage: PipelineStage.PUBLISHED, label: "Published", description: "Live on YouTube" },
];
export type ApprovalStatus = "pending" | "approved" | "rejected" | "revision_requested";
export type ProjectStatus = "draft" | "in_progress" | "in_review" | "scheduled" | "published" | "archived";
export interface User { id: string; email: string; name: string; role: "owner" | "admin" | "editor" | "viewer"; avatar_url?: string; }
export interface Project { id: string; title: string; topic: string; description?: string; status: ProjectStatus; stage: PipelineStage; channel_id?: string; channel_name?: string; progress: number; thumbnail_url?: string; created_at: string; updated_at: string; scheduled_at?: string | null; views?: number; }
export interface ScriptVersion { id: string; version: number; content: string; created_at: string; author: string; note?: string; }
export interface Script { id: string; project_id: string; title: string; content: string; word_count: number; status: ApprovalStatus; versions: ScriptVersion[]; updated_at: string; }
export interface StoryboardScene { id: string; order: number; title: string; narration: string; visual_prompt: string; duration_sec: number; image_url?: string; }
export interface MediaAsset { id: string; name: string; kind: "video" | "image" | "audio"; url: string; size_bytes: number; duration_sec?: number; created_at: string; tags: string[]; }
export interface Thumbnail { id: string; project_id: string; image_url: string; ctr_estimate: number; score: number; selected: boolean; }
export interface SeoAnalysis { score: number; title: string; description: string; tags: string[]; suggestions: string[]; }
export interface Channel { id: string; name: string; handle: string; subscribers: number; connected: boolean; avatar_url?: string; youtube_channel_id?: string; }
export interface Upload { id: string; project_id: string; title: string; status: "queued" | "uploading" | "processing" | "draft" | "published" | "failed"; progress: number; youtube_video_id?: string; created_at: string; }
export interface ScheduledVideo { id: string; project_id: string; title: string; scheduled_at: string; channel_name: string; status: string; }
export interface Approval { id: string; project_id: string; stage: PipelineStage; kind: "upload" | "publish" | "script" | "general"; status: ApprovalStatus; requested_by: string; note?: string; created_at: string; decided_at?: string | null; }
export interface AnalyticsSummary { views: number; watch_hours: number; subscribers_gained: number; ctr: number; videos_published: number; revenue_estimate: number; }
export interface Provider { id: string; name: string; kind: "llm" | "tts" | "image" | "video"; model: string; enabled: boolean; api_key_configured: boolean; }
export interface ApiKey { id: string; name: string; prefix: string; created_at: string; last_used_at?: string | null; }
export interface TeamMember { id: string; name: string; email: string; role: string; status: "active" | "invited"; }
export interface Notification { id: string; title: string; body: string; kind: string; read: boolean; created_at: string; }
export interface UsageSummary { period: string; videos_generated: number; minutes_rendered: number; tokens_used: number; api_calls: number; quota: number; used: number; }
export interface AuthResponse { access_token: string; token_type: string; user: User; }
