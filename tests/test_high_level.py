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


# ---------------------------------------------------------------------------
# player() / players() / free_agents() / player_game_stats() / player_changes()
# ---------------------------------------------------------------------------


def test_player_calls_person_endpoint(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"people": [{"id": 660271, "fullName": "Juan Soto"}]}
    result = mlb_statsapi.player(660271)
    endpoint = mock_get.call_args[0][0]
    assert endpoint == "person"
    assert result["id"] == 660271


def test_player_passes_hydrate(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"people": [{"id": 1}]}
    mlb_statsapi.player(1, hydrate="stats(group=hitting,type=season)")
    params = mock_get.call_args[0][1]
    assert "hydrate" in params


def test_players_joins_ids(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"people": [{"id": 1}, {"id": 2}]}
    result = mlb_statsapi.players([1, 2, 3])
    params = mock_get.call_args[0][1]
    assert params["personIds"] == "1,2,3"
    assert len(result) == 2


def test_free_agents_returns_list(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"freeAgents": [{"player": {"id": 1}}, {"player": {"id": 2}}]}
    result = mlb_statsapi.free_agents()
    assert mock_get.call_args[0][0] == "people_freeAgents"
    assert len(result) == 2


def test_free_agents_empty_response(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {}
    result = mlb_statsapi.free_agents()
    assert result == []


def test_player_game_stats_returns_stats_list(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"stats": [{"type": {"displayName": "gameLog"}}]}
    result = mlb_statsapi.player_game_stats(660271, 716463)
    assert mock_get.call_args[0][0] == "person_stats"
    assert len(result) == 1


def test_player_changes_passes_timestamp(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"people": []}
    mlb_statsapi.player_changes("2026-05-01T00:00:00Z")
    params = mock_get.call_args[0][1]
    assert params["updatedSince"] == "2026-05-01T00:00:00Z"


# ---------------------------------------------------------------------------
# team_info() / teams() / team_coaches() / team_affiliates()
# team_alumni() / team_personnel()
# ---------------------------------------------------------------------------


def test_team_info_returns_first_team(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"teams": [{"id": 147, "name": "New York Yankees"}]}
    result = mlb_statsapi.team_info(147)
    assert mock_get.call_args[0][0] == "team"
    assert result["id"] == 147


def test_teams_passes_sportid(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"teams": []}
    mlb_statsapi.teams(season=2026, sportId=11)
    params = mock_get.call_args[0][1]
    assert params["sportId"] == 11
    assert params["season"] == 2026


def test_team_coaches_uses_roster_key(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"roster": [{"person": {"fullName": "Aaron Boone"}, "job": "Manager"}]}
    result = mlb_statsapi.team_coaches(147, season=2026)
    assert mock_get.call_args[0][0] == "team_coaches"
    assert result[0]["job"] == "Manager"


def test_team_coaches_falls_back_to_coaches_key(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"coaches": [{"person": {"fullName": "Aaron Boone"}}]}
    result = mlb_statsapi.team_coaches(147)
    assert len(result) == 1


def test_team_affiliates_passes_teamids(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"teams": [{"id": 4553}]}
    result = mlb_statsapi.team_affiliates(147, season=2026)
    params = mock_get.call_args[0][1]
    assert params["teamIds"] == 147
    assert len(result) == 1


def test_team_alumni_passes_group(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"roster": []}
    mlb_statsapi.team_alumni(147, season=2025, group="P")
    params = mock_get.call_args[0][1]
    assert params["group"] == "P"


def test_team_personnel_returns_list(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"roster": [{"person": {"fullName": "Brian Cashman"}}]}
    result = mlb_statsapi.team_personnel(147)
    assert mock_get.call_args[0][0] == "team_personnel"
    assert len(result) == 1


# ---------------------------------------------------------------------------
# team_stats_data() / hitting_streaks() / transactions()
# ---------------------------------------------------------------------------


def test_team_stats_data_calls_correct_endpoint(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"stats": [{"type": {"displayName": "season"}}]}
    result = mlb_statsapi.team_stats_data(147, 2026, group="pitching")
    assert mock_get.call_args[0][0] == "team_stats"
    params = mock_get.call_args[0][1]
    assert params["group"] == "pitching"
    assert len(result) == 1


def test_hitting_streaks_passes_required_params(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"streaks": []}
    mlb_statsapi.hitting_streaks(season=2026, limit=20)
    params = mock_get.call_args[0][1]
    assert params["season"] == 2026
    assert params["limit"] == 20
    assert "streakType" in params
    assert "streakSpan" in params


def test_transactions_date_range(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"transactions": [{"id": "abc123"}]}
    result = mlb_statsapi.transactions(startDate="2026-05-01", endDate="2026-05-07")
    params = mock_get.call_args[0][1]
    assert params["startDate"] == "2026-05-01"
    assert params["endDate"] == "2026-05-07"
    assert "date" not in params
    assert result[0]["id"] == "abc123"


def test_transactions_single_date(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"transactions": []}
    mlb_statsapi.transactions(startDate="2026-05-01")
    params = mock_get.call_args[0][1]
    assert params["date"] == "2026-05-01"
    assert "startDate" not in params


def test_transactions_team_filter(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"transactions": []}
    mlb_statsapi.transactions(startDate="2026-05-01", teamId=147)
    params = mock_get.call_args[0][1]
    assert params["teamId"] == 147


def test_transactions_empty_response(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {}
    result = mlb_statsapi.transactions(startDate="2026-01-01")
    assert result == []


# ---------------------------------------------------------------------------
# play_by_play() / linescore_data() / win_probability() / context_metrics()
# home_run_derby()
# ---------------------------------------------------------------------------


def test_play_by_play_calls_correct_endpoint(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"allPlays": [], "scoringPlays": []}
    result = mlb_statsapi.play_by_play(716463)
    assert mock_get.call_args[0][0] == "game_playByPlay"
    assert "allPlays" in result


def test_linescore_data_returns_linescore_key(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"linescore": {"innings": [], "outs": 2}}
    result = mlb_statsapi.linescore_data(716463)
    assert mock_get.call_args[0][0] == "game_linescore"
    assert "innings" in result


def test_linescore_data_falls_back_to_full_response(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"innings": []}
    result = mlb_statsapi.linescore_data(716463)
    assert "innings" in result


def test_win_probability_returns_list(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"winProbability": [{"homeTeamWinProbability": 0.55}]}
    result = mlb_statsapi.win_probability(716463)
    assert mock_get.call_args[0][0] == "game_winProbability"
    assert result[0]["homeTeamWinProbability"] == 0.55


def test_context_metrics_returns_dict(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"homeTeamWinProbability": 0.6, "awayTeamWinProbability": 0.4}
    result = mlb_statsapi.context_metrics(716463)
    assert mock_get.call_args[0][0] == "game_contextMetrics"
    assert "homeTeamWinProbability" in result


def _make_field_feed(plays):
    """Build a minimal live-feed dict with the given plays."""
    return {"liveData": {"plays": {"allPlays": plays}}}


def test_field_challenges_returns_reviewed_plays(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    play = {
        "atBatIndex": 16,
        "about": {"inning": 2, "halfInning": "bottom", "startTime": "2026-06-09T23:11:00Z", "endTime": "2026-06-09T23:14:00Z"},
        "matchup": {
            "batter": {"id": 621493, "fullName": "Taylor Ward"},
            "pitcher": {"id": 669302, "fullName": "Logan Gilbert"},
        },
        "result": {
            "event": "Fielders Choice Out",
            "description": "Orioles challenged (tag play), call upheld: Taylor Ward reaches on FC.",
            "awayScore": 0,
            "homeScore": 1,
        },
        "reviewDetails": {
            "isOverturned": False,
            "inProgress": False,
            "reviewType": "MA",
            "challengeTeamId": 110,
        },
    }
    mock_get.return_value = _make_field_feed([play])
    result = mlb_statsapi.field_challenges(824830)
    assert mock_get.call_args[0][0] == "game"
    assert len(result) == 1
    c = result[0]
    assert c["atBatIndex"] == 16
    assert c["inning"] == 2
    assert c["halfInning"] == "bottom"
    assert c["event"] == "Fielders Choice Out"
    assert c["reviewType"] == "MA"
    assert c["isOverturned"] is False
    assert c["challenger"] is None


def test_field_challenges_skips_plays_without_review(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    play = {
        "atBatIndex": 1,
        "about": {"inning": 1, "halfInning": "top"},
        "matchup": {},
        "result": {"event": "Single"},
    }
    mock_get.return_value = _make_field_feed([play])
    assert mlb_statsapi.field_challenges(824830) == []


def test_field_challenges_includes_challenger_when_present(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    play = {
        "atBatIndex": 57,
        "about": {"inning": 7, "halfInning": "bottom"},
        "matchup": {
            "batter": {"id": 694212, "fullName": "Samuel Basallo"},
            "pitcher": {"id": 695380, "fullName": "Alex Hoppe"},
        },
        "result": {"event": "Strikeout", "description": "Samuel Basallo challenged (pitch result), confirmed.", "awayScore": 4, "homeScore": 2},
        "reviewDetails": {
            "isOverturned": False,
            "inProgress": False,
            "reviewType": "MJ",
            "challengeTeamId": 110,
            "player": {"id": 694212, "fullName": "Samuel Basallo"},
        },
    }
    mock_get.return_value = _make_field_feed([play])
    result = mlb_statsapi.field_challenges(824830)
    assert result[0]["challenger"]["fullName"] == "Samuel Basallo"
    assert result[0]["reviewType"] == "MJ"


def test_field_challenges_empty_game(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"liveData": {"plays": {"allPlays": []}}}
    assert mlb_statsapi.field_challenges(824830) == []


def _make_live_feed(pitch_events):
    """Build a minimal live-feed dict wrapping a single play with the given pitch events."""
    return {
        "liveData": {
            "plays": {
                "allPlays": [{
                    "atBatIndex": 5,
                    "about": {"inning": 3, "halfInning": "top"},
                    "matchup": {
                        "batter": {"id": 123, "fullName": "Test Batter"},
                        "pitcher": {"id": 456, "fullName": "Test Pitcher"},
                    },
                    "playEvents": pitch_events,
                }]
            }
        }
    }


def test_abs_challenges_returns_challenged_pitches(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    event = {
        "isPitch": True,
        "pitchNumber": 2,
        "playId": "abc-123",
        "startTime": "2026-06-09T22:00:00Z",
        "count": {"balls": 1, "strikes": 1, "outs": 0},
        "details": {
            "call": {"code": "C", "description": "Called Strike"},
            "type": {"code": "FF", "description": "Four-Seam Fastball"},
            "hasReview": True,
        },
        "pitchData": {
            "zone": 14,
            "coordinates": {"pX": 0.85, "pZ": 2.1},
        },
        "reviewDetails": {
            "isOverturned": True,
            "inProgress": False,
            "reviewType": "MJ",
            "challengeTeamId": 147,
            "player": {"id": 123, "fullName": "Test Batter"},
        },
    }
    mock_get.return_value = _make_live_feed([event])
    result = mlb_statsapi.abs_challenges(824830)
    assert mock_get.call_args[0][0] == "game"
    assert len(result) == 1
    c = result[0]
    assert c["atBatIndex"] == 5
    assert c["inning"] == 3
    assert c["halfInning"] == "top"
    assert c["call"] == "Called Strike"
    assert c["callCode"] == "C"
    assert c["pitchType"] == "Four-Seam Fastball"
    assert c["zone"] == 14
    assert c["pX"] == 0.85
    assert c["isOverturned"] is True
    assert c["challenger"]["fullName"] == "Test Batter"


def test_abs_challenges_skips_non_pitch_events(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    non_pitch = {
        "isPitch": False,
        "reviewDetails": {"isOverturned": False, "inProgress": False, "reviewType": "MA", "challengeTeamId": 147},
    }
    mock_get.return_value = _make_live_feed([non_pitch])
    assert mlb_statsapi.abs_challenges(824830) == []


def test_abs_challenges_skips_pitches_without_review(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    normal_pitch = {
        "isPitch": True,
        "pitchNumber": 1,
        "details": {"call": {"code": "B", "description": "Ball"}, "hasReview": False},
        "pitchData": {"zone": 13, "coordinates": {"pX": -1.0, "pZ": 1.5}},
    }
    mock_get.return_value = _make_live_feed([normal_pitch])
    assert mlb_statsapi.abs_challenges(824830) == []


def test_abs_challenges_empty_game(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"liveData": {"plays": {"allPlays": []}}}
    assert mlb_statsapi.abs_challenges(824830) == []


def test_home_run_derby_passes_bracket(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"bracket": {}}
    mlb_statsapi.home_run_derby(716463, bracket=True)
    params = mock_get.call_args[0][1]
    assert params["bracket"] == "true"


# ---------------------------------------------------------------------------
# schedule_postseason() / tied_games()
# ---------------------------------------------------------------------------


def test_schedule_postseason_flattens_games(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"dates": [{"games": [{"gamePk": 1}, {"gamePk": 2}]}, {"games": [{"gamePk": 3}]}]}
    result = mlb_statsapi.schedule_postseason(season=2026)
    assert mock_get.call_args[0][0] == "schedule_postseason"
    assert len(result) == 3


def test_tied_games_flattens_games(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"dates": [{"games": [{"gamePk": 99}]}]}
    result = mlb_statsapi.tied_games(season=2026)
    assert mock_get.call_args[0][0] == "schedule_tied"
    assert result[0]["gamePk"] == 99


# ---------------------------------------------------------------------------
# venue() / divisions() / seasons() / attendance()
# ---------------------------------------------------------------------------


def test_venue_returns_first_venue(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"venues": [{"id": 3313, "name": "Fenway Park"}]}
    result = mlb_statsapi.venue(3313)
    assert mock_get.call_args[0][0] == "venue"
    assert result["name"] == "Fenway Park"


def test_venue_empty_returns_empty_dict(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"venues": []}
    result = mlb_statsapi.venue(9999)
    assert result == {}


def test_divisions_passes_sportid(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"divisions": [{"id": 200, "name": "AL West"}]}
    result = mlb_statsapi.divisions(sportId=1)
    assert mock_get.call_args[0][0] == "divisions"
    assert len(result) == 1


def test_seasons_passes_all_flag(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"seasons": [{"seasonId": "2026"}, {"seasonId": "2025"}]}
    result = mlb_statsapi.seasons(sportId=1)
    params = mock_get.call_args[0][1]
    assert params["all"] is True
    assert len(result) == 2


def test_attendance_passes_teamid(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"records": [{"teamRecords": [], "totalAttendance": 2500000}]}
    result = mlb_statsapi.attendance(teamId=147, season=2026)
    params = mock_get.call_args[0][1]
    assert params["teamId"] == 147
    assert "totalAttendance" in result


def test_attendance_empty_returns_empty_dict(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"records": []}
    result = mlb_statsapi.attendance(teamId=147)
    assert result == {}


# ---------------------------------------------------------------------------
# draft()
# ---------------------------------------------------------------------------


def test_draft_returns_picks(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"drafts": {"picks": [{"pickNumber": 1, "person": {"fullName": "Player A"}}]}}
    result = mlb_statsapi.draft(year=2026)
    assert mock_get.call_args[0][0] == "draft"
    assert result[0]["pickNumber"] == 1


def test_draft_passes_round_and_team(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {"drafts": {"picks": []}}
    mlb_statsapi.draft(year=2026, round=1, teamId=147)
    params = mock_get.call_args[0][1]
    assert params["round"] == 1
    assert params["teamId"] == 147


def test_draft_empty_response(mocker):
    mock_get = mocker.patch("mlb_statsapi.get")
    mock_get.return_value = {}
    result = mlb_statsapi.draft(year=2026)
    assert result == []
