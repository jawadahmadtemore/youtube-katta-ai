"""YouTube Data API v3 client: real client when configured, mock for tests.
OAuth tokens are stored encrypted (Fernet) via OAuthConnection; never logged."""
from ..core.config import settings
from ..core.security import encrypt_token, decrypt_token

YOUTUBE_SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]

class YouTubeClient:
    def __init__(self, access_token: str = ""):
        self.access_token = access_token
    def _require(self):
        if not self.access_token:
            raise RuntimeError("YouTube not connected: no OAuth access token. Connect a channel first.")
    def upload_video(self, file_path: str, title: str, description: str, tags: list[str],
                     privacy: str = "private", playlist_id: str = "") -> dict:
        self._require()
        raise NotImplementedError("Use RealYouTubeClient or MockYouTubeClient")
    def get_video_stats(self, video_id: str) -> dict:
        self._require(); raise NotImplementedError
    def list_playlists(self) -> list[dict]:
        self._require(); raise NotImplementedError

class MockYouTubeClient(YouTubeClient):
    def __init__(self):
        super().__init__(access_token="mock-token")
    def upload_video(self, file_path: str, title: str, description: str, tags: list[str],
                     privacy: str = "private", playlist_id: str = "") -> dict:
        return {"id": "mock-video-123", "title": title, "privacy": privacy, "playlist_id": playlist_id, "file": file_path}
    def get_video_stats(self, video_id: str) -> dict:
        return {"video_id": video_id, "views": 0, "likes": 0, "comments": 0, "watch_time_minutes": 0.0, "ctr": 0.0}
    def list_playlists(self) -> list[dict]:
        return [{"id": "mock-playlist", "title": "Uploads"}]

class RealYouTubeClient(YouTubeClient):
    """Thin wrapper over google-api-python-client; created only when credentials exist."""
    def __init__(self, access_token: str):
        super().__init__(access_token)
        if not settings.google_client_id:
            raise RuntimeError("GOOGLE_CLIENT_ID is not configured")
    def _service(self):
        from googleapiclient.discovery import build
        from google.oauth2.credentials import Credentials
        creds = Credentials(token=self.access_token)
        return build("youtube", "v3", credentials=creds)
    def upload_video(self, file_path: str, title: str, description: str, tags: list[str],
                     privacy: str = "private", playlist_id: str = "") -> dict:
        from googleapiclient.http import MediaFileUpload
        service = self._service()
        body = {"snippet": {"title": title, "description": description, "tags": tags},
                "status": {"privacyStatus": privacy}}
        req = service.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(file_path, resumable=True))
        resp = req.execute()
        return {"id": resp.get("id"), "title": title, "privacy": privacy, "playlist_id": playlist_id}
    def get_video_stats(self, video_id: str) -> dict:
        service = self._service()
        resp = service.videos().list(part="statistics", id=video_id).execute()
        items = resp.get("items", [])
        stats = items[0].get("statistics", {}) if items else {}
        return {"video_id": video_id, "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)), "comments": int(stats.get("commentCount", 0)),
                "watch_time_minutes": 0.0, "ctr": 0.0}
    def list_playlists(self) -> list[dict]:
        service = self._service()
        resp = service.playlists().list(part="snippet", mine=True, maxResults=25).execute()
        return [{"id": i["id"], "title": i["snippet"]["title"]} for i in resp.get("items", [])]

def get_youtube_client(access_token: str = "", use_mock: bool = False) -> YouTubeClient:
    if use_mock or not access_token:
        return MockYouTubeClient()
    return RealYouTubeClient(access_token)

def encrypt_oauth_token(token: str) -> str:
    return encrypt_token(token)
def decrypt_oauth_token(value: str) -> str:
    return decrypt_token(value)
