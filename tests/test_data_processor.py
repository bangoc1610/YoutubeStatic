import pytest
from datetime import datetime, timezone, timedelta
import pandas as pd
from data_processor import process_videos, _parse_duration


def _make_video(video_id="abc123defgh", title="Test Video",
                published_days_ago=30, views=300000,
                likes=10000, comments=500,
                duration="PT5M30S", description="A video"):
    pub_dt = datetime.now(timezone.utc) - timedelta(days=published_days_ago)
    return {
        "id": video_id,
        "snippet": {
            "title": title,
            "publishedAt": pub_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "description": description,
            "thumbnails": {"default": {"url": f"https://img.youtube.com/vi/{video_id}/default.jpg"}},
        },
        "statistics": {
            "viewCount": str(views),
            "likeCount": str(likes),
            "commentCount": str(comments),
        },
        "contentDetails": {"duration": duration},
    }


def test_process_videos_returns_dataframe():
    df = process_videos([_make_video()])
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 1


def test_process_videos_has_required_columns():
    df = process_videos([_make_video()])
    required = {
        "title", "url", "published_at", "duration", "view_count",
        "views_per_week", "views_per_month", "like_count",
        "comment_count", "engagement_rate", "thumbnail_url",
    }
    assert required.issubset(set(df.columns))


def test_views_per_week_calculation():
    # 300,000 views over 30 days (~4.3 weeks) => ~70,000/week
    df = process_videos([_make_video(published_days_ago=30, views=300000)])
    assert 60000 <= df.iloc[0]["views_per_week"] <= 80000


def test_views_per_month_calculation():
    # 300,000 views over 30 days (~1 month) => ~300,000/month
    df = process_videos([_make_video(published_days_ago=30, views=300000)])
    assert 250000 <= df.iloc[0]["views_per_month"] <= 350000


def test_engagement_rate_calculation():
    # (10000 + 500) / 300000 * 100 = 3.5%
    df = process_videos([_make_video(views=300000, likes=10000, comments=500)])
    assert abs(df.iloc[0]["engagement_rate"] - 3.5) < 0.1


def test_missing_likes_defaults_to_zero():
    video = _make_video()
    del video["statistics"]["likeCount"]
    df = process_videos([video])
    assert df.iloc[0]["like_count"] == 0


def test_missing_comments_defaults_to_zero():
    video = _make_video()
    del video["statistics"]["commentCount"]
    df = process_videos([video])
    assert df.iloc[0]["comment_count"] == 0


def test_url_format():
    df = process_videos([_make_video(video_id="dQw4w9WgXcQ")])
    assert df.iloc[0]["url"] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


def test_empty_input_returns_empty_dataframe():
    df = process_videos([])
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 0


def test_parse_duration_minutes_seconds():
    assert _parse_duration("PT4M30S") == "4:30"


def test_parse_duration_hours():
    assert _parse_duration("PT1H23M45S") == "1:23:45"


def test_parse_duration_seconds_only():
    assert _parse_duration("PT45S") == "0:45"


def test_parse_duration_invalid_returns_zero():
    assert _parse_duration("INVALID") == "0:00"
