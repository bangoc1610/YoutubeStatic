import io
from datetime import date

import pandas as pd
import pytest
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
    values = [ws.cell(row, 2).value for row in range(1, 10)]
    assert "Test Channel" in values


def test_sheet2_has_correct_headers(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    ws = wb["Chi tiết video"]
    headers = [ws.cell(1, col).value for col in range(1, 13)]
    assert "Tiêu đề" in headers
    assert "Views" in headers
    assert "Engagement Rate (%)" in headers


def test_sheet2_data_row_count(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    ws = wb["Chi tiết video"]
    assert ws.max_row == 16


def test_sheet3_has_top_videos_section(sample_channel_info, sample_df):
    result = export_to_excel(sample_channel_info, sample_df)
    wb = load_workbook(io.BytesIO(result))
    ws = wb["Top Videos"]
    assert ws.max_row >= 12
