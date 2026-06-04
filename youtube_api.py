import re
from datetime import datetime, timezone
from googleapiclient.discovery import build


class YouTubeClient:
    def __init__(self, api_key: str, _service=None):
        self._youtube = _service if _service is not None else build(
            "youtube", "v3", developerKey=api_key
        )

    def _resolve_channel_id(self, channel_input: str) -> str:
        text = channel_input.strip()

        # Direct channel ID: UC + 22 alphanumeric/dash/underscore chars
        uc_match = re.search(r"(UC[\w-]{22})", text)
        if uc_match:
            return uc_match.group(1)

        # @handle inside URL: youtube.com/@handle
        at_url_match = re.search(r"youtube\.com/@([\w.-]+)", text)
        if at_url_match:
            return self._resolve_handle(at_url_match.group(1))

        # Bare @handle
        if text.startswith("@"):
            return self._resolve_handle(text[1:])

        # Legacy /c/name or /user/name
        cu_match = re.search(r"youtube\.com/(?:c|user)/([\w.-]+)", text)
        if cu_match:
            return self._resolve_username(cu_match.group(1))

        raise ValueError(f"Cannot parse channel from: {channel_input}")

    def _resolve_handle(self, handle: str) -> str:
        resp = self._youtube.channels().list(
            part="id", forHandle=handle
        ).execute()
        if not resp.get("items"):
            raise ValueError(f"Handle not found: @{handle}")
        return resp["items"][0]["id"]

    def _resolve_username(self, username: str) -> str:
        resp = self._youtube.channels().list(
            part="id", forUsername=username
        ).execute()
        if not resp.get("items"):
            raise ValueError(f"Username not found: {username}")
        return resp["items"][0]["id"]
