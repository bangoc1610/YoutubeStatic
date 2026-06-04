import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _is_running_with_streamlit() -> bool:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
    except Exception:
        return False
    return get_script_run_ctx() is not None


def _project_python() -> str:
    project_dir = Path(__file__).resolve().parent
    venv_python = project_dir / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    return sys.executable


def _launch_streamlit_if_direct_run() -> None:
    if _is_running_with_streamlit():
        return
    if os.environ.get("YOUTUBE_ANALYZER_STREAMLIT_BOOTSTRAP") == "1":
        return

    project_dir = Path(__file__).resolve().parent
    env = os.environ.copy()
    env["YOUTUBE_ANALYZER_STREAMLIT_BOOTSTRAP"] = "1"
    cmd = [_project_python(), "-m", "streamlit", "run", str(project_dir / "app.py")]
    completed = subprocess.run(cmd, cwd=project_dir, env=env)
    sys.exit(completed.returncode)


_launch_streamlit_if_direct_run()

import streamlit as st

from data_processor import process_videos
from excel_exporter import export_to_excel
from youtube_api import YouTubeClient


st.set_page_config(page_title="YouTube Channel Analyzer", page_icon="📺", layout="wide")

if "api_key" not in st.session_state:
    st.session_state.api_key = ""
if "channel_info" not in st.session_state:
    st.session_state.channel_info = None
if "df" not in st.session_state:
    st.session_state.df = None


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
                    channel_id,
                    from_date=from_date,
                    to_date=to_date,
                    max_results=500,
                )
                st.session_state.channel_info = channel_info
                st.session_state.df = process_videos(raw_videos)
        except ValueError as exc:
            st.error(f"Lỗi: {exc}")
        except Exception as exc:
            err = str(exc)
            if "quotaExceeded" in err:
                st.error("API quota đã hết. Kiểm tra Google Cloud Console và thử lại vào ngày mai.")
            elif "keyInvalid" in err or "API key" in err:
                st.error("API Key không hợp lệ. Kiểm tra lại trong Google Cloud Console.")
            else:
                st.error(f"Lỗi không xác định: {exc}")

if st.session_state.channel_info and st.session_state.df is not None:
    info = st.session_state.channel_info
    df = st.session_state.df
    if "video_type" not in df.columns:
        df = df.copy()
        df["video_type"] = "Không rõ"

    short_count = int((df["video_type"] == "Short (ước tính)").sum()) if len(df) > 0 else 0
    long_count = int((df["video_type"] == "Video dài").sum()) if len(df) > 0 else 0

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("📺 Kênh", info["name"])
    col2.metric("👥 Subscribers", f"{info['subscriber_count']:,}")
    col3.metric("📹 Video tìm thấy", len(df))
    col4.metric(
        "👁️ Tổng views (lọc)",
        f"{df['view_count'].sum():,}" if len(df) > 0 else "0",
    )
    col5.metric("Short", short_count)
    col6.metric("Video dài", long_count)

    if len(df) > 0:
        type_filter = st.selectbox(
            "Loại video",
            options=["Tất cả", "Short (ước tính)", "Video dài"],
            index=0,
        )
        filtered_df = df if type_filter == "Tất cả" else df[df["video_type"] == type_filter]

        st.divider()
        st.subheader("📊 Lượt xem theo ngày đăng")
        chart_df = (
            filtered_df.sort_values("published_at")[["published_at", "view_count"]]
            .set_index("published_at")
        )
        st.line_chart(chart_df)

        st.divider()
        st.subheader(f"🎬 Danh sách video ({len(filtered_df)} video)")
        st.caption(
            "* Views/tuần và views/tháng là ước tính trung bình kể từ ngày đăng, "
            "không phải số liệu thực tế từ YouTube Analytics. Phân loại Short là ước tính theo thời lượng; "
            "YouTube còn xét tỉ lệ khung hình."
        )

        display_df = filtered_df[
            [
                "thumbnail_url",
                "title",
                "video_type",
                "published_at",
                "duration",
                "view_count",
                "views_per_week",
                "views_per_month",
                "like_count",
                "comment_count",
                "engagement_rate",
            ]
        ].copy()
        display_df.columns = [
            "Thumbnail",
            "Tiêu đề",
            "Loại",
            "Ngày đăng",
            "Thời lượng",
            "Views",
            "Views/tuần*",
            "Views/tháng*",
            "Likes",
            "Comments",
            "Engagement (%)",
        ]
        st.dataframe(
            display_df,
            use_container_width=True,
            column_config={
                "Thumbnail": st.column_config.ImageColumn("Thumbnail", width="small"),
                "Loại": st.column_config.TextColumn("Loại", width="small"),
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
        excel_bytes = export_to_excel(info, filtered_df)
        safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in info["name"])
        filename = f"youtube_{safe_name}_{datetime.now().strftime('%Y-%m-%d')}.xlsx"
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
