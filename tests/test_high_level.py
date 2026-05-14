"""Tests for high-level helper functions (schedule, standings, roster, etc.)."""

import pytest

import mlb_statsapi


# ---------------------------------------------------------------------------
# notes()
# ---------------------------------------------------------------------------


def test_notes_no_arg_lists_all_endpoints():
    result = mlb_statsapi.notes()
    assert "schedule" in result
    assert "standings" in result
    assert "transactions" in result


def test_notes_specific_endpoint():
    result = mlb_statsapi.notes("schedule")
    assert "schedule" in result
    assert "sportId" in result


def test_notes_unknown_endpoint():
    result = mlb_statsapi.notes("not_real")
    assert "Unknown endpoint" in result


# ---------------------------------------------------------------------------
# meta()
# ---------------------------------------------------------------------------


def test_meta_invalid_type_raises():
    with pytest.raises(ValueError, match="Invalid meta type"):
        mlb_statsapi.meta("notAType")


def test_meta_valid_type_accepted():
    # Just check it doesn't raise — actual API call mocked below
    valid_types = ["gameTypes", "pitchTypes", "reviewReasons", "standingsTypes"]
    for t in valid_types:
        # Should not raise ValueError
        try:
            mlb_statsapi.meta(t)
        except Exception as e:
            # Network errors are fine; we only care it doesn't raise ValueError
            if isinstance(e, ValueError):
                raise


# ---------------------------------------------------------------------------
# schedule() — parameter building (no real HTTP call)
# ---------------------------------------------------------------------------


def test_schedule_single_date_builds_correct_params(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"totalItems": 0}
    mlb_statsapi.schedule(date="2026-05-01")
    call_params = mock_get.call_args[0][1]
    assert call_params["date"] == "2026-05-01"
    assert "sportId" in call_params


def test_schedule_date_range_builds_correct_params(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"totalItems": 0}
    mlb_statsapi.schedule(start_date="2026-04-01", end_date="2026-04-07")
    call_params = mock_get.call_args[0][1]
    assert call_params["startDate"] == "2026-04-01"
    assert call_params["endDate"] == "2026-04-07"
    assert "date" not in call_params


def test_schedule_team_filter(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"totalItems": 0}
    mlb_statsapi.schedule(date="2026-05-01", team=147)
    call_params = mock_get.call_args[0][1]
    assert call_params["teamId"] == "147"


def test_schedule_returns_empty_for_no_games(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"totalItems": 0}
    result = mlb_statsapi.schedule(date="2026-01-01")
    assert result == []


def test_schedule_parses_game_data(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {
        "totalItems": 1,
        "dates": [{
            "date": "2026-05-01",
            "games": [{
                "gamePk": 999999,
                "gameDate": "2026-05-01T19:05:00Z",
                "gameType": "R",
                "doubleHeader": "N",
                "gameNumber": 1,
                "status": {"detailedState": "Final", "abstractGameState": "Final"},
                "teams": {
                    "away": {"team": {"id": 147, "name": "New York Yankees"}, "score": 5, "isWinner": True},
                    "home": {"team": {"id": 111, "name": "Boston Red Sox"}, "score": 3},
                },
                "venue": {"id": 3313, "name": "Fenway Park"},
                "content": {"media": {}},
                "broadcasts": [],
                "decisions": {
                    "winner": {"fullName": "Gerrit Cole"},
                    "loser": {"fullName": "Chris Sale"},
                },
            }]
        }]
    }
    games = mlb_statsapi.schedule(date="2026-05-01")
    assert len(games) == 1
    g = games[0]
    assert g["game_id"] == 999999
    assert g["away_name"] == "New York Yankees"
    assert g["home_name"] == "Boston Red Sox"
    assert g["away_score"] == 5
    assert g["winning_team"] == "New York Yankees"
    assert g["winning_pitcher"] == "Gerrit Cole"
    assert "summary" in g


# ---------------------------------------------------------------------------
# standings() — parameter building
# ---------------------------------------------------------------------------


def test_standings_calls_get_with_leagueid(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"records": []}
    mlb_statsapi.standings(leagueId="103,104", season=2026)
    call_params = mock_get.call_args[0][1]
    assert call_params["leagueId"] == "103,104"
    assert call_params["season"] == 2026


# ---------------------------------------------------------------------------
# roster()
# ---------------------------------------------------------------------------


def test_roster_builds_correct_params(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"roster": [
        {"jerseyNumber": "99", "position": {"abbreviation": "SP"}, "person": {"fullName": "Aaron Judge"}}
    ]}
    result = mlb_statsapi.roster(teamId=147, season=2026)
    call_params = mock_get.call_args[0][1]
    assert call_params["teamId"] == 147
    assert call_params["season"] == 2026
    assert "Judge" in result


# ---------------------------------------------------------------------------
# last_game / next_game
# ---------------------------------------------------------------------------


def test_last_game_returns_none_when_no_games(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"teams": [{"previousGameSchedule": {"dates": []}}]}
    result = mlb_statsapi.last_game(147)
    assert result is None


def test_next_game_returns_none_when_no_games(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"teams": [{"nextGameSchedule": {"dates": []}}]}
    result = mlb_statsapi.next_game(147)
    assert result is None
