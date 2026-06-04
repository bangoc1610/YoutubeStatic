from datetime import datetime, timezone
import isodate
import pandas as pd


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

        rows.append({
            "title": snippet.get("title", ""),
            "video_id": v["id"],
            "url": f"https://www.youtube.com/watch?v={v['id']}",
            "published_at": pub_dt.date(),
            "duration": _parse_duration(details.get("duration", "PT0S")),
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
    try:
        duration = isodate.parse_duration(iso_duration)
        total_seconds = int(duration.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes}:{seconds:02d}"
    except Exception:
        return "0:00"
