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
