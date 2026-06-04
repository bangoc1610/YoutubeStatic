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


def test_fetch_videos_follows_pagination(client):
    yt, svc = client
    # First page returns one video and a nextPageToken
    page1 = {
        "items": [{
            "snippet": {"publishedAt": "2024-02-01T00:00:00Z"},
            "contentDetails": {"videoId": "video00000001"},
        }],
        "nextPageToken": "token_page2",
    }
    # Second page returns one video and no nextPageToken
    page2 = {
        "items": [{
            "snippet": {"publishedAt": "2024-01-01T00:00:00Z"},
            "contentDetails": {"videoId": "video00000002"},
        }],
        "nextPageToken": None,
    }
    svc.playlistItems.return_value.list.return_value.execute.side_effect = [page1, page2]
    svc.videos.return_value.list.return_value.execute.return_value = {
        "items": [
            {"id": "video00000001", "snippet": {}, "statistics": {}, "contentDetails": {}},
            {"id": "video00000002", "snippet": {}, "statistics": {}, "contentDetails": {}},
        ]
    }
    videos = yt._fetch_videos("UUtest", from_date=None, to_date=None, max_results=500)
    assert len(videos) == 2
