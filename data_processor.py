from datetime import datetime, timezone
import isodate
import pandas as pd


_THREE_MINUTE_SHORTS_START = datetime(2024, 10, 15, tzinfo=timezone.utc).date()


def process_videos(raw_videos: list) -> pd.DataFrame:
    if not raw_videos:
        return pd.DataFrame()

    now = datetime.now(timezone.utc)
    rows = []

    for v in raw_videos:
        snippet = v.get("snippet", {})
        stats = v.get("statistics", {})
        details = v.get("contentDetails", {})

        published_at = snippet.get("publishedAt", "")
        pub_dt = (
            datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            if published_at
            else now
        )

        days_since = max(1, (now - pub_dt).days)
        weeks_since = max(1, days_since / 7)
        months_since = max(1, days_since / 30.44)

        view_count = int(stats.get("viewCount", 0))
        like_count = int(stats.get("likeCount", 0))
        comment_count = int(stats.get("commentCount", 0))
        engagement_rate = (like_count + comment_count) / max(1, view_count) * 100

        duration_iso = details.get("duration", "PT0S")
        duration_seconds = _duration_seconds(duration_iso)

        rows.append({
            "title": snippet.get("title", ""),
            "video_id": v["id"],
            "url": f"https://www.youtube.com/watch?v={v['id']}",
            "published_at": pub_dt.date(),
            "duration": _format_duration(duration_seconds),
            "duration_seconds": duration_seconds,
            "video_type": _classify_video_type(duration_seconds, pub_dt),
            "thumbnail_url": snippet.get("thumbnails", {}).get("default", {}).get("url", ""),
            "description": snippet.get("description", "")[:200],
            "view_count": view_count,
            "views_per_week": round(view_count / weeks_since),
            "views_per_month": round(view_count / months_since),
            "like_count": like_count,
            "comment_count": comment_count,
            "engagement_rate": round(engagement_rate, 2),
        })

    return pd.DataFrame(rows)


def _parse_duration(iso_duration: str) -> str:
    return _format_duration(_duration_seconds(iso_duration))


def _duration_seconds(iso_duration: str) -> int:
    try:
        duration = isodate.parse_duration(iso_duration)
        return int(duration.total_seconds())
    except Exception:
        return 0


def _format_duration(total_seconds: int) -> str:
    hours, remainder = divmod(max(0, total_seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def _classify_video_type(duration_seconds: int, published_at: datetime) -> str:
    if published_at.date() >= _THREE_MINUTE_SHORTS_START:
        short_limit = 180
    else:
        short_limit = 60

    if 0 < duration_seconds <= short_limit:
        return "Short (ước tính)"
    return "Video dài"
