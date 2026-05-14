"""Tests for mlb_statsapi.get() — the core API dispatch function."""

import pytest
import responses as resp_lib

import mlb_statsapi


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

FAKE_ENDPOINT = {
    "fake_ep": {
        "url": "https://statsapi.mlb.com/api/v1/fake",
        "path_params": {
            "ver": {
                "type": "str",
                "default": "v1",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            }
        },
        "query_params": ["teamId", "season"],
        "required_params": [["teamId"]],
    }
}

FAKE_EP_NO_REQUIRED = {
    "fake_no_req": {
        "url": "https://statsapi.mlb.com/api/v1/fake_no_req",
        "path_params": {
            "ver": {
                "type": "str",
                "default": "v1",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            }
        },
        "query_params": ["season"],
        "required_params": [[]],
    }
}


# ---------------------------------------------------------------------------
# Basic dispatch
# ---------------------------------------------------------------------------


def test_get_invalid_endpoint():
    with pytest.raises(ValueError, match="Unknown endpoint"):
        mlb_statsapi.get("not_a_real_endpoint")


def test_get_returns_dict(mocker):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_ENDPOINT)
    mock_req = mocker.patch("mlb_statsapi.requests", autospec=True)
    mock_req.get.return_value.status_code = 200
    result = mlb_statsapi.get("fake_ep", {"teamId": "147"})
    assert result == mock_req.get.return_value.json.return_value


def test_get_builds_correct_url(mocker):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_ENDPOINT)
    mock_req = mocker.patch("mlb_statsapi.requests", autospec=True)
    mock_req.get.return_value.status_code = 200
    mlb_statsapi.get("fake_ep", {"teamId": "147", "season": "2026"})
    call_url = mock_req.get.call_args[0][0]
    assert "teamId=147" in call_url
    assert "season=2026" in call_url


# ---------------------------------------------------------------------------
# Unknown parameter handling
# ---------------------------------------------------------------------------


def test_get_unknown_param_dropped_by_default(mocker, caplog):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_ENDPOINT)
    mock_req = mocker.patch("mlb_statsapi.requests", autospec=True)
    mock_req.get.return_value.status_code = 200
    import logging
    with caplog.at_level(logging.WARNING, logger="mlb_statsapi"):
        mlb_statsapi.get("fake_ep", {"teamId": "147", "unknownParam": "xyz"})
    assert "unknownParam" in caplog.text
    call_url = mock_req.get.call_args[0][0]
    assert "unknownParam" not in call_url


def test_get_unknown_param_included_with_force(mocker):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_ENDPOINT)
    mock_req = mocker.patch("mlb_statsapi.requests", autospec=True)
    mock_req.get.return_value.status_code = 200
    mlb_statsapi.get("fake_ep", {"teamId": "147", "unknownParam": "xyz"}, force=True)
    call_url = mock_req.get.call_args[0][0]
    assert "unknownParam=xyz" in call_url


# ---------------------------------------------------------------------------
# Required parameter validation
# ---------------------------------------------------------------------------


def test_get_missing_required_raises(mocker):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_ENDPOINT)
    mocker.patch("mlb_statsapi.requests", autospec=True)
    with pytest.raises(ValueError, match="Missing required parameter"):
        mlb_statsapi.get("fake_ep", {})


def test_get_missing_required_passes_with_force(mocker):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_ENDPOINT)
    mock_req = mocker.patch("mlb_statsapi.requests", autospec=True)
    mock_req.get.return_value.status_code = 200
    # Should not raise
    mlb_statsapi.get("fake_ep", {}, force=True)


def test_get_no_required_params_succeeds(mocker):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_EP_NO_REQUIRED)
    mock_req = mocker.patch("mlb_statsapi.requests", autospec=True)
    mock_req.get.return_value.status_code = 200
    mlb_statsapi.get("fake_no_req", {})


# ---------------------------------------------------------------------------
# HTTP errors
# ---------------------------------------------------------------------------


@resp_lib.activate
def test_get_server_error_raises(mocker):
    mocker.patch.dict("mlb_statsapi.ENDPOINTS", FAKE_ENDPOINT)
    resp_lib.add(resp_lib.GET, "https://statsapi.mlb.com/api/v1/fake?teamId=147", status=500)
    with pytest.raises(Exception):  # requests.HTTPError
        mlb_statsapi.get("fake_ep", {"teamId": "147"})


# ---------------------------------------------------------------------------
# stats endpoint — sportId fix (issue #150 in upstream)
# ---------------------------------------------------------------------------


def test_stats_endpoint_sportid_registered():
    """sportId must be in the registered query_params for the stats endpoint."""
    ep = mlb_statsapi.ENDPOINTS["stats"]
    assert "sportId" in ep["query_params"], (
        "sportId is missing from stats endpoint query_params — "
        "calls like get('stats', {'sportId': 21, ...}) will silently drop sportId"
    )


def test_stats_endpoint_sportid_passes_without_force(mocker):
    mock_req = mocker.patch("mlb_statsapi.requests", autospec=True)
    mock_req.get.return_value.status_code = 200
    import logging
    # Should not log a warning about sportId being unknown
    import io
    handler = logging.StreamHandler(io.StringIO())
    logging.getLogger("mlb_statsapi").addHandler(handler)
    mlb_statsapi.get("stats", {"stats": "season", "group": "hitting", "sportId": "21", "season": "2026"})
    output = handler.stream.getvalue()
    logging.getLogger("mlb_statsapi").removeHandler(handler)
    assert "sportId" not in output


# ---------------------------------------------------------------------------
# Endpoint registry completeness
# ---------------------------------------------------------------------------


def test_all_endpoints_have_required_fields():
    for name, ep in mlb_statsapi.ENDPOINTS.items():
        assert "url" in ep, f"{name}: missing 'url'"
        assert "path_params" in ep, f"{name}: missing 'path_params'"
        assert "query_params" in ep, f"{name}: missing 'query_params'"
        assert "required_params" in ep, f"{name}: missing 'required_params'"
        assert isinstance(ep["query_params"], list), f"{name}: query_params must be a list"
        assert isinstance(ep["required_params"], list), f"{name}: required_params must be a list"
        assert all(isinstance(g, list) for g in ep["required_params"]), \
            f"{name}: each item in required_params must be a list"


def test_new_2026_endpoints_present():
    assert "challenge_reviews" in mlb_statsapi.ENDPOINTS
    assert "game_review_history" in mlb_statsapi.ENDPOINTS


def test_game_endpoint_has_2026_note():
    note = mlb_statsapi.ENDPOINTS["game"].get("note", "")
    assert "2026" in note
