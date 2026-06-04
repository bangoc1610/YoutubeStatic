# YouTube Channel Analyzer — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local Streamlit web app that analyzes YouTube channels via YouTube Data API v3, showing video metrics and exporting to a styled 3-sheet Excel file.

**Architecture:** Multi-module Python app — `youtube_api.py` handles all API calls with a `YouTubeClient` class, `data_processor.py` computes derived metrics (views/week, views/month, engagement rate), `excel_exporter.py` generates styled Excel output, and `app.py` orchestrates the Streamlit UI. API key is entered once in the sidebar and persisted in `st.session_state`.

**Tech Stack:** Python 3.10+, Streamlit ≥1.26, google-api-python-client, pandas, openpyxl, isodate, pytest

---

## File Map

| File | Responsibility |
|------|----------------|
| `app.py` | Streamlit UI: sidebar inputs, channel summary metrics, video table, line chart, export button |
| `youtube_api.py` | `YouTubeClient` class: resolve channel ID from URL/handle, fetch channel metadata, fetch videos |
| `data_processor.py` | `process_videos()`: compute views/week, views/month, engagement rate, parse ISO 8601 duration |
| `excel_exporter.py` | `export_to_excel()`: build and return styled 3-sheet xlsx bytes |
| `requirements.txt` | Pinned dependencies |
| `tests/test_youtube_api.py` | Tests for channel URL resolution and video fetching (mocked API via dependency injection) |
| `tests/test_data_processor.py` | Tests for all metric calculations and edge cases |
| `tests/test_excel_exporter.py` | Tests for Excel sheet structure, headers, and row counts |

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `.gitignore`
- Create: `tests/__init__.py`

- [x] **Step 1: Initialize git repo**

```bash
cd "g:/5.Tool/PY/20.YoutubeStatic"
git init
```

- [x] **Step 2: Create requirements.txt**

```
streamlit>=1.26
google-api-python-client>=2.100
pandas>=2.0
openpyxl>=3.1
isodate>=0.6
pytest>=7.0
```

- [x] **Step 3: Create .gitignore**

```
__pycache__/
*.pyc
.env
*.xlsx
.venv/
venv/
```

- [x] **Step 4: Create tests directory**

```bash
mkdir tests
```

Create `tests/__init__.py` (empty file).

- [x] **Step 5: Create virtual environment and install dependencies**

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Expected: All packages install without errors.

- [x] **Step 6: Verify imports**

```bash
python -c "import streamlit; import googleapiclient; import pandas; import openpyxl; import isodate; print('OK')"
```

Expected output: `OK`

- [x] **Step 7: Commit**

```bash
git add requirements.txt .gitignore tests/__init__.py
git commit -m "chore: project setup with dependencies"
```

---

## Task 2: Channel URL Resolution

**Files:**
- Create: `youtube_api.py`
- Create: `tests/test_youtube_api.py`

- [x] **Step 1: Write failing tests for channel URL resolution**

Create `tests/test_youtube_api.py`:

```python
import pytest
from unittest.mock import MagicMock


@pytest.fixture
def mock_service():
    return MagicMock()


@pytest.fixture
def client(mock_service):
    from youtube_api import YouTubeClient
    return YouTubeClient("fake_key", _service=mock_service), mock_service


def test_resolve_direct_channel_id_from_url(client):
    yt, _ = client
    result = yt._resolve_channel_id("https://www.youtube.com/channel/UCBcRF18a7Qf58cMelihyAyQ")
    assert result == "UCBcRF18a7Qf58cMelihyAyQ"


def test_resolve_direct_channel_id_bare(client):
    yt, _ = client
    result = yt._resolve_channel_id("UCBcRF18a7Qf58cMelihyAyQ")
    assert result == "UCBcRF18a7Qf58cMelihyAyQ"


def test_resolve_at_handle_in_url(client):
    yt, svc = client
    svc.channels.return_value.list.return_value.execute.return_value = {
        "items": [{"id": "UCBcRF18a7Qf58cMelihyAyQ"}]
    }
    result = yt._resolve_channel_id("https://www.youtube.com/@MrBeast")
    assert result == "UCBcRF18a7Qf58cMelihyAyQ"


def test_resolve_bare_at_handle(client):
    yt, svc = client
    svc.channels.return_value.list.return_value.execute.return_value = {
        "items": [{"id": "UCBcRF18a7Qf58cMelihyAyQ"}]
    }
    result = yt._resolve_channel_id("@MrBeast")
    assert result == "UCBcRF18a7Qf58cMelihyAyQ"


def test_resolve_legacy_user_url(client):
    yt, svc = client
    svc.channels.return_value.list.return_value.execute.return_value = {
        "items": [{"id": "UCBcRF18a7Qf58cMelihyAyQ"}]
    }
    result = yt._resolve_channel_id("https://www.youtube.com/user/MrBeast6000")
    assert result == "UCBcRF18a7Qf58cMelihyAyQ"


def test_resolve_c_url(client):
    yt, svc = client
    svc.channels.return_value.list.return_value.execute.return_value = {
        "items": [{"id": "UCBcRF18a7Qf58cMelihyAyQ"}]
    }
    result = yt._resolve_channel_id("https://www.youtube.com/c/MrBeast6000")
    assert result == "UCBcRF18a7Qf58cMelihyAyQ"


def test_resolve_unknown_format_raises(client):
    yt, _ = client
    with pytest.raises(ValueError, match="Cannot parse channel"):
        yt._resolve_channel_id("https://twitter.com/mrbeast")
```

- [x] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_youtube_api.py -v
```

Expected: `ModuleNotFoundError` — `youtube_api` does not exist yet.

- [x] **Step 3: Create youtube_api.py with channel resolution**

```python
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
```

- [x] **Step 4: Run resolution tests**

```bash
pytest tests/test_youtube_api.py -v
```

Expected: All 7 tests PASS.

- [x] **Step 5: Commit**

```bash
git add youtube_api.py tests/test_youtube_api.py
git commit -m "feat: add channel URL/handle resolution"
```

---

## Task 3: Channel Info & Video Fetching

**Files:**
- Modify: `youtube_api.py` — add `get_channel_data()`, `get_videos()`, `_fetch_videos()`, `_batch_fetch_details()`
- Modify: `tests/test_youtube_api.py` — add 3 tests

- [x] **Step 1: Append failing tests to tests/test_youtube_api.py**

```python
def test_get_channel_data_returns_metadata(client):
    yt, svc = client
    svc.channels.return_value.list.return_value.execute.return_value = {
        "items": [{
            "id": "UCBcRF18a7Qf58cMelihyAyQ",
            "snippet": {"title": "Test Channel", "description": "A test channel"},
            "statistics": {
                "subscriberCount": "1500000",
                "videoCount": "200",
                "viewCount": "500000000",
            },
            "contentDetails": {
                "relatedPlaylists": {"uploads": "UUBcRF18a7Qf58cMelihyAyQ"}
            },
        }]
    }
    info = yt.get_channel_data("UCBcRF18a7Qf58cMelihyAyQ")
    assert info["name"] == "Test Channel"
    assert info["subscriber_count"] == 1500000
    assert info["uploads_playlist_id"] == "UUBcRF18a7Qf58cMelihyAyQ"
    assert info["channel_url"] == "https://www.youtube.com/channel/UCBcRF18a7Qf58cMelihyAyQ"


def test_get_channel_data_raises_if_not_found(client):
    yt, svc = client
    svc.channels.return_value.list.return_value.execute.return_value = {"items": []}
    with pytest.raises(ValueError, match="Channel not found"):
        yt.get_channel_data("UCnotexistent123456789012")


def test_get_videos_returns_video_list(client):
    yt, svc = client
    svc.channels.return_value.list.return_value.execute.return_value = {
        "items": [{
            "id": "UCBcRF18a7Qf58cMelihyAyQ",
            "snippet": {"title": "Test Channel", "description": ""},
            "statistics": {"subscriberCount": "0", "videoCount": "1", "viewCount": "0"},
            "contentDetails": {"relatedPlaylists": {"uploads": "UUBcRF18a7Qf58cMelihyAyQ"}},
        }]
    }
    svc.playlistItems.return_value.list.return_value.execute.return_value = {
        "items": [{
            "snippet": {"publishedAt": "2024-01-01T00:00:00Z"},
            "contentDetails": {"videoId": "dQw4w9WgXcQ"},
        }],
        "nextPageToken": None,
    }
    svc.videos.return_value.list.return_value.execute.return_value = {
        "items": [{
            "id": "dQw4w9WgXcQ",
            "snippet": {
                "title": "Never Gonna Give You Up",
                "publishedAt": "2024-01-01T00:00:00Z",
                "description": "A song",
                "thumbnails": {"default": {"url": "https://img.youtube.com/vi/dQw4w9WgXcQ/default.jpg"}},
            },
            "statistics": {"viewCount": "1000000", "likeCount": "50000", "commentCount": "5000"},
            "contentDetails": {"duration": "PT3M33S"},
        }]
    }
    _, raw_videos = yt.get_videos("UCBcRF18a7Qf58cMelihyAyQ")
    assert len(raw_videos) == 1
    assert raw_videos[0]["id"] == "dQw4w9WgXcQ"
    assert raw_videos[0]["statistics"]["viewCount"] == "1000000"
```

- [x] **Step 2: Run new tests to verify they fail**

```bash
pytest tests/test_youtube_api.py::test_get_channel_data_returns_metadata tests/test_youtube_api.py::test_get_videos_returns_video_list -v
```

Expected: `AttributeError` — `get_channel_data` and `get_videos` not yet defined.

- [x] **Step 3: Add methods to YouTubeClient in youtube_api.py**

Append the following methods inside the `YouTubeClient` class (after `_resolve_username`):

```python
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
                    # Playlist is newest-first; stop pagination early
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
```

- [x] **Step 4: Run all youtube_api tests**

```bash
pytest tests/test_youtube_api.py -v
```

Expected: All 10 tests PASS.

- [x] **Step 5: Commit**

```bash
git add youtube_api.py tests/test_youtube_api.py
git commit -m "feat: add channel info and video fetching"
```

---

## Task 4: Data Processor

**Files:**
- Create: `data_processor.py`
- Create: `tests/test_data_processor.py`

- [x] **Step 1: Write failing tests**

Create `tests/test_data_processor.py`:

```python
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
```

- [x] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_data_processor.py -v
```

Expected: `ModuleNotFoundError` — `data_processor` does not exist yet.

- [x] **Step 3: Create data_processor.py**

```python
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
```

- [x] **Step 4: Run all data processor tests**

```bash
pytest tests/test_data_processor.py -v
```

Expected: All 13 tests PASS.

- [x] **Step 5: Commit**

```bash
git add data_processor.py tests/test_data_processor.py
git commit -m "feat: add data processor with metric calculations"
```

---

## Task 5: Excel Exporter

**Files:**
- Create: `excel_exporter.py`
- Create: `tests/test_excel_exporter.py`

- [x] **Step 1: Write failing tests**

Create `tests/test_excel_exporter.py`:

```python
import io
import pytest
import pandas as pd
from datetime import date
from openpyxl import load_workbook
from excel_exporter import export_to_excel


@pytest.fixture
def sample_channel_info():
    return {
        "channel_id": "UCtest123456789012345678",
        "name": "Test Channel",
        "description": "A test channel description",
        "subscriber_count": 1500000,
        "total_video_count": 200,
        "total_view_count": 500000000,
        "channel_url": "https://www.youtube.com/channel/UCtest123456789012345678",
        "uploads_playlist_id": "UUtest123456789012345678",
    }


@pytest.fixture
def sample_df():
    rows = []
    for i in range(15):
        views = (15 - i) * 100000
        likes = (15 - i) * 5000
        comments = (15 - i) * 200
        rows.append({
            "title": f"Video {i + 1}",
            "video_id": f"vid{i:010d}",
            "url": f"https://www.youtube.com/watch?v=vid{i:010d}",
            "published_at": date(2024, 1, i + 1),
            "duration": "5:30",
            "thumbnail_url": "",
            "description": "Description",
            "view_count": views,
            "views_per_week": views // 4,
            "views_per_month": views,
            "like_count": likes,
            "comment_count": comments,
            "engagement_rate": round((likes + comments) / views * 100, 2),
        })
    return pd.DataFrame(rows)


def test_export_returns_bytes(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    assert isinstance(result, bytes)
    assert len(result) > 0


def test_export_creates_three_sheets(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    assert wb.sheetnames == ["Tổng quan kênh", "Chi tiết video", "Top Videos"]


def test_sheet1_contains_channel_name(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    ws = wb["Tổng quan kênh"]
    values = [ws.cell(r, 2).value for r in range(1, 10)]
    assert "Test Channel" in values


def test_sheet2_has_correct_headers(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    ws = wb["Chi tiết video"]
    headers = [ws.cell(1, c).value for c in range(1, 13)]
    assert "Tiêu đề" in headers
    assert "Views" in headers
    assert "Engagement Rate (%)" in headers


def test_sheet2_data_row_count(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    ws = wb["Chi tiết video"]
    # 1 header row + 15 data rows
    assert ws.max_row == 16


def test_sheet3_has_top_videos_section(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    ws = wb["Top Videos"]
    # At minimum: title row + header row + 10 data rows for first section
    assert ws.max_row >= 12
```

- [x] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_excel_exporter.py -v
```

Expected: `ModuleNotFoundError` — `excel_exporter` does not exist yet.

- [x] **Step 3: Create excel_exporter.py**

```python
import io
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter

_HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
_HEADER_FONT = Font(color="FFFFFF", bold=True)
_ALT_FILL = PatternFill("solid", fgColor="EBF3FB")
_YELLOW_FILL = PatternFill("solid", fgColor="FFD700")
_NUM_FORMAT = "#,##0"


def export_to_excel(channel_info: dict, df: pd.DataFrame) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    _build_sheet1(wb, channel_info)
    _build_sheet2(wb, df)
    _build_sheet3(wb, df)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _build_sheet1(wb: Workbook, info: dict):
    ws = wb.create_sheet("Tổng quan kênh")
    rows = [
        ("Tên kênh", info["name"]),
        ("Mô tả", info["description"]),
        ("Subscribers", info["subscriber_count"]),
        ("Tổng video", info["total_video_count"]),
        ("Tổng lượt xem", info["total_view_count"]),
        ("URL kênh", info["channel_url"]),
    ]
    for r, (label, value) in enumerate(rows, start=1):
        ws.cell(r, 1, label).font = Font(bold=True)
        ws.cell(r, 2, value)
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 60


def _build_sheet2(wb: Workbook, df: pd.DataFrame):
    ws = wb.create_sheet("Chi tiết video")
    headers = [
        "STT", "Tiêu đề", "URL", "Ngày đăng", "Thời lượng",
        "Views", "Views/tuần*", "Views/tháng*",
        "Likes", "Comments", "Engagement Rate (%)",
    ]
    data_cols = [
        "title", "url", "published_at", "duration",
        "view_count", "views_per_week", "views_per_month",
        "like_count", "comment_count", "engagement_rate",
    ]
    num_cols = {"view_count", "views_per_week", "views_per_month", "like_count", "comment_count"}

    for c, h in enumerate(headers, start=1):
        cell = ws.cell(1, c, h)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for r, (_, row) in enumerate(df.iterrows(), start=2):
        fill = _ALT_FILL if r % 2 == 0 else None
        ws.cell(r, 1, r - 1)
        for c, col in enumerate(data_cols, start=2):
            cell = ws.cell(r, c, row[col])
            if fill:
                cell.fill = fill
            if col in num_cols:
                cell.number_format = _NUM_FORMAT

    ws.freeze_panes = "A2"
    for c in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(c)].width = _auto_width(ws, c)

    note_row = len(df) + 3
    ws.cell(note_row, 1, "* Views/tuần và views/tháng là ước tính trung bình kể từ ngày đăng").font = Font(
        italic=True, color="808080"
    )


def _build_sheet3(wb: Workbook, df: pd.DataFrame):
    ws = wb.create_sheet("Top Videos")
    col_widths = [5, 50, 15, 15, 20]

    def write_section(start_row: int, title: str, section_df: pd.DataFrame) -> int:
        ws.cell(start_row, 1, title).font = Font(bold=True, size=12)
        sec_headers = ["#", "Tiêu đề", "Views", "Likes", "Engagement Rate (%)"]
        sec_cols = ["view_count", "like_count", "engagement_rate"]
        for c, h in enumerate(sec_headers, start=1):
            cell = ws.cell(start_row + 1, c, h)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
        for rank, (_, row) in enumerate(section_df.iterrows(), start=1):
            fill = _YELLOW_FILL if rank <= 3 else None
            ws.cell(start_row + 1 + rank, 1, rank)
            ws.cell(start_row + 1 + rank, 2, row["title"])
            for c, col in enumerate(sec_cols, start=3):
                cell = ws.cell(start_row + 1 + rank, c, row[col])
                if fill:
                    cell.fill = fill
                if col in ("view_count", "like_count"):
                    cell.number_format = _NUM_FORMAT
        return start_row + 1 + len(section_df) + 2

    next_row = write_section(1, "Top 10 Video Nhiều View Nhất", df.nlargest(10, "view_count"))
    write_section(next_row, "Top 10 Video Engagement Rate Cao Nhất", df.nlargest(10, "engagement_rate"))

    for c, w in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(c)].width = w


def _auto_width(ws, col_idx: int) -> int:
    max_len = 0
    for cell in ws[get_column_letter(col_idx)]:
        try:
            val = str(cell.value) if cell.value is not None else ""
            max_len = max(max_len, len(val))
        except Exception:
            pass
    return min(max_len + 2, 60)
```

- [x] **Step 4: Run all excel exporter tests**

```bash
pytest tests/test_excel_exporter.py -v
```

Expected: All 6 tests PASS.

- [x] **Step 5: Run full test suite**

```bash
pytest -v
```

Expected: All 29 tests PASS.

- [x] **Step 6: Commit**

```bash
git add excel_exporter.py tests/test_excel_exporter.py
git commit -m "feat: add Excel exporter with 3-sheet styled output"
```

---

## Task 6: Streamlit App

**Files:**
- Create: `app.py`

- [x] **Step 1: Create app.py**

```python
from datetime import datetime, timezone, timedelta
import streamlit as st
from youtube_api import YouTubeClient
from data_processor import process_videos
from excel_exporter import export_to_excel

st.set_page_config(page_title="YouTube Channel Analyzer", page_icon="📺", layout="wide")

if "api_key" not in st.session_state:
    st.session_state.api_key = ""
if "channel_info" not in st.session_state:
    st.session_state.channel_info = None
if "df" not in st.session_state:
    st.session_state.df = None

# --- Sidebar ---
with st.sidebar:
    st.title("⚙️ Cài đặt")
    api_key = st.text_input(
        "YouTube API Key",
        value=st.session_state.api_key,
        type="password",
        placeholder="AIzaSy...",
        help="Lấy API key tại Google Cloud Console > YouTube Data API v3",
    )
    if api_key:
        st.session_state.api_key = api_key

    st.divider()
    channel_input = st.text_input(
        "Kênh YouTube",
        placeholder="@MrBeast hoặc youtube.com/channel/UC...",
    )

    st.subheader("Khoảng thời gian")
    time_preset = st.radio(
        "Preset",
        options=["7 ngày", "30 ngày", "90 ngày", "1 năm", "Tất cả", "Tùy chỉnh"],
        index=2,
    )

    now_utc = datetime.now(timezone.utc)
    from_date = None
    to_date = None

    if time_preset == "Tùy chỉnh":
        col1, col2 = st.columns(2)
        from_d = col1.date_input("Từ ngày", value=now_utc.date() - timedelta(days=90))
        to_d = col2.date_input("Đến ngày", value=now_utc.date())
        from_date = datetime(from_d.year, from_d.month, from_d.day, tzinfo=timezone.utc)
        to_date = datetime(to_d.year, to_d.month, to_d.day, 23, 59, 59, tzinfo=timezone.utc)
    elif time_preset != "Tất cả":
        days_map = {"7 ngày": 7, "30 ngày": 30, "90 ngày": 90, "1 năm": 365}
        from_date = now_utc - timedelta(days=days_map[time_preset])

    analyze_btn = st.button("🔍 Phân tích kênh", type="primary", use_container_width=True)

# --- Main area ---
st.title("📺 YouTube Channel Analyzer")

if analyze_btn:
    if not st.session_state.api_key:
        st.error("Vui lòng nhập YouTube API Key.")
    elif not channel_input:
        st.error("Vui lòng nhập URL hoặc @handle của kênh.")
    else:
        try:
            with st.spinner("Đang phân tích kênh..."):
                client = YouTubeClient(st.session_state.api_key)
                channel_id = client._resolve_channel_id(channel_input)
                channel_info, raw_videos = client.get_videos(
                    channel_id, from_date=from_date, to_date=to_date, max_results=500
                )
                st.session_state.channel_info = channel_info
                st.session_state.df = process_videos(raw_videos)
        except ValueError as e:
            st.error(f"Lỗi: {e}")
        except Exception as e:
            err = str(e)
            if "quotaExceeded" in err:
                st.error("API quota đã hết. Kiểm tra Google Cloud Console và thử lại vào ngày mai.")
            elif "keyInvalid" in err or "API key" in err:
                st.error("API Key không hợp lệ. Kiểm tra lại trong Google Cloud Console.")
            else:
                st.error(f"Lỗi không xác định: {e}")

if st.session_state.channel_info and st.session_state.df is not None:
    info = st.session_state.channel_info
    df = st.session_state.df

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📺 Kênh", info["name"])
    col2.metric("👥 Subscribers", f"{info['subscriber_count']:,}")
    col3.metric("📹 Video tìm thấy", len(df))
    col4.metric("👁️ Tổng views (lọc)", f"{df['view_count'].sum():,}" if len(df) > 0 else "0")

    if len(df) > 0:
        st.divider()
        st.subheader("📊 Lượt xem theo ngày đăng")
        chart_df = df.sort_values("published_at")[["published_at", "view_count"]].set_index("published_at")
        st.line_chart(chart_df)

        st.divider()
        st.subheader(f"🎬 Danh sách video ({len(df)} video)")
        st.caption("* Views/tuần và views/tháng là ước tính trung bình kể từ ngày đăng, không phải số liệu thực tế từ YouTube Analytics.")

        display_df = df[[
            "thumbnail_url", "title", "published_at", "duration",
            "view_count", "views_per_week", "views_per_month",
            "like_count", "comment_count", "engagement_rate",
        ]].copy()
        display_df.columns = [
            "Thumbnail", "Tiêu đề", "Ngày đăng", "Thời lượng",
            "Views", "Views/tuần*", "Views/tháng*",
            "Likes", "Comments", "Engagement (%)",
        ]
        st.dataframe(
            display_df,
            use_container_width=True,
            column_config={
                "Thumbnail": st.column_config.ImageColumn("Thumbnail", width="small"),
                "Views": st.column_config.NumberColumn(format="%d"),
                "Views/tuần*": st.column_config.NumberColumn(format="%d"),
                "Views/tháng*": st.column_config.NumberColumn(format="%d"),
                "Likes": st.column_config.NumberColumn(format="%d"),
                "Comments": st.column_config.NumberColumn(format="%d"),
                "Engagement (%)": st.column_config.NumberColumn(format="%.2f%%"),
            },
            hide_index=True,
        )

        st.divider()
        excel_bytes = export_to_excel(info, df)
        filename = f"youtube_{info['name'].replace(' ', '_')}_{datetime.now().strftime('%Y-%m-%d')}.xlsx"
        st.download_button(
            label="📥 Export Excel",
            data=excel_bytes,
            file_name=filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
        )
    else:
        st.info("Không tìm thấy video trong khoảng thời gian đã chọn.")
else:
    st.info("Nhập thông tin kênh và nhấn **Phân tích kênh** để bắt đầu.")
```

- [x] **Step 2: Run the app**

```bash
streamlit run app.py
```

Expected: Browser opens at `http://localhost:8501` showing sidebar with API Key input and main area with info message.

- [ ] **Step 3: Manual verification checklist**

Note: automated app-start verification passed (`HTTP 200` on localhost), but manual API-key scenarios require a valid YouTube API key and were not run.

Test each of the following in the browser:

1. Leave API key empty → click Phân tích kênh → red error "Vui lòng nhập YouTube API Key"
2. Enter API key, leave channel empty → error "Vui lòng nhập URL hoặc @handle"
3. Enter invalid API key + `@MrBeast` → error "API Key không hợp lệ"
4. Enter valid API key + `@MrBeast` → spinner appears → channel summary metrics load → table renders with thumbnails → line chart appears
5. Switch preset to "7 ngày" → re-analyze → table shows fewer videos
6. Switch preset to "Tùy chỉnh" → date pickers appear → set custom range → analyze
7. Click "📥 Export Excel" → file downloads → open in Excel → verify 3 sheets: "Tổng quan kênh", "Chi tiết video", "Top Videos"
8. In "Top Videos" sheet → verify top 3 rows in each section are highlighted yellow

- [x] **Step 4: Commit**

```bash
git add app.py
git commit -m "feat: add Streamlit UI with analysis and Excel export"
```

---

## Final Verification

- [x] Run full test suite

```bash
pytest -v
```

Expected: All 29 tests PASS with output similar to:
```
tests/test_youtube_api.py ..........   10 passed
tests/test_data_processor.py .............  13 passed
tests/test_excel_exporter.py ......    6 passed
```

- [x] Confirm app starts cleanly

```bash
streamlit run app.py
```

Expected: No import errors, app loads at `http://localhost:8501`.
