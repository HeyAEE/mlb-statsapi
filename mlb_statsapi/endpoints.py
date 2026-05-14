# MLB Stats API endpoint registry
#
# Each entry describes one API endpoint:
#
#   url           - URL template; path params are in {braces}
#   path_params   - required/optional segments embedded in the URL path
#   query_params  - all valid query-string parameters for the endpoint
#   required_params - list of OR-groups; at least one group must be fully
#                     satisfied. An empty inner list ([[]]) means no params
#                     are required.
#   note          - optional developer note shown by mlb_statsapi.notes()
#
# Compared to toddrob99/MLB-StatsAPI:
#   - Dropped Python 2 shims
#   - Fixed missing query params (e.g. sportId on /stats, season on /schedule)
#   - Added 2026 endpoints: challenge_reviews, game_review_history
#   - Added hydrate where the API actually supports it

BASE_URL = "https://statsapi.mlb.com/api/"

_VER_V1: dict = {
    "type": "str",
    "default": "v1",
    "leading_slash": False,
    "trailing_slash": False,
    "required": True,
}

_VER_V1_1: dict = {
    "type": "str",
    "default": "v1.1",
    "leading_slash": False,
    "trailing_slash": False,
    "required": True,
}


def _team_id_path(required: bool = True) -> dict:
    return {
        "type": "str",
        "default": None,
        "leading_slash": False,
        "trailing_slash": False,
        "required": required,
    }


ENDPOINTS: dict[str, dict] = {
    # -------------------------------------------------------------------------
    # Attendance
    # -------------------------------------------------------------------------
    "attendance": {
        "url": BASE_URL + "{ver}/attendance",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "teamId",
            "leagueId",
            "season",
            "date",
            "leagueListId",
            "gameType",
            "fields",
        ],
        "required_params": [["teamId"], ["leagueId"], ["leagueListId"]],
    },
    # -------------------------------------------------------------------------
    # Awards
    # -------------------------------------------------------------------------
    "awards": {
        "url": BASE_URL + "{ver}/awards{awardId}{recipients}",
        "path_params": {
            "ver": _VER_V1,
            "awardId": {
                "type": "str",
                "default": None,
                "leading_slash": True,
                "trailing_slash": False,
                "required": False,
            },
            "recipients": {
                "type": "bool",
                "default": True,
                "True": "/recipients",
                "False": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": False,
            },
        },
        "query_params": ["sportId", "leagueId", "season", "hydrate", "fields"],
        "required_params": [[]],
        "note": "Call with no parameters to return a list of valid awardIds.",
    },
    # -------------------------------------------------------------------------
    # Ball/strike challenges (2026+)
    # Challenge review data is embedded in the live game feed (game endpoint).
    # This endpoint returns official review decisions league-wide.
    # -------------------------------------------------------------------------
    "challenge_reviews": {
        "url": BASE_URL + "{ver}/challengeReviews",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "gamePk",
            "teamId",
            "reviewType",
            "isOverturned",
            "startDate",
            "endDate",
            "season",
            "sportId",
            "fields",
        ],
        "required_params": [[]],
        "note": (
            "2026+: Returns ball/strike challenge review decisions. "
            "reviewType: 'MJ'=manager challenge, 'MF'=field play. "
            "Per-pitch challenge data is also embedded in the game live feed under "
            "liveData.plays.allPlays[*].pitchData.review."
        ),
    },
    # -------------------------------------------------------------------------
    # Conferences
    # -------------------------------------------------------------------------
    "conferences": {
        "url": BASE_URL + "{ver}/conferences",
        "path_params": {"ver": _VER_V1},
        "query_params": ["conferenceId", "season", "fields"],
        "required_params": [[]],
    },
    # -------------------------------------------------------------------------
    # Divisions
    # -------------------------------------------------------------------------
    "divisions": {
        "url": BASE_URL + "{ver}/divisions",
        "path_params": {"ver": _VER_V1},
        "query_params": ["divisionId", "leagueId", "sportId", "season", "fields"],
        "required_params": [[]],
        "note": "Call with no parameters to return all divisions.",
    },
    # -------------------------------------------------------------------------
    # Draft
    # -------------------------------------------------------------------------
    "draft": {
        "url": BASE_URL + "{ver}/draft{prospects}{year}{latest}",
        "path_params": {
            "ver": _VER_V1,
            "prospects": {
                "type": "bool",
                "default": False,
                "True": "/prospects",
                "False": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": False,
            },
            "year": {
                "type": "str",
                "default": "",
                "leading_slash": True,
                "trailing_slash": False,
                "required": False,
            },
            "latest": {
                "type": "bool",
                "default": False,
                "True": "/latest",
                "False": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": False,
            },
        },
        "query_params": [
            "limit",
            "fields",
            "round",
            "name",
            "school",
            "state",
            "country",
            "position",
            "teamId",
            "playerId",
            "bisPlayerId",
        ],
        "required_params": [[]],
        "note": (
            'No query parameters are honored when "latest" is used (year still required). '
            '"prospects" and "latest" cannot be combined.'
        ),
    },
    # -------------------------------------------------------------------------
    # Game — live feed (v1.1)
    # Contains 2026 ABS/challenge data under liveData.plays.allPlays[*].pitchData.review
    # -------------------------------------------------------------------------
    "game": {
        "url": BASE_URL + "{ver}/game/{gamePk}/feed/live",
        "path_params": {
            "ver": _VER_V1_1,
            "gamePk": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["timecode", "hydrate", "fields"],
        "required_params": [[]],
        "note": (
            "2026+: Per-pitch ball/strike challenge data is at "
            "liveData.plays.allPlays[*].playEvents[*].pitchData.review "
            "when hasReview=true."
        ),
    },
    "game_diff": {
        "url": BASE_URL + "{ver}/game/{gamePk}/feed/live/diffPatch",
        "path_params": {
            "ver": _VER_V1_1,
            "gamePk": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["startTimecode", "endTimecode"],
        "required_params": [["startTimecode", "endTimecode"]],
    },
    "game_timestamps": {
        "url": BASE_URL + "{ver}/game/{gamePk}/feed/live/timestamps",
        "path_params": {
            "ver": _VER_V1_1,
            "gamePk": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": [],
        "required_params": [[]],
    },
    "game_changes": {
        "url": BASE_URL + "{ver}/game/changes",
        "path_params": {"ver": _VER_V1},
        "query_params": ["updatedSince", "sportId", "gameType", "season", "fields"],
        "required_params": [["updatedSince"]],
    },
    "game_contextMetrics": {
        "url": BASE_URL + "{ver}/game/{gamePk}/contextMetrics",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["timecode", "fields"],
        "required_params": [[]],
    },
    "game_winProbability": {
        "url": BASE_URL + "{ver}/game/{gamePk}/winProbability",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["timecode", "fields"],
        "required_params": [[]],
        "note": "For current win probability only, prefer game_contextMetrics.",
    },
    "game_boxscore": {
        "url": BASE_URL + "{ver}/game/{gamePk}/boxscore",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["timecode", "fields"],
        "required_params": [[]],
    },
    "game_content": {
        "url": BASE_URL + "{ver}/game/{gamePk}/content",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["highlightLimit"],
        "required_params": [[]],
    },
    "game_color": {
        "url": BASE_URL + "{ver}/game/{gamePk}/feed/color",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["timecode", "fields"],
        "required_params": [[]],
    },
    "game_color_diff": {
        "url": BASE_URL + "{ver}/game/{gamePk}/feed/color/diffPatch",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["startTimecode", "endTimecode"],
        "required_params": [["startTimecode", "endTimecode"]],
    },
    "game_color_timestamps": {
        "url": BASE_URL + "{ver}/game/{gamePk}/feed/color/timestamps",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": [],
        "required_params": [[]],
    },
    "game_linescore": {
        "url": BASE_URL + "{ver}/game/{gamePk}/linescore",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["timecode", "fields"],
        "required_params": [[]],
    },
    "game_playByPlay": {
        "url": BASE_URL + "{ver}/game/{gamePk}/playByPlay",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["timecode", "fields"],
        "required_params": [[]],
    },
    # 2026+: review history for a specific game (challenge overturns, ABS decisions)
    "game_review_history": {
        "url": BASE_URL + "{ver}/game/{gamePk}/reviewHistory",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": _team_id_path(),
        },
        "query_params": ["fields"],
        "required_params": [[]],
        "note": "2026+: Returns all review/challenge decisions for a completed game.",
    },
    "game_uniforms": {
        "url": BASE_URL + "{ver}/uniforms/game",
        "path_params": {"ver": _VER_V1},
        "query_params": ["gamePks", "fields"],
        "required_params": [["gamePks"]],
    },
    # -------------------------------------------------------------------------
    # Game pace
    # -------------------------------------------------------------------------
    "gamePace": {
        "url": BASE_URL + "{ver}/gamePace",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "season",
            "teamIds",
            "leagueIds",
            "leagueListId",
            "sportId",
            "gameType",
            "startDate",
            "endDate",
            "venueIds",
            "orgType",
            "includeChildren",
            "fields",
        ],
        "required_params": [["season"]],
    },
    # -------------------------------------------------------------------------
    # High/Low stats
    # -------------------------------------------------------------------------
    "highLow": {
        "url": BASE_URL + "{ver}/highLow/{orgType}",
        "path_params": {
            "ver": _VER_V1,
            "orgType": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": [
            "statGroup",
            "sortStat",
            "season",
            "gameType",
            "teamId",
            "leagueId",
            "sportIds",
            "limit",
            "fields",
        ],
        "required_params": [["sortStat", "season"]],
        "note": "Valid orgType values: player, team, division, league, sport, types.",
    },
    # -------------------------------------------------------------------------
    # Home Run Derby
    # -------------------------------------------------------------------------
    "homeRunDerby": {
        "url": BASE_URL + "{ver}/homeRunDerby/{gamePk}{bracket}{pool}",
        "path_params": {
            "ver": _VER_V1,
            "gamePk": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
            "bracket": {
                "type": "bool",
                "default": False,
                "True": "/bracket",
                "False": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": False,
            },
            "pool": {
                "type": "bool",
                "default": False,
                "True": "/pool",
                "False": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": False,
            },
        },
        "query_params": ["fields"],
        "required_params": [[]],
    },
    # -------------------------------------------------------------------------
    # Jobs / umpires
    # -------------------------------------------------------------------------
    "jobs": {
        "url": BASE_URL + "{ver}/jobs",
        "path_params": {"ver": _VER_V1},
        "query_params": ["jobType", "sportId", "date", "fields"],
        "required_params": [["jobType"]],
    },
    "jobs_umpires": {
        "url": BASE_URL + "{ver}/jobs/umpires",
        "path_params": {"ver": _VER_V1},
        "query_params": ["sportId", "date", "fields"],
        "required_params": [[]],
    },
    "jobs_umpire_games": {
        "url": BASE_URL + "{ver}/jobs/umpires/games/{umpireId}",
        "path_params": {
            "ver": _VER_V1,
            "umpireId": {
                "type": "str",
                "default": None,
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["season", "fields"],
        "required_params": [["season"]],
    },
    "jobs_datacasters": {
        "url": BASE_URL + "{ver}/jobs/datacasters",
        "path_params": {"ver": _VER_V1},
        "query_params": ["sportId", "date", "fields"],
        "required_params": [[]],
    },
    "jobs_officialScorers": {
        "url": BASE_URL + "{ver}/jobs/officialScorers",
        "path_params": {"ver": _VER_V1},
        "query_params": ["timecode", "fields"],
        "required_params": [[]],
    },
    # -------------------------------------------------------------------------
    # League
    # -------------------------------------------------------------------------
    "league": {
        "url": BASE_URL + "{ver}/league",
        "path_params": {"ver": _VER_V1},
        "query_params": ["sportId", "leagueIds", "seasons", "fields"],
        "required_params": [["sportId"], ["leagueIds"]],
    },
    "league_allStarBallot": {
        "url": BASE_URL + "{ver}/league/{leagueId}/allStarBallot",
        "path_params": {
            "ver": _VER_V1,
            "leagueId": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["season", "fields"],
        "required_params": [["season"]],
    },
    "league_allStarWriteIns": {
        "url": BASE_URL + "{ver}/league/{leagueId}/allStarWriteIns",
        "path_params": {
            "ver": _VER_V1,
            "leagueId": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["season", "fields"],
        "required_params": [["season"]],
    },
    "league_allStarFinalVote": {
        "url": BASE_URL + "{ver}/league/{leagueId}/allStarFinalVote",
        "path_params": {
            "ver": _VER_V1,
            "leagueId": {
                "type": "str",
                "default": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["season", "fields"],
        "required_params": [["season"]],
    },
    # -------------------------------------------------------------------------
    # Meta (lookup tables)
    # -------------------------------------------------------------------------
    "meta": {
        "url": BASE_URL + "{ver}/{type}",
        "path_params": {
            "ver": _VER_V1,
            "type": {
                "type": "str",
                "default": None,
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": [],
        "required_params": [[]],
        "note": (
            "Valid types: awards, baseballStats, eventTypes, gameStatus, gameTypes, "
            "hitTrajectories, jobTypes, languages, leagueLeaderTypes, logicalEvents, "
            "metrics, pitchCodes, pitchTypes, platforms, positions, reviewReasons, "
            "rosterTypes, runnerDetailTypes, scheduleEventTypes, scheduleTypes, "
            "situationCodes, sky, standingsTypes, statGroups, statTypes, "
            "violationTypes, windDirection. "
            "2026+: reviewReasons includes ball/strike challenge types."
        ),
    },
    # -------------------------------------------------------------------------
    # People / person
    # -------------------------------------------------------------------------
    "people": {
        "url": BASE_URL + "{ver}/people",
        "path_params": {"ver": _VER_V1},
        "query_params": ["personIds", "hydrate", "fields"],
        "required_params": [["personIds"]],
    },
    "people_changes": {
        "url": BASE_URL + "{ver}/people/changes",
        "path_params": {"ver": _VER_V1},
        "query_params": ["updatedSince", "fields"],
        "required_params": [[]],
    },
    "people_freeAgents": {
        "url": BASE_URL + "{ver}/people/freeAgents",
        "path_params": {"ver": _VER_V1},
        "query_params": ["leagueId", "order", "hydrate", "fields"],
        "required_params": [[]],
    },
    "person": {
        "url": BASE_URL + "{ver}/people/{personId}",
        "path_params": {
            "ver": _VER_V1,
            "personId": {
                "type": "str",
                "default": None,
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["hydrate", "fields"],
        "required_params": [[]],
    },
    "person_stats": {
        "url": BASE_URL + "{ver}/people/{personId}/stats/game/{gamePk}",
        "path_params": {
            "ver": _VER_V1,
            "personId": {
                "type": "str",
                "default": None,
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
            "gamePk": {
                "type": "str",
                "default": None,
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["fields"],
        "required_params": [[]],
        "note": 'Use "current" instead of a gamePk for a player\'s current game stats.',
    },
    # -------------------------------------------------------------------------
    # Schedule
    # -------------------------------------------------------------------------
    "schedule": {
        "url": BASE_URL + "{ver}/schedule",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "scheduleType",
            "eventTypes",
            "hydrate",
            "teamId",
            "leagueId",
            "sportId",
            "gamePk",
            "gamePks",
            "venueIds",
            "gameTypes",
            "date",
            "startDate",
            "endDate",
            "opponentId",
            "season",
            "fields",
        ],
        "required_params": [["sportId"], ["gamePk"], ["gamePks"]],
    },
    "schedule_tied": {
        "url": BASE_URL + "{ver}/schedule/games/tied",
        "path_params": {"ver": _VER_V1},
        "query_params": ["gameTypes", "season", "hydrate", "fields"],
        "required_params": [["season"]],
    },
    "schedule_postseason": {
        "url": BASE_URL + "{ver}/schedule/postseason",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "gameTypes",
            "seriesNumber",
            "teamId",
            "sportId",
            "season",
            "hydrate",
            "fields",
        ],
        "required_params": [[]],
    },
    "schedule_postseason_series": {
        "url": BASE_URL + "{ver}/schedule/postseason/series",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "gameTypes",
            "seriesNumber",
            "teamId",
            "sportId",
            "season",
            "fields",
        ],
        "required_params": [[]],
    },
    "schedule_postseason_tuneIn": {
        "url": BASE_URL + "{ver}/schedule/postseason/tuneIn",
        "path_params": {"ver": _VER_V1},
        "query_params": ["teamId", "sportId", "season", "hydrate", "fields"],
        "required_params": [[]],
        "note": "This endpoint appears to return no data.",
    },
    # -------------------------------------------------------------------------
    # Seasons
    # -------------------------------------------------------------------------
    "seasons": {
        "url": BASE_URL + "{ver}/seasons{all}",
        "path_params": {
            "ver": _VER_V1,
            "all": {
                "type": "bool",
                "default": False,
                "True": "/all",
                "False": "",
                "leading_slash": False,
                "trailing_slash": False,
                "required": False,
            },
        },
        "query_params": ["season", "sportId", "divisionId", "leagueId", "fields"],
        "required_params": [["sportId"], ["divisionId"], ["leagueId"]],
        "note": 'Pass all=True to query all seasons. divisionId and leagueId are supported with all=True.',
    },
    "season": {
        "url": BASE_URL + "{ver}/seasons/{seasonId}",
        "path_params": {
            "ver": _VER_V1,
            "seasonId": {
                "type": "str",
                "default": False,
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["sportId", "fields"],
        "required_params": [["sportId"]],
    },
    # -------------------------------------------------------------------------
    # Sports
    # -------------------------------------------------------------------------
    "sports": {
        "url": BASE_URL + "{ver}/sports",
        "path_params": {"ver": _VER_V1},
        "query_params": ["sportId", "fields"],
        "required_params": [[]],
    },
    "sports_players": {
        "url": BASE_URL + "{ver}/sports/{sportId}/players",
        "path_params": {
            "ver": _VER_V1,
            "sportId": {
                "type": "str",
                "default": "1",
                "leading_slash": False,
                "trailing_slash": False,
                "required": True,
            },
        },
        "query_params": ["season", "gameType", "hasStats", "fields"],
        "required_params": [["season"]],
        "note": "sportId=1 is MLB; sportId=11 is AAA; sportId=12 is AA. See meta('statGroups') for full list.",
    },
    # -------------------------------------------------------------------------
    # Standings
    # -------------------------------------------------------------------------
    "standings": {
        "url": BASE_URL + "{ver}/standings",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "leagueId",
            "season",
            "standingsTypes",
            "date",
            "hydrate",
            "fields",
        ],
        "required_params": [["leagueId"]],
    },
    # -------------------------------------------------------------------------
    # Stats
    # Fix: upstream was missing sportId (issue #150); sportIds was present but
    # the API also accepts the singular sportId for single-sport filtering.
    # -------------------------------------------------------------------------
    "stats": {
        "url": BASE_URL + "{ver}/stats",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "stats",
            "playerPool",
            "position",
            "teamId",
            "leagueId",
            "limit",
            "offset",
            "group",
            "gameType",
            "season",
            "sportId",
            "sportIds",
            "sortStat",
            "order",
            "hydrate",
            "fields",
            "personId",
            "metrics",
            "startDate",
            "endDate",
        ],
        "required_params": [["stats", "group"]],
        "note": "Defaults to 50 records if no limit is specified. sportId filters to a single sport; sportIds accepts a comma-separated list.",
    },
    "stats_leaders": {
        "url": BASE_URL + "{ver}/stats/leaders",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "leaderCategories",
            "playerPool",
            "leaderGameTypes",
            "statGroup",
            "season",
            "leagueId",
            "sportId",
            "hydrate",
            "limit",
            "fields",
            "statType",
        ],
        "required_params": [["leaderCategories"]],
        "note": "When excluding season to get all-time leaders, include statType=statsSingleSeason.",
    },
    "stats_streaks": {
        "url": BASE_URL + "{ver}/stats/streaks",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "streakType",
            "streakSpan",
            "gameType",
            "season",
            "sportId",
            "limit",
            "hydrate",
            "fields",
        ],
        "required_params": [["streakType", "streakSpan", "season", "sportId", "limit"]],
        "note": (
            "Valid streakType: hittingStreakOverall, hittingStreakHome, hittingStreakAway, "
            "onBaseOverall, onBaseHome, onBaseAway. "
            "Valid streakSpan: career, season, currentStreak, currentStreakInSeason, notable, notableInSeason."
        ),
    },
    # -------------------------------------------------------------------------
    # Teams
    # -------------------------------------------------------------------------
    "teams": {
        "url": BASE_URL + "{ver}/teams",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "season",
            "activeStatus",
            "leagueIds",
            "sportId",
            "sportIds",
            "gameType",
            "hydrate",
            "fields",
        ],
        "required_params": [[]],
    },
    "teams_history": {
        "url": BASE_URL + "{ver}/teams/history",
        "path_params": {"ver": _VER_V1},
        "query_params": ["teamIds", "startSeason", "endSeason", "fields"],
        "required_params": [["teamIds"]],
    },
    "teams_stats": {
        "url": BASE_URL + "{ver}/teams/stats",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "season",
            "sportIds",
            "group",
            "gameType",
            "stats",
            "order",
            "sortStat",
            "fields",
            "startDate",
            "endDate",
        ],
        "required_params": [["season", "group", "stats"]],
        "note": "Use meta('statGroups') for group values, meta('statTypes') for stats values.",
    },
    "teams_affiliates": {
        "url": BASE_URL + "{ver}/teams/affiliates",
        "path_params": {"ver": _VER_V1},
        "query_params": ["teamIds", "sportId", "season", "hydrate", "fields"],
        "required_params": [["teamIds"]],
    },
    "team": {
        "url": BASE_URL + "{ver}/teams/{teamId}",
        "path_params": {"ver": _VER_V1, "teamId": _team_id_path()},
        "query_params": ["season", "sportId", "hydrate", "fields"],
        "required_params": [[]],
    },
    "team_alumni": {
        "url": BASE_URL + "{ver}/teams/{teamId}/alumni",
        "path_params": {"ver": _VER_V1, "teamId": _team_id_path()},
        "query_params": ["season", "group", "hydrate", "fields"],
        "required_params": [["season", "group"]],
    },
    "team_coaches": {
        "url": BASE_URL + "{ver}/teams/{teamId}/coaches",
        "path_params": {"ver": _VER_V1, "teamId": _team_id_path()},
        "query_params": ["season", "date", "fields"],
        "required_params": [[]],
    },
    "team_personnel": {
        "url": BASE_URL + "{ver}/teams/{teamId}/personnel",
        "path_params": {"ver": _VER_V1, "teamId": _team_id_path()},
        "query_params": ["date", "fields"],
        "required_params": [[]],
    },
    "team_leaders": {
        "url": BASE_URL + "{ver}/teams/{teamId}/leaders",
        "path_params": {"ver": _VER_V1, "teamId": _team_id_path()},
        "query_params": [
            "leaderCategories",
            "season",
            "leaderGameTypes",
            "hydrate",
            "limit",
            "fields",
        ],
        "required_params": [["leaderCategories", "season"]],
    },
    "team_roster": {
        "url": BASE_URL + "{ver}/teams/{teamId}/roster",
        "path_params": {"ver": _VER_V1, "teamId": _team_id_path()},
        "query_params": ["rosterType", "season", "date", "hydrate", "fields"],
        "required_params": [[]],
        "note": (
            "Common rosterType values: active (default), fullRoster, 40Man, "
            "nonRosterInvitees, coach, fullSeason, depthChart. "
            "2026+: expandedRoster reflects the 26-man active roster rule."
        ),
    },
    "team_stats": {
        "url": BASE_URL + "{ver}/teams/{teamId}/stats",
        "path_params": {"ver": _VER_V1, "teamId": _team_id_path()},
        "query_params": [
            "season",
            "group",
            "gameType",
            "stats",
            "sportIds",
            "sitCodes",
            "fields",
        ],
        "required_params": [["season", "group"]],
        "note": (
            "Use meta('statGroups') for group values, meta('statTypes') for stats values, "
            "meta('situationCodes') for sitCodes. Use sitCodes with stats=statSplits."
        ),
    },
    "team_uniforms": {
        "url": BASE_URL + "{ver}/uniforms/team",
        "path_params": {"ver": _VER_V1},
        "query_params": ["teamIds", "season", "fields"],
        "required_params": [["teamIds"]],
    },
    # -------------------------------------------------------------------------
    # Transactions
    # -------------------------------------------------------------------------
    "transactions": {
        "url": BASE_URL + "{ver}/transactions",
        "path_params": {"ver": _VER_V1},
        "query_params": [
            "teamId",
            "playerId",
            "date",
            "startDate",
            "endDate",
            "sportId",
            "fields",
        ],
        "required_params": [
            ["teamId"],
            ["playerId"],
            ["date"],
            ["startDate", "endDate"],
        ],
    },
    # -------------------------------------------------------------------------
    # Venue
    # -------------------------------------------------------------------------
    "venue": {
        "url": BASE_URL + "{ver}/venues",
        "path_params": {"ver": _VER_V1},
        "query_params": ["venueIds", "season", "hydrate", "fields"],
        "required_params": [["venueIds"]],
    },
}
