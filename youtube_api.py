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

    def get_channel_data(self, channel_id: str) -> dict:
        resp = self._youtube.channels().list(
            part="snippet,statistics,contentDetails",
            id=channel_id,
        ).execute()
        if not resp.get("items"):
            raise ValueError(f"Channel not found: {channel_id}")
        item = resp["items"][0]
        return {
            "channel_id": channel_id,
            "name": item["snippet"]["title"],
            "description": item["snippet"]["description"],
            "subscriber_count": int(item["statistics"].get("subscriberCount", 0)),
            "total_video_count": int(item["statistics"].get("videoCount", 0)),
            "total_view_count": int(item["statistics"].get("viewCount", 0)),
            "channel_url": f"https://www.youtube.com/channel/{channel_id}",
            "uploads_playlist_id": item["contentDetails"]["relatedPlaylists"]["uploads"],
        }

    def get_videos(self, channel_id: str, from_date=None, to_date=None, max_results: int = 500):
        channel_info = self.get_channel_data(channel_id)
        raw_videos = self._fetch_videos(
            channel_info["uploads_playlist_id"], from_date, to_date, max_results
        )
        return channel_info, raw_videos

    def _fetch_videos(self, playlist_id: str, from_date, to_date, max_results: int) -> list:
        video_ids = []
        next_page_token = None

        # Ensure date filters are timezone-aware for comparison with API datetimes (UTC)
        if from_date and from_date.tzinfo is None:
            from_date = from_date.replace(tzinfo=timezone.utc)
        if to_date and to_date.tzinfo is None:
            to_date = to_date.replace(tzinfo=timezone.utc)

        while len(video_ids) < max_results:
            params = {
                "part": "contentDetails,snippet",
                "playlistId": playlist_id,
                "maxResults": 50,
            }
            if next_page_token:
                params["pageToken"] = next_page_token

            resp = self._youtube.playlistItems().list(**params).execute()

            for item in resp.get("items", []):
                pub_str = item["snippet"]["publishedAt"]
                pub_dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))

                if to_date and pub_dt > to_date:
                    continue
                if from_date and pub_dt < from_date:
                    # YouTube uploads playlist is ordered newest-first, so once we
                    # see a video older than from_date all subsequent ones will be too
                    return self._batch_fetch_details(video_ids)

                video_ids.append(item["contentDetails"]["videoId"])
                if len(video_ids) >= max_results:
                    break

            next_page_token = resp.get("nextPageToken")
            if not next_page_token:
                break

        return self._batch_fetch_details(video_ids)

    def _batch_fetch_details(self, video_ids: list) -> list:
        videos = []
        for i in range(0, len(video_ids), 50):
            batch = video_ids[i : i + 50]
            resp = self._youtube.videos().list(
                part="snippet,statistics,contentDetails",
                id=",".join(batch),
            ).execute()
            videos.extend(resp.get("items", []))
        return videos
