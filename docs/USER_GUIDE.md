# User Guide — YouTube AI Autopilot

Step-by-step: from an idea to a scheduled, published video.

## 1. Create a project

Dashboard → **New project**. Give it a name, niche (e.g. "personal
finance for beginners"), audience, language and tone. Project settings
also hold the AI provider/model, voice and aspect ratio (16:9 for
YouTube, 9:16 for Shorts).

## 2. Connect YouTube (once per channel)

Settings → **YouTube → Connect**. Sign in with the channel's Google
account and grant upload access. You can disconnect any time; disconnecting
does not delete already-published videos.

## 3. Research

Inside the project, start a video with a topic. **Run research**: the AI
suggests trending angles, keywords and competitor-style titles. Pick the
angle you want — or edit it — then approve the research stage.

## 4. Script

**Run script generation.** You get a hook, chapters and a call-to-action.
Read it, edit any line in the editor, and either regenerate with new
instructions or **approve** it. A rejected script goes back for revision
with your note attached.

## 5. Approve — every stage

Each stage (voice, images, video, SEO) works the same way:

1. Run the stage (it queues a background job — watch its progress).
2. Review the result (listen to the voiceover, look at the images,
   watch the render, read the titles/tags).
3. **Approve**, **request revision** (with a note), or **reject**.

Nothing moves to the next stage until the current one is approved.

## 6. Voice, images & video

- **Voice:** pick a voice and speed in project settings; regenerate
  single chapters if a line sounds wrong.
- **Images:** scene images and a thumbnail are generated; you can upload
  your own images instead.
- **Video:** render in 16:9, 9:16 or 1:1. Rendering takes a few minutes;
  you will see the job status on the video page.

## 7. SEO

Review the title variants, description, tags and thumbnail text, and the
SEO score. Edit anything, then approve.

## 8. Upload — then publish (two separate approvals)

1. **Upload approval:** approve the upload step to send the video to
   YouTube as private/unlisted.
2. **Publish approval:** a separate approval makes it public. A video
   can be uploaded but never goes public without this second approval.

This separation is deliberate: uploading is reversible, publishing is
the public act.

## 9. Schedule

Instead of publishing now, set a publish date/time (or a recurring slot)
on the video. Scheduled videos publish automatically via the worker —
check **Schedule** to see what's coming up, and cancel from there if
plans change.

## 10. Analytics

**Analytics** shows views, watch time, likes, comments and CTR per video
and per project. Use it to pick the next topic: double down on what
worked, and research again for the next video.

## Troubleshooting (for users)

| Problem | What to do |
|---|---|
| A stage job is stuck | Wait a minute and refresh; if still stuck, check with the admin — the worker may be down |
| "Provider not configured" | No AI key is set — the admin needs to add one in the server settings |
| YouTube connection expired | Settings → YouTube → Reconnect |
| Scheduled video didn't publish | Check Schedule — it may have failed on quota; the video stays uploaded (private) and can be published manually |
