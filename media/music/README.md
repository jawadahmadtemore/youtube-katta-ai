# Local Music Library — Licensed Tracks Only

This directory (`media/music/`, configured via `MUSIC_LIBRARY_PATH`,
default `./media/music`) is where the app's **local music provider**
(`LocalMusicProvider`) looks for background music and sound effects.

## Licensing — read this first

- **Only put audio here that you have a licence to use** in YouTube
  videos: tracks you composed, tracks bought with a sync licence, or
  tracks under a Creative Commons licence that allows commercial use
  (check attribution requirements — e.g. CC-BY needs credit).
- **Never** copy commercial songs, YouTube rips, or "free download"
  MP3s from untrusted sites here. Using unlicensed music in a video
  can get the video muted, claimed, or the channel struck.
- The app **never downloads music by itself**. A track is only used
  when its file is physically in this directory. If the directory is
  empty, the provider raises an error instead of inventing a track.
- Audio files are **not committed to git** (`.gitignore` ignores
  everything in this directory except this README). Keep your own
  backup of licensed files.

## Adding tracks

1. Copy a licensed audio file here (`.mp3`, `.wav`, `.ogg`, `.flac`,
   `.m4a`), e.g. `calm-piano.mp3`.
2. Optional: describe tracks in `library.json` so the provider can
   match by mood and record the licence:

```json
{"tracks": [
  {"file": "calm-piano.mp3", "mood": "calm", "duration_seconds": 90,
   "license": "CC-BY 4.0 — Artist Name, https://example.com"},
  {"file": "upbeat-drums.wav", "mood": "energetic", "duration_seconds": 60,
   "license": "Purchased sync licence, Order #12345"}
]}
```

Without a `library.json`, a file matches a mood when its filename
contains the mood word (e.g. `calm-...mp3` matches mood `calm`).

## Optional HTTP stock-music provider

If you have an account with a licensed stock-music API, set
`MUSIC_API_BASE_URL` and `MUSIC_API_KEY` and use the `http` music
provider. It downloads the track the API returns into
`media/music/downloads/` and only reports success after the bytes
are saved. The expected API shape is documented in
`backend/app/providers/music.py`.
