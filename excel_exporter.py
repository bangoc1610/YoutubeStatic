import io

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


_HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
_HEADER_FONT = Font(color="FFFFFF", bold=True)
_ALT_FILL = PatternFill("solid", fgColor="EBF3FB")
_YELLOW_FILL = PatternFill("solid", fgColor="FFD700")
_NUM_FORMAT = "#,##0"


def export_to_excel(channel_info: dict, df: pd.DataFrame) -> bytes:
    df = _ensure_video_type(df)
    wb = Workbook()
    wb.remove(wb.active)

    _build_sheet1(wb, channel_info)
    _build_sheet2(wb, df)
    _build_sheet3(wb, df)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _build_sheet1(wb: Workbook, info: dict) -> None:
    ws = wb.create_sheet("Tổng quan kênh")
    rows = [
        ("Tên kênh", info["name"]),
        ("Mô tả", info["description"]),
        ("Subscribers", info["subscriber_count"]),
        ("Tổng video", info["total_video_count"]),
        ("Tổng lượt xem", info["total_view_count"]),
        ("URL kênh", info["channel_url"]),
    ]

    for row_idx, (label, value) in enumerate(rows, start=1):
        ws.cell(row_idx, 1, label).font = Font(bold=True)
        ws.cell(row_idx, 2, value)

    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 60


def _build_sheet2(wb: Workbook, df: pd.DataFrame) -> None:
    ws = wb.create_sheet("Chi tiết video")
    headers = [
        "STT",
        "Tiêu đề",
        "Loại",
        "URL",
        "Ngày đăng",
        "Thời lượng",
        "Views",
        "Views/tuần*",
        "Views/tháng*",
        "Likes",
        "Comments",
        "Engagement Rate (%)",
    ]
    data_cols = [
        "title",
        "video_type",
        "url",
        "published_at",
        "duration",
        "view_count",
        "views_per_week",
        "views_per_month",
        "like_count",
        "comment_count",
        "engagement_rate",
    ]
    num_cols = {
        "view_count",
        "views_per_week",
        "views_per_month",
        "like_count",
        "comment_count",
    }

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(1, col_idx, header)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(horizontal="center")

    for row_idx, (_, row) in enumerate(df.iterrows(), start=2):
        fill = _ALT_FILL if row_idx % 2 == 0 else None
        ws.cell(row_idx, 1, row_idx - 1)
        if fill:
            ws.cell(row_idx, 1).fill = fill

        for col_idx, col_name in enumerate(data_cols, start=2):
            cell = ws.cell(row_idx, col_idx, row[col_name])
            if fill:
                cell.fill = fill
            if col_name in num_cols:
                cell.number_format = _NUM_FORMAT

    ws.freeze_panes = "A2"
    for col_idx in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = _auto_width(ws, col_idx)

    note = "* Views/tuần và views/tháng là ước tính trung bình kể từ ngày đăng"
    ws.cell(1, 7).comment = Comment(note, "YouTube Channel Analyzer")
    ws.cell(1, 8).comment = Comment(note, "YouTube Channel Analyzer")


def _build_sheet3(wb: Workbook, df: pd.DataFrame) -> None:
    ws = wb.create_sheet("Top Videos")
    col_widths = [5, 50, 18, 15, 15, 20]

    def write_section(start_row: int, title: str, section_df: pd.DataFrame) -> int:
        ws.cell(start_row, 1, title).font = Font(bold=True, size=12)
        section_headers = ["#", "Tiêu đề", "Loại", "Views", "Likes", "Engagement Rate (%)"]
        section_cols = ["video_type", "view_count", "like_count", "engagement_rate"]

        for col_idx, header in enumerate(section_headers, start=1):
            cell = ws.cell(start_row + 1, col_idx, header)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT

        for rank, (_, row) in enumerate(section_df.iterrows(), start=1):
            row_idx = start_row + 1 + rank
            fill = _YELLOW_FILL if rank <= 3 else None
            ws.cell(row_idx, 1, rank)
            ws.cell(row_idx, 2, row["title"])
            for col_idx, col_name in enumerate(section_cols, start=3):
                cell = ws.cell(row_idx, col_idx, row[col_name])
                if col_name in ("view_count", "like_count"):
                    cell.number_format = _NUM_FORMAT
            if fill:
                for col_idx in range(1, len(section_headers) + 1):
                    ws.cell(row_idx, col_idx).fill = fill

        return start_row + 1 + len(section_df) + 2

    top_views = _top_n(df, "view_count", 10)
    top_engagement = _top_n(df, "engagement_rate", 10)
    next_row = write_section(1, "Top 10 Video Nhiều View Nhất", top_views)
    write_section(next_row, "Top 10 Video Engagement Rate Cao Nhất", top_engagement)

    for col_idx, width in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def _top_n(df: pd.DataFrame, column: str, count: int) -> pd.DataFrame:
    if column not in df.columns or df.empty:
        return df.head(0)
    return df.nlargest(count, column)


def _ensure_video_type(df: pd.DataFrame) -> pd.DataFrame:
    if "video_type" in df.columns:
        return df
    df = df.copy()
    df["video_type"] = "Không rõ"
    return df


def _auto_width(ws, col_idx: int) -> int:
    max_len = 0
    for cell in ws[get_column_letter(col_idx)]:
        val = str(cell.value) if cell.value is not None else ""
        max_len = max(max_len, len(val))
    return min(max_len + 2, 60)
