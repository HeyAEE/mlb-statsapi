# encoding=utf-8
"""mlb-statsapi — Python wrapper for the MLB Stats API.

Maintained fork of toddrob99/MLB-StatsAPI, updated for Python 3.10+
with type annotations, comprehensive endpoint coverage, and 2026 rule changes.

Quickstart::

    import mlb_statsapi as mlb

    # High-level helpers
    games = mlb.schedule(start_date="2026-04-01", end_date="2026-04-07", sportId=1)
    print(mlb.standings())

    # Raw API access — all registered params pass through without force=True
    data = mlb.get("stats", {"stats": "season", "group": "hitting", "sportId": 21, "season": 2026})

Original project: https://github.com/toddrob99/MLB-StatsAPI (Todd Roberts)
License: GPL-3.0-or-later
"""

from __future__ import annotations

import copy
import logging
from datetime import datetime
from typing import Any

import requests

from . import endpoints as _endpoints

__version__ = "2.1.0"

BASE_URL: str = _endpoints.BASE_URL
ENDPOINTS: dict[str, dict] = _endpoints.ENDPOINTS

logger = logging.getLogger("mlb_statsapi")


# ---------------------------------------------------------------------------
# Core API call
# ---------------------------------------------------------------------------


def get(
    endpoint: str,
    params: dict[str, Any] | None = None,
    force: bool = False,
    *,
    request_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Call the MLB Stats API and return the parsed JSON response.

    All parameters listed in the endpoint's ``query_params`` registry pass
    through to the request automatically — no ``force=True`` needed for
    registered params.  Unknown parameters (not in the registry) are logged
    as a warning and dropped unless ``force=True`` is passed.

    Args:
        endpoint: Endpoint key from :data:`ENDPOINTS` (e.g. ``"schedule"``).
        params: Query/path parameters as a plain dict.
        force: When ``True``, include unknown parameters in the request
            instead of dropping them.  Useful for undocumented API fields or
            edge cases not yet in the registry.
        request_kwargs: Extra keyword arguments forwarded to
            :func:`requests.get` (e.g. ``timeout``, ``proxies``).

    Returns:
        Parsed JSON response as a Python dict.

    Raises:
        ValueError: Unknown endpoint key, or required parameters missing.
        requests.HTTPError: Non-2xx response from the API.
    """
    if params is None:
        params = {}
    if request_kwargs is None:
        request_kwargs = {}

    ep = ENDPOINTS.get(endpoint)
    if not ep:
        raise ValueError(
            f"Unknown endpoint: {endpoint!r}. "
            f"Call mlb_statsapi.notes() with no arguments to list valid endpoints."
        )

    url = ep["url"]
    path_params: dict[str, str] = {}
    query_params: dict[str, str] = {}

    for p, pv in params.items():
        if ep["path_params"].get(p):
            spec = ep["path_params"][p]
            if spec.get("type") == "bool":
                path_params[p] = spec["True"] if str(pv).lower() == "true" else spec.get("False", "")
            else:
                path_params[p] = str(pv)
        elif p in ep["query_params"]:
            query_params[p] = str(pv)
        else:
            if force:
                logger.debug("Unknown param %r forced into query string.", p)
                query_params[p] = str(pv)
            else:
                logger.warning(
                    "Parameter %r is not registered for endpoint %r and will be ignored. "
                    "Pass force=True to include it anyway, or open an issue if this param "
                    "should be in the registry.",
                    p,
                    endpoint,
                )

    # Substitute path parameters
    for k, v in path_params.items():
        spec = ep["path_params"][k]
        url = url.replace(
            "{" + k + "}",
            ("/" if spec["leading_slash"] else "") + v + ("/" if spec["trailing_slash"] else ""),
        )

    # Handle remaining unfilled path parameter placeholders
    while "{" in url and "}" in url:
        start = url.index("{")
        end = url.index("}")
        param = url[start + 1 : end]
        spec = ep.get("path_params", {}).get(param, {})
        if spec.get("required"):
            default = spec.get("default")
            if default and default != "":
                logger.debug("Using default for required path param {%s}: %s", param, default)
                url = url.replace(
                    "{" + param + "}",
                    ("/" if spec["leading_slash"] else "") + str(default) + ("/" if spec["trailing_slash"] else ""),
                )
            else:
                if force:
                    logger.warning("Missing required path param {%s}, proceeding per force=True.", param)
                    url = url.replace("{" + param + "}", "")
                else:
                    raise ValueError(f"Missing required path parameter {{{param}}} for endpoint {endpoint!r}.")
        else:
            url = url.replace("{" + param + "}", "")

    # Append query string
    for k, v in query_params.items():
        sep = "?" if "?" not in url else "&"
        url += f"{sep}{k}={v}"

    # Validate required params
    satisfied = False
    missing: list[str] = []
    for group in ep.get("required_params", []):
        if not group:
            satisfied = True
            break
        missing = [p for p in group if p not in query_params]
        if not missing:
            satisfied = True
            break

    if not satisfied and not force:
        note = f"\n  Endpoint note: {ep['note']}" if ep.get("note") else ""
        raise ValueError(
            f"Missing required parameter(s): {', '.join(missing)}.\n"
            f"  Required params for {endpoint!r}: {ep.get('required_params', [])}"
            f"{note}"
        )

    logger.debug("GET %s", url)
    response = requests.get(url, **request_kwargs)
    response.raise_for_status()
    return response.json()


# ---------------------------------------------------------------------------
# High-level helper functions
# All preserve the original toddrob99/MLB-StatsAPI public API surface.
# ---------------------------------------------------------------------------


def schedule(
    date: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    team: int | str = "",
    opponent: int | str = "",
    sportId: int = 1,
    game_id: int | None = None,
    leagueId: int | str | None = None,
    season: int | str | None = None,
    include_series_status: bool = True,
) -> list[dict[str, Any]]:
    """Return a list of game dicts for a given date range and/or team.

    Each dict includes ``game_id``, ``game_date``, ``away_name``,
    ``home_name``, ``status``, scores, probable pitchers, and a human-readable
    ``summary`` string.
    """
    if end_date and not start_date:
        date = end_date
        end_date = None
    if start_date and not end_date:
        date = start_date
        start_date = None

    params: dict[str, Any] = {"sportId": str(sportId)}

    if date:
        params["date"] = date
    elif start_date and end_date:
        params.update({"startDate": start_date, "endDate": end_date})

    if team != "":
        params["teamId"] = str(team)
    if opponent != "":
        params["opponentId"] = str(opponent)
    if game_id:
        params["gamePks"] = game_id
    if leagueId:
        params["leagueId"] = leagueId
    if season:
        params["season"] = season

    hydrate = "decisions,probablePitcher(note),linescore,broadcasts,game(content(media(epg)))"
    if include_series_status:
        date_str = str(date or start_date or "")
        end_str = str(end_date or "")
        if date_str == "2014-03-11" or (date_str <= "2014-03-11" <= end_str):
            logger.warning(
                "Skipping seriesStatus hydration — the MLB API returns a server error for 2014-03-11."
            )
        else:
            hydrate += ",seriesStatus"
    params["hydrate"] = hydrate

    r = get("schedule", params)
    if r.get("totalItems") == 0:
        return []

    games: list[dict[str, Any]] = []
    for date_entry in r.get("dates", []):
        for game in date_entry.get("games", []):
            info: dict[str, Any] = {
                "game_id": game["gamePk"],
                "game_datetime": game["gameDate"],
                "game_date": date_entry["date"],
                "game_type": game["gameType"],
                "status": game["status"]["detailedState"],
                "away_name": game["teams"]["away"]["team"].get("name", "???"),
                "home_name": game["teams"]["home"]["team"].get("name", "???"),
                "away_id": game["teams"]["away"]["team"]["id"],
                "home_id": game["teams"]["home"]["team"]["id"],
                "doubleheader": game["doubleHeader"],
                "game_num": game["gameNumber"],
                "home_probable_pitcher": game["teams"]["home"].get("probablePitcher", {}).get("fullName", ""),
                "away_probable_pitcher": game["teams"]["away"].get("probablePitcher", {}).get("fullName", ""),
                "home_pitcher_note": game["teams"]["home"].get("probablePitcher", {}).get("note", ""),
                "away_pitcher_note": game["teams"]["away"].get("probablePitcher", {}).get("note", ""),
                "away_score": game["teams"]["away"].get("score", "0"),
                "home_score": game["teams"]["home"].get("score", "0"),
                "current_inning": game.get("linescore", {}).get("currentInning", ""),
                "inning_state": game.get("linescore", {}).get("inningState", ""),
                "venue_id": game.get("venue", {}).get("id"),
                "venue_name": game.get("venue", {}).get("name"),
                "national_broadcasts": list({
                    b["name"]
                    for b in game.get("broadcasts", [])
                    if b.get("isNational", False)
                }),
                "series_status": game.get("seriesStatus", {}).get("result"),
            }
            if game["content"].get("media", {}).get("freeGame", False):
                info["national_broadcasts"].append("MLB.tv Free Game")

            if info["status"] in ("Final", "Game Over"):
                if game.get("isTie"):
                    info.update({"winning_team": "Tie", "losing_team": "Tie"})
                else:
                    away_won = game["teams"]["away"].get("isWinner", False)
                    info.update({
                        "winning_team": game["teams"]["away"]["team"].get("name", "???") if away_won else game["teams"]["home"]["team"].get("name", "???"),
                        "losing_team": game["teams"]["home"]["team"].get("name", "???") if away_won else game["teams"]["away"]["team"].get("name", "???"),
                        "winning_pitcher": game.get("decisions", {}).get("winner", {}).get("fullName", ""),
                        "losing_pitcher": game.get("decisions", {}).get("loser", {}).get("fullName", ""),
                        "save_pitcher": game.get("decisions", {}).get("save", {}).get("fullName"),
                    })
                info["summary"] = (
                    f"{date_entry['date']} - "
                    f"{game['teams']['away']['team'].get('name', '???')} "
                    f"({game['teams']['away'].get('score', '')}) @ "
                    f"{game['teams']['home']['team'].get('name', '???')} "
                    f"({game['teams']['home'].get('score', '')}) "
                    f"({game['status']['detailedState']})"
                )
            elif info["status"] == "In Progress":
                ls = game.get("linescore", {})
                info["summary"] = (
                    f"{date_entry['date']} - "
                    f"{game['teams']['away']['team']['name']} ({game['teams']['away'].get('score', '0')}) @ "
                    f"{game['teams']['home']['team']['name']} ({game['teams']['home'].get('score', '0')}) "
                    f"({ls.get('inningState', '')} of the {ls.get('currentInningOrdinal', '')})"
                )
            else:
                info["summary"] = (
                    f"{date_entry['date']} - "
                    f"{game['teams']['away']['team']['name']} @ "
                    f"{game['teams']['home']['team']['name']} "
                    f"({game['status']['detailedState']})"
                )

            games.append(info)

    return games


def boxscore_data(gamePk: int | str, timecode: str | None = None) -> dict[str, Any]:
    """Return a dict of structured boxscore data for a game.

    Keys: ``gameId``, ``teamInfo``, ``playerInfo``, ``away``, ``home``,
    ``awayBatters``, ``homeBatters``, ``awayBattingTotals``,
    ``homeBattingTotals``, ``awayBattingNotes``, ``homeBattingNotes``,
    ``awayPitchers``, ``homePitchers``, ``awayPitchingTotals``,
    ``homePitchingTotals``, ``gameBoxInfo``.
    """
    params: dict[str, Any] = {
        "gamePk": gamePk,
        "fields": (
            "gameData,game,teams,teamName,shortName,teamStats,batting,atBats,runs,hits,"
            "doubles,triples,homeRuns,rbi,stolenBases,strikeOuts,baseOnBalls,leftOnBase,"
            "pitching,inningsPitched,earnedRuns,homeRuns,players,boxscoreName,liveData,"
            "boxscore,teams,players,id,fullName,allPositions,abbreviation,seasonStats,"
            "batting,avg,ops,obp,slg,era,pitchesThrown,numberOfPitches,strikes,"
            "battingOrder,info,title,fieldList,note,label,value,wins,losses,holds,blownSaves"
        ),
    }
    if timecode:
        params["timecode"] = timecode

    r = get("game", params)
    box: dict[str, Any] = {
        "gameId": r["gameData"]["game"]["id"],
        "teamInfo": r["gameData"]["teams"],
        "playerInfo": r["gameData"]["players"],
        "away": r["liveData"]["boxscore"]["teams"]["away"],
        "home": r["liveData"]["boxscore"]["teams"]["home"],
    }

    sides = ["away", "home"]

    # --- Batters ---
    batter_header_template: dict[str, Any] = {
        "namefield": "", "ab": "AB", "r": "R", "h": "H",
        "doubles": "2B", "triples": "3B", "hr": "HR", "rbi": "RBI",
        "sb": "SB", "bb": "BB", "k": "K", "lob": "LOB",
        "avg": "AVG", "ops": "OPS", "obp": "OBP", "slg": "SLG",
        "personId": 0, "substitution": False, "note": "",
        "name": "", "position": "", "battingOrder": "",
    }
    away_batters: list[dict] = [copy.deepcopy({**batter_header_template, "namefield": box["teamInfo"]["away"]["teamName"] + " Batters", "name": box["teamInfo"]["away"]["teamName"] + " Batters"})]
    home_batters: list[dict] = [copy.deepcopy({**batter_header_template, "namefield": box["teamInfo"]["home"]["teamName"] + " Batters", "name": box["teamInfo"]["home"]["teamName"] + " Batters"})]
    batters_list = [away_batters, home_batters]

    for i, side in enumerate(sides):
        for batter_id_int in [
            x for x in box[side]["batters"]
            if box[side]["players"].get("ID" + str(x), {}).get("battingOrder")
        ]:
            bid = str(batter_id_int)
            pid_key = "ID" + bid
            player = box[side]["players"][pid_key]
            if not player.get("stats", {}).get("batting"):
                continue
            order_str = str(player["battingOrder"])
            nf = (order_str[0] if order_str[-1] == "0" else "   ")
            nf += " " + player["stats"]["batting"].get("note", "")
            nf += box["playerInfo"][pid_key]["boxscoreName"] + "  " + player["position"]["abbreviation"]
            s = player["stats"]["batting"]
            ss = player["seasonStats"]["batting"]
            batters_list[i].append({
                "namefield": nf,
                "ab": str(s["atBats"]), "r": str(s["runs"]), "h": str(s["hits"]),
                "doubles": str(s["doubles"]), "triples": str(s["triples"]),
                "hr": str(s["homeRuns"]), "rbi": str(s["rbi"]),
                "sb": str(s["stolenBases"]), "bb": str(s["baseOnBalls"]),
                "k": str(s["strikeOuts"]), "lob": str(s["leftOnBase"]),
                "avg": str(ss["avg"]), "ops": str(ss["ops"]),
                "obp": str(ss["obp"]), "slg": str(ss["slg"]),
                "personId": batter_id_int, "battingOrder": order_str,
                "substitution": order_str[-1] != "0",
                "note": s.get("note", ""),
                "name": box["playerInfo"][pid_key]["boxscoreName"],
                "position": player["position"]["abbreviation"],
            })

    box["awayBatters"] = away_batters
    box["homeBatters"] = home_batters

    for key, side in zip(["awayBattingTotals", "homeBattingTotals"], sides):
        ts = box[side]["teamStats"]["batting"]
        box[key] = {
            "namefield": "Totals", "name": "Totals", "position": "", "note": "",
            "ab": str(ts["atBats"]), "r": str(ts["runs"]), "h": str(ts["hits"]),
            "hr": str(ts["homeRuns"]), "rbi": str(ts["rbi"]),
            "bb": str(ts["baseOnBalls"]), "k": str(ts["strikeOuts"]),
            "lob": str(ts["leftOnBase"]), "avg": "", "ops": "", "obp": "", "slg": "",
            "substitution": False, "battingOrder": "", "personId": 0,
        }

    for key, side in zip(["awayBattingNotes", "homeBattingNotes"], sides):
        box[key] = {i: n["label"] + "-" + n["value"] for i, n in enumerate(box[side]["note"])}

    # --- Pitchers ---
    pitcher_header_template: dict[str, Any] = {
        "namefield": "", "ip": "IP", "h": "H", "r": "R", "er": "ER",
        "bb": "BB", "k": "K", "hr": "HR", "era": "ERA", "p": "P", "s": "S",
        "name": "", "personId": 0, "note": "",
    }
    away_pitchers: list[dict] = [copy.deepcopy({**pitcher_header_template, "namefield": box["teamInfo"]["away"]["teamName"] + " Pitchers", "name": box["teamInfo"]["away"]["teamName"] + " Pitchers"})]
    home_pitchers: list[dict] = [copy.deepcopy({**pitcher_header_template, "namefield": box["teamInfo"]["home"]["teamName"] + " Pitchers", "name": box["teamInfo"]["home"]["teamName"] + " Pitchers"})]
    pitchers_list = [away_pitchers, home_pitchers]

    for i, side in enumerate(sides):
        for pitcher_id_int in box[side]["pitchers"]:
            pid = str(pitcher_id_int)
            pid_key = "ID" + pid
            player = box[side]["players"].get(pid_key)
            if not player or not player.get("stats", {}).get("pitching"):
                continue
            s = player["stats"]["pitching"]
            ss = player["seasonStats"]["pitching"]
            nf = box["playerInfo"][pid_key]["boxscoreName"]
            if s.get("note"):
                nf += "  " + s["note"]
            pitchers_list[i].append({
                "namefield": nf,
                "ip": str(s["inningsPitched"]), "h": str(s["hits"]),
                "r": str(s["runs"]), "er": str(s["earnedRuns"]),
                "bb": str(s["baseOnBalls"]), "k": str(s["strikeOuts"]),
                "hr": str(s["homeRuns"]),
                "p": str(s.get("pitchesThrown", s.get("numberOfPitches", 0))),
                "s": str(s["strikes"]), "era": str(ss["era"]),
                "name": box["playerInfo"][pid_key]["boxscoreName"],
                "personId": pitcher_id_int, "note": s.get("note", ""),
            })

    box["awayPitchers"] = away_pitchers
    box["homePitchers"] = home_pitchers

    for key, side in zip(["awayPitchingTotals", "homePitchingTotals"], sides):
        ts = box[side]["teamStats"]["pitching"]
        box[key] = {
            "namefield": "Totals", "name": "Totals",
            "ip": str(ts["inningsPitched"]), "h": str(ts["hits"]),
            "r": str(ts["runs"]), "er": str(ts["earnedRuns"]),
            "bb": str(ts["baseOnBalls"]), "k": str(ts["strikeOuts"]),
            "hr": str(ts["homeRuns"]), "p": "", "s": "", "era": "",
            "personId": 0, "note": "",
        }

    box["gameBoxInfo"] = r["liveData"]["boxscore"].get("info", [])
    return box


def boxscore(
    gamePk: int | str,
    battingBox: bool = True,
    battingInfo: bool = True,
    fieldingInfo: bool = True,
    pitchingBox: bool = True,
    gameInfo: bool = True,
    timecode: str | None = None,
) -> str:
    """Return a formatted text box score for a game."""
    bd = boxscore_data(gamePk, timecode)
    row_len = 79
    full_len = row_len * 2 + 3
    out = ""

    def _pad_lists(a: list, b: list, blank: dict) -> None:
        while len(a) > len(b):
            b.append(blank)
        while len(a) < len(b):
            a.append(blank)

    blank_batter = {k: "" for k in ["namefield", "ab", "r", "h", "rbi", "bb", "k", "lob", "avg", "ops"]}
    if battingBox:
        ab = bd["awayBatters"]
        hb = bd["homeBatters"]
        _pad_lists(ab, hb, blank_batter)
        ab.append(bd["awayBattingTotals"])
        hb.append(bd["homeBattingTotals"])
        for i in range(len(ab)):
            if i == 0 or i == len(ab) - 1:
                out += "-" * row_len + " | " + "-" * row_len + "\n"
            out += "{namefield:<40} {ab:^3} {r:^3} {h:^3} {rbi:^3} {bb:^3} {k:^3} {lob:^3} {avg:^4} {ops:^5} | ".format(**ab[i])
            out += "{namefield:<40} {ab:^3} {r:^3} {h:^3} {rbi:^3} {bb:^3} {k:^3} {lob:^3} {avg:^4} {ops:^5}\n".format(**hb[i])
            if i == 0 or i == len(ab) - 1:
                out += "-" * row_len + " | " + "-" * row_len + "\n"

        abn = bd["awayBattingNotes"]
        hbn = bd["homeBattingNotes"]
        while len(abn) > len(hbn):
            hbn[len(hbn)] = ""
        while len(abn) < len(hbn):
            abn[len(abn)] = ""
        for i in range(len(abn)):
            out += f"{abn[i]:<79} | {hbn[i]:<79}\n"
        out += " " * row_len + " | " + " " * row_len + "\n"

    for info_type in ["BATTING", "FIELDING"]:
        if not ((info_type == "BATTING" and battingInfo) or (info_type == "FIELDING" and fieldingInfo)):
            continue
        away_info: dict[int, str] = {}
        home_info: dict[int, str] = {}
        for box_info, side in [(away_info, "away"), (home_info, "home")]:
            for section in (x for x in bd[side]["info"] if x.get("title") == info_type):
                box_info[len(box_info)] = section["title"]
                for x in section["fieldList"]:
                    text = x["label"] + ": " + x.get("value", "")
                    if len(text) > row_len:
                        words = iter(text.split())
                        line = ""
                        for word in words:
                            if len(line) + 1 + len(word) <= row_len:
                                line = word if not line else line + " " + word
                            else:
                                box_info[len(box_info)] = line
                                line = "    " + word
                        if line:
                            box_info[len(box_info)] = line
                    else:
                        box_info[len(box_info)] = text
        if info_type == "BATTING":
            if away_info:
                away_info[len(away_info)] = " "
            if home_info:
                home_info[len(home_info)] = " "

        if away_info:
            while len(away_info) > len(home_info):
                home_info[len(home_info)] = ""
            while len(away_info) < len(home_info):
                away_info[len(away_info)] = ""
            for i in range(len(away_info)):
                out += f"{away_info[i]:<{row_len}} | {home_info[i]:<{row_len}}\n"
                if i == len(away_info) - 1:
                    out += "-" * row_len + " | " + "-" * row_len + "\n"

    if pitchingBox:
        blank_pitcher = {k: "" for k in ["namefield", "ip", "h", "r", "er", "bb", "k", "hr", "era"]}
        ap = bd["awayPitchers"]
        hp = bd["homePitchers"]
        _pad_lists(ap, hp, blank_pitcher)
        ap.append(bd["awayPitchingTotals"])
        hp.append(bd["homePitchingTotals"])
        for i in range(len(ap)):
            if i == 0 or i == len(ap) - 1:
                out += "-" * row_len + " | " + "-" * row_len + "\n"
            out += "{namefield:<43} {ip:^4} {h:^3} {r:^3} {er:^3} {bb:^3} {k:^3} {hr:^3} {era:^6} | ".format(**ap[i])
            out += "{namefield:<43} {ip:^4} {h:^3} {r:^3} {er:^3} {bb:^3} {k:^3} {hr:^3} {era:^6}\n".format(**hp[i])
            if i == 0 or i == len(ap) - 1:
                out += "-" * row_len + " | " + "-" * row_len + "\n"

    if gameInfo:
        game_info: dict[int, str] = {}
        for x in bd["gameBoxInfo"]:
            text = x["label"] + (": " if x.get("value") else "") + x.get("value", "")
            if len(text) > full_len:
                words = iter(text.split())
                line = ""
                for word in words:
                    if len(line) + 1 + len(word) <= full_len:
                        line = word if not line else line + " " + word
                    else:
                        game_info[len(game_info)] = line
                        line = "    " + word
                if line:
                    game_info[len(game_info)] = line
            else:
                game_info[len(game_info)] = text
        for i in range(len(game_info)):
            out += f"{game_info[i]:<{full_len}}\n"
            if i == len(game_info) - 1:
                out += "-" * full_len + "\n"

    return out


def linescore(gamePk: int | str, timecode: str | None = None) -> str:
    """Return a formatted text line score for a game."""
    params: dict[str, Any] = {
        "gamePk": gamePk,
        "fields": "gameData,teams,teamName,shortName,status,abstractGameState,liveData,linescore,innings,num,home,away,runs,hits,errors",
    }
    if timecode:
        params["timecode"] = timecode

    r = get("game", params)
    header_name = r["gameData"]["status"]["abstractGameState"]
    away_name = r["gameData"]["teams"]["away"]["teamName"]
    home_name = r["gameData"]["teams"]["home"]["teamName"]

    header_row: list[str] = []
    away: list[str] = []
    home: list[str] = []

    for x in r["liveData"]["linescore"]["innings"]:
        header_row.append(str(x.get("num", "")))
        away.append(str(x.get("away", {}).get("runs", 0)))
        home.append(str(x.get("home", {}).get("runs", 0)))

    for i in range(len(r["liveData"]["linescore"]["innings"]) + 1, 10):
        header_row.append(str(i))
        away.append(" ")
        home.append(" ")

    header_row.extend(["R", "H", "E"])
    away_totals = r["liveData"]["linescore"].get("teams", {}).get("away", {})
    home_totals = r["liveData"]["linescore"].get("teams", {}).get("home", {})
    away.extend([str(away_totals.get("runs", 0)), str(away_totals.get("hits", 0)), str(away_totals.get("errors", 0))])
    home.extend([str(home_totals.get("runs", 0)), str(home_totals.get("hits", 0)), str(home_totals.get("errors", 0))])

    max_name_len = len(max([header_name, away_name, home_name], key=len)) + 1
    lines = []
    for label, row in [(header_name, header_row), (away_name, away), (home_name, home)]:
        line = f"{label:<{max_name_len}}"
        line += ("{:^2}" * (len(row) - 3)).format(*row[:-3])
        line += ("{:^4}" * 3).format(*row[-3:])
        lines.append(line)

    return "\n".join(lines)


def last_game(teamId: int | str) -> int | None:
    """Return the gamePk of the given team's most recent completed game."""
    r = get("team", {
        "teamId": teamId,
        "hydrate": "previousSchedule",
        "fields": "teams,team,id,previousGameSchedule,dates,date,games,gamePk,gameDate,status,abstractGameCode",
    })
    games = [
        g for d in r["teams"][0]["previousGameSchedule"]["dates"]
        for g in d["games"] if g["status"]["abstractGameCode"] == "F"
    ]
    return games[-1]["gamePk"] if games else None


def next_game(teamId: int | str) -> int | None:
    """Return the gamePk of the given team's next scheduled game."""
    r = get("team", {
        "teamId": teamId,
        "hydrate": "nextSchedule",
        "fields": "teams,team,id,nextGameSchedule,dates,date,games,gamePk,gameDate,status,abstractGameCode",
    })
    games = [
        g for d in r["teams"][0]["nextGameSchedule"]["dates"]
        for g in d["games"] if g["status"]["abstractGameCode"] == "P"
    ]
    return games[0]["gamePk"] if games else None


def game_scoring_play_data(gamePk: int | str) -> dict[str, Any]:
    """Return scoring play data for a game.

    Returns a dict with keys ``home``, ``away``, and ``plays``
    (sorted list of scoring play dicts).
    """
    r = get("game", {
        "gamePk": gamePk,
        "fields": (
            "gamePk,link,gameData,game,pk,teams,away,id,name,teamCode,fileCode,"
            "abbreviation,teamName,locationName,shortName,home,liveData,plays,"
            "allPlays,scoringPlays,atBatIndex,result,description,awayScore,homeScore,"
            "about,halfInning,inning,endTime"
        ),
    })
    scoring_indexes = r["liveData"]["plays"].get("scoringPlays", [])
    if not scoring_indexes:
        return {"home": r["gameData"]["teams"]["home"], "away": r["gameData"]["teams"]["away"], "plays": []}

    by_time: dict[str, Any] = {}
    for idx in scoring_indexes:
        play = next((p for p in r["liveData"]["plays"]["allPlays"] if p.get("atBatIndex") == idx), None)
        if play:
            by_time[play["about"]["endTime"]] = play

    return {
        "home": r["gameData"]["teams"]["home"],
        "away": r["gameData"]["teams"]["away"],
        "plays": [by_time[k] for k in sorted(by_time)],
    }


def game_scoring_plays(gamePk: int | str) -> str:
    """Return a text-formatted list of scoring plays for a game."""
    data = game_scoring_play_data(gamePk)
    lines = []
    for play in data["plays"]:
        lines.append(
            "{}\n{} {} - {}: {}, {}: {}".format(
                play["result"]["description"],
                play["about"]["halfInning"][:1].upper() + play["about"]["halfInning"][1:],
                play["about"]["inning"],
                data["away"]["name"], play["result"]["awayScore"],
                data["home"]["name"], play["result"]["homeScore"],
            )
        )
    return "\n\n".join(lines)


def game_highlight_data(gamePk: int | str) -> list[dict[str, Any]]:
    """Return a sorted list of highlight clip dicts for a game."""
    r = get("schedule", {
        "sportId": 1,
        "gamePk": gamePk,
        "hydrate": "game(content(highlights(highlights)))",
        "fields": "dates,date,games,gamePk,content,highlights,items,headline,type,value,title,description,duration,playbacks,name,url",
    })
    game_highlights = (
        r.get("dates", [{}])[0].get("games", [{}])[0]
        .get("content", {}).get("highlights", {}).get("highlights", {})
    )
    if not game_highlights or not game_highlights.get("items"):
        return []

    by_date: dict[str, Any] = {
        v["date"]: v
        for v in game_highlights["items"]
        if isinstance(v, dict) and v.get("type") == "video"
    }
    return [by_date[k] for k in sorted(by_date)]


def game_highlights(gamePk: int | str) -> str:
    """Return formatted text highlight links for a game."""
    clips = game_highlight_data(gamePk)
    lines = []
    for clip in clips:
        url = next(
            (s["url"] for s in clip["playbacks"] if s["name"] == "mp4Avc"),
            next((s["url"] for s in clip["playbacks"] if s["name"] == "FLASH_2500K_1280X720"), "Link not found"),
        )
        lines.append(f"{clip.get('title', clip.get('headline', ''))} ({clip['duration']})\n{clip.get('description', '')}\n{url}")
    return "\n\n".join(lines)


def game_pace_data(season: int = datetime.now().year, sportId: int = 1) -> dict[str, Any]:
    """Return game pace data for a season (back to 1999)."""
    r = get("gamePace", {"season": season, "sportId": sportId})
    if not r.get("sports"):
        raise ValueError(f"No game pace data for the {season} season (data begins 1999).")
    return r


def game_pace(season: int = datetime.now().year, sportId: int = 1) -> str:
    """Return formatted text game pace stats for a season."""
    r = game_pace_data(season, sportId)
    lines = [f"{season} Game Pace Stats"]
    for s in r["sports"]:
        for k, v in s.items():
            if k in ("season", "sport"):
                continue
            if k == "prPortalCalculatedFields":
                for xk, xv in v.items():
                    lines.append(f"{xk}: {xv}")
            else:
                lines.append(f"{k}: {v}")
    return "\n".join(lines)


def player_stat_data(
    personId: int | str,
    group: str = "[hitting,pitching,fielding]",
    type: str = "season",
    sportId: int = 1,
    season: int | str | None = None,
) -> dict[str, Any]:
    """Return stat data for a player.

    Returns a dict with player bio fields and a ``stats`` list of
    ``{type, group, season, stats}`` dicts.
    """
    if season is not None and "season" not in type:
        raise ValueError("The 'season' parameter is only valid when using a 'season' stat type.")

    hydrate = f"stats(group={group},type={type}" + (f",season={season}" if season else "") + f",sportId={sportId}),currentTeam"
    r = get("person", {"personId": personId, "hydrate": hydrate})
    p = r["people"][0]

    player: dict[str, Any] = {
        "id": p["id"],
        "first_name": p["useName"],
        "last_name": p["lastName"],
        "active": p["active"],
        "current_team": p["currentTeam"]["name"],
        "position": p["primaryPosition"]["abbreviation"],
        "nickname": p.get("nickName"),
        "last_played": p.get("lastPlayedDate"),
        "mlb_debut": p.get("mlbDebutDate"),
        "bat_side": p["batSide"]["description"],
        "pitch_hand": p["pitchHand"]["description"],
        "stats": [
            {
                "type": s["type"]["displayName"],
                "group": s["group"]["displayName"],
                "season": s["splits"][i].get("season"),
                "stats": s["splits"][i]["stat"],
            }
            for s in p.get("stats", [])
            for i in range(len(s["splits"]))
        ],
    }
    return player


def player_stats(
    personId: int | str,
    group: str = "[hitting,pitching,fielding]",
    type: str = "season",
    season: int | str | None = None,
) -> str:
    """Return formatted text stats for a player."""
    p = player_stat_data(personId, group, type, season=season)
    lines = [p["first_name"]]
    if p["nickname"]:
        lines[-1] += f' "{p["nickname"]}"'
    lines[-1] += f" {p['last_name']}, {p['position']} ({str(p['mlb_debut']):.4}-"
    if not p["active"]:
        lines[-1] += f"{str(p['last_played']):.4}"
    lines[-1] += ")"
    lines.append("")
    for x in p["stats"]:
        header = x["type"][:1].upper() + x["type"][1:] + " " + x["group"][:1].upper() + x["group"][1:]
        if x["stats"].get("position"):
            header += f" ({x['stats']['position']['abbreviation']})"
        lines.append(header)
        for k, v in x["stats"].items():
            if k != "position":
                lines.append(f"{k}: {v}")
        lines.append("")
    return "\n".join(lines)


def latest_season(sportId: int = 1) -> dict[str, Any]:
    """Return the current or next upcoming season dict for a sport."""
    all_seasons = get("season", {"seasonId": "all", "sportId": sportId})
    today = datetime.today().strftime("%Y-%m-%d")
    return next(
        (s for s in all_seasons.get("seasons", []) if today < s.get("seasonEndDate", "")),
        all_seasons["seasons"][-1],
    )


def lookup_player(
    lookup_value: str,
    gameType: str | None = None,
    season: int | str | None = None,
    sportId: int = 1,
) -> list[dict[str, Any]]:
    """Return player dicts matching a name (first, last, or full)."""
    params: dict[str, Any] = {
        "sportId": sportId,
        "fields": "people,id,fullName,firstName,lastName,primaryNumber,currentTeam,id,primaryPosition,code,abbreviation,useName,boxscoreName,nickName,mlbDebutDate,nameFirstLast,firstLastName,lastFirstName,lastInitName,initLastName,fullFMLName,fullLFMName,nameSlug",
    }
    if gameType:
        params["gameType"] = gameType
    if not season:
        season = latest_season(sportId=sportId).get("seasonId", datetime.now().year)
    params["season"] = season

    r = get("sports_players", params)
    tokens = str(lookup_value).lower().split()
    return [
        player for player in r["people"]
        if all(
            any(token in str(v).lower() for v in player.values())
            for token in tokens
        )
    ]


def lookup_team(
    lookup_value: str,
    activeStatus: str = "Y",
    season: int | str | None = None,
    sportIds: int | str = 1,
) -> list[dict[str, Any]]:
    """Return team dicts matching a name, city, abbreviation, or file code."""
    params: dict[str, Any] = {
        "activeStatus": activeStatus,
        "sportIds": sportIds,
        "fields": "teams,id,name,teamCode,fileCode,teamName,locationName,shortName",
    }
    if not season:
        season = latest_season(sportId=str(sportIds).split(",")[0]).get("seasonId", datetime.now().year)
    params["season"] = season

    r = get("teams", params)
    return [t for t in r["teams"] if any(str(lookup_value).lower() in str(v).lower() for v in t.values())]


def team_leader_data(
    teamId: int | str,
    leaderCategories: str,
    season: int = datetime.now().year,
    leaderGameTypes: str = "R",
    limit: int = 10,
) -> list[list]:
    """Return [[rank, name, value], ...] for team stat leaders."""
    r = get("team_leaders", {
        "teamId": teamId,
        "leaderCategories": leaderCategories,
        "season": season,
        "leaderGameTypes": leaderGameTypes,
        "limit": limit,
        "fields": "teamLeaders,leaders,rank,value,person,fullName",
    })
    return [[p["rank"], p["person"]["fullName"], p["value"]] for p in r["teamLeaders"][0]["leaders"]]


def team_leaders(
    teamId: int | str,
    leaderCategories: str,
    season: int = datetime.now().year,
    leaderGameTypes: str = "R",
    limit: int = 10,
) -> str:
    """Return formatted text team stat leaders."""
    rows = team_leader_data(teamId, leaderCategories, season, leaderGameTypes, limit)
    lines = ["{:<4} {:<20} {:<5}".format("Rank", "Name", "Value")]
    lines += ["{:^4} {:<20} {:^5}".format(*row) for row in rows]
    return "\n".join(lines)


def league_leader_data(
    leaderCategories: str,
    season: int | str | None = None,
    limit: int = 10,
    statGroup: str | None = None,
    leagueId: int | str | None = None,
    gameTypes: str | None = None,
    playerPool: str | None = None,
    sportId: int = 1,
    statType: str | None = None,
) -> list[list]:
    """Return [[rank, name, team, value], ...] for league stat leaders."""
    params: dict[str, Any] = {"leaderCategories": leaderCategories, "sportId": sportId, "limit": limit}
    if season:
        params["season"] = season
    if statType:
        params["statType"] = statType
    if not season and not statType:
        params["season"] = datetime.now().year
    if statGroup:
        params["statGroup"] = "hitting" if statGroup == "batting" else statGroup
    if gameTypes:
        params["leaderGameTypes"] = gameTypes
    if leagueId:
        params["leagueId"] = leagueId
    if playerPool:
        params["playerPool"] = playerPool
    params["fields"] = "leagueLeaders,leaders,rank,value,team,name,league,name,person,fullName"

    r = get("stats_leaders", params)
    return [
        [p["rank"], p["person"]["fullName"], p["team"].get("name", ""), p["value"]]
        for p in r["leagueLeaders"][0]["leaders"]
    ]


def league_leaders(
    leaderCategories: str,
    season: int | str | None = None,
    limit: int = 10,
    statGroup: str | None = None,
    leagueId: int | str | None = None,
    gameTypes: str | None = None,
    playerPool: str | None = None,
    sportId: int = 1,
    statType: str | None = None,
) -> str:
    """Return formatted text league stat leaders."""
    rows = league_leader_data(leaderCategories, season, limit, statGroup, leagueId, gameTypes, playerPool, sportId, statType)
    lines = ["{:<4} {:<20} {:<23} {:<5}".format("Rank", "Name", "Team", "Value")]
    lines += ["{:^4} {:<20} {:<23} {:^5}".format(*row) for row in rows]
    return "\n".join(lines)


def standings_data(
    leagueId: str = "103,104",
    division: str = "all",
    include_wildcard: bool = True,
    season: int | str | None = None,
    standingsTypes: str | None = None,
    date: str | None = None,
) -> dict[int, dict[str, Any]]:
    """Return a dict of division standings keyed by division ID."""
    params: dict[str, Any] = {"leagueId": leagueId}
    if date:
        params["date"] = date
    if not season:
        season = date[-4:] if date else datetime.now().year
    params["season"] = season
    params["standingsTypes"] = standingsTypes or "regularSeason"
    params["hydrate"] = "team(division)"
    params["fields"] = "records,standingsType,teamRecords,team,name,division,id,nameShort,abbreviation,divisionRank,gamesBack,wildCardRank,wildCardGamesBack,wildCardEliminationNumber,divisionGamesBack,clinched,eliminationNumber,winningPercentage,type,wins,losses,leagueRank,sportRank"

    r = get("standings", params)
    divisions: dict[int, dict[str, Any]] = {}
    for record in r["records"]:
        for x in record["teamRecords"]:
            div_id = x["team"]["division"]["id"]
            div_str = x["team"]["division"]["abbreviation"].lower()
            if str(division).lower() not in ("all", div_str) and str(division) != str(div_id):
                continue
            if div_id not in divisions:
                divisions[div_id] = {"div_name": x["team"]["division"]["name"], "teams": []}
            divisions[div_id]["teams"].append({
                "name": x["team"]["name"],
                "div_rank": x["divisionRank"],
                "w": x["wins"], "l": x["losses"],
                "gb": x["gamesBack"],
                "wc_rank": x.get("wildCardRank", "-"),
                "wc_gb": x.get("wildCardGamesBack", "-"),
                "wc_elim_num": x.get("wildCardEliminationNumber", "-"),
                "elim_num": x.get("eliminationNumber", "-"),
                "team_id": x["team"]["id"],
                "league_rank": x.get("leagueRank", "-"),
                "sport_rank": x.get("sportRank", "-"),
            })
    return divisions


def standings(
    leagueId: str = "103,104",
    division: str = "all",
    include_wildcard: bool = True,
    season: int | str | None = None,
    standingsTypes: str | None = None,
    date: str | None = None,
) -> str:
    """Return formatted text standings for a league/division."""
    divisions = standings_data(leagueId, division, include_wildcard, season, standingsTypes, date)
    lines = []
    for div in divisions.values():
        lines.append(div["div_name"])
        if include_wildcard:
            lines.append("{:^4} {:<21} {:^3} {:^3} {:^4} {:^4} {:^7} {:^5} {:^4}".format("Rank", "Team", "W", "L", "GB", "(E#)", "WC Rank", "WC GB", "(E#)"))
            for t in div["teams"]:
                lines.append("{div_rank:^4} {name:<21} {w:^3} {l:^3} {gb:^4} {elim_num:^4} {wc_rank:^7} {wc_gb:^5} {wc_elim_num:^4}".format(**t))
        else:
            lines.append("{:^4} {:<21} {:^3} {:^3} {:^4} {:^4}".format("Rank", "Team", "W", "L", "GB", "(E#)"))
            for t in div["teams"]:
                lines.append("{div_rank:^4} {name:<21} {w:^3} {l:^3} {gb:^4} {elim_num:^4}".format(**t))
        lines.append("")
    return "\n".join(lines)


def roster(
    teamId: int | str,
    rosterType: str | None = None,
    season: int = datetime.now().year,
    date: str | None = None,
) -> str:
    """Return a formatted text roster for a team."""
    params: dict[str, Any] = {"teamId": teamId, "rosterType": rosterType or "active", "season": season}
    if date:
        params["date"] = date
    r = get("team_roster", params)
    lines = [
        f"#{x['jerseyNumber']:<3} {x['position']['abbreviation']:<3} {x['person']['fullName']}"
        for x in r["roster"]
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Player / People
# ---------------------------------------------------------------------------


def player(
    personId: int | str,
    hydrate: str | None = None,
) -> dict[str, Any]:
    """Return biographical data for a single player.

    Includes name, position, birthdate, debut date, bat side, pitch hand,
    and active status.  Pass ``hydrate`` to pull in additional nested data
    (e.g. ``"stats(group=hitting,type=season)"``).
    """
    params: dict[str, Any] = {"personId": personId}
    if hydrate:
        params["hydrate"] = hydrate
    r = get("person", params)
    return r["people"][0]


def players(
    personIds: list[int | str],
    hydrate: str | None = None,
) -> list[dict[str, Any]]:
    """Return biographical data for multiple players in one call.

    Args:
        personIds: List of MLB person IDs.
        hydrate: Optional hydration string (same as :func:`player`).
    """
    params: dict[str, Any] = {"personIds": ",".join(str(p) for p in personIds)}
    if hydrate:
        params["hydrate"] = hydrate
    r = get("people", params)
    return r.get("people", [])


def free_agents(
    leagueId: int | str | None = None,
    order: str | None = None,
    season: int | str | None = None,
) -> list[dict[str, Any]]:
    """Return the current free-agent list.

    Args:
        leagueId: Restrict to a specific league (103=AL, 104=NL).
        order: Sort order — ``"asc"`` or ``"desc"``.
        season: Season year; defaults to current.
    """
    params: dict[str, Any] = {}
    if leagueId:
        params["leagueId"] = leagueId
    if order:
        params["order"] = order
    if season:
        params["season"] = season
    r = get("people_freeAgents", params)
    return r.get("freeAgents", [])


def player_game_stats(
    personId: int | str,
    gamePk: int | str,
) -> list[dict[str, Any]]:
    """Return a player's stats for a specific game.

    Pass ``"current"`` as *gamePk* to get stats for the player's current
    (in-progress) game.
    """
    r = get("person_stats", {"personId": personId, "gamePk": gamePk})
    return r.get("stats", [])


def player_changes(updatedSince: str) -> list[dict[str, Any]]:
    """Return players whose records were updated after *updatedSince*.

    Args:
        updatedSince: ISO-8601 timestamp, e.g. ``"2026-05-01T00:00:00Z"``.
    """
    r = get("people_changes", {"updatedSince": updatedSince})
    return r.get("people", [])


# ---------------------------------------------------------------------------
# Team / Organization
# ---------------------------------------------------------------------------


def team_info(
    teamId: int | str,
    season: int | str | None = None,
    hydrate: str | None = None,
) -> dict[str, Any]:
    """Return details for a single team (name, venue, division, league, etc.)."""
    params: dict[str, Any] = {"teamId": teamId}
    if season:
        params["season"] = season
    if hydrate:
        params["hydrate"] = hydrate
    r = get("team", params)
    return r["teams"][0]


def teams(
    season: int | str | None = None,
    sportId: int = 1,
    activeStatus: str = "Y",
) -> list[dict[str, Any]]:
    """Return all teams for a sport and season.

    Args:
        season: Season year; defaults to current.
        sportId: 1=MLB, 11=AAA, 12=AA, etc.
        activeStatus: ``"Y"`` (active), ``"N"`` (historical), or ``"B"`` (both).
    """
    params: dict[str, Any] = {"sportId": sportId, "activeStatus": activeStatus}
    if season:
        params["season"] = season
    r = get("teams", params)
    return r.get("teams", [])


def team_coaches(
    teamId: int | str,
    season: int | str | None = None,
    date: str | None = None,
) -> list[dict[str, Any]]:
    """Return the coaching staff for a team.

    Each dict includes ``person`` (id, fullName), ``job``, ``jobId``,
    ``title``, and ``jerseyNumber``.
    """
    params: dict[str, Any] = {"teamId": teamId}
    if season:
        params["season"] = season
    if date:
        params["date"] = date
    r = get("team_coaches", params)
    return r.get("roster", r.get("coaches", []))


def team_affiliates(
    teamId: int | str,
    season: int | str | None = None,
) -> list[dict[str, Any]]:
    """Return the minor-league affiliates for a team."""
    params: dict[str, Any] = {"teamIds": teamId}
    if season:
        params["season"] = season
    r = get("teams_affiliates", params)
    return r.get("teams", [])


def team_alumni(
    teamId: int | str,
    season: int | str,
    group: str = "Y",
) -> list[dict[str, Any]]:
    """Return alumni (former players) for a team and season.

    Args:
        group: ``"Y"`` = position players and pitchers, ``"P"`` = pitchers only,
               ``"H"`` = hitters only.
    """
    r = get("team_alumni", {"teamId": teamId, "season": season, "group": group})
    return r.get("roster", [])


def team_personnel(
    teamId: int | str,
    date: str | None = None,
) -> list[dict[str, Any]]:
    """Return non-playing personnel (front office, scouts, etc.) for a team."""
    params: dict[str, Any] = {"teamId": teamId}
    if date:
        params["date"] = date
    r = get("team_personnel", params)
    return r.get("roster", [])


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------


def team_stats_data(
    teamId: int | str,
    season: int | str,
    group: str = "hitting",
    gameType: str = "R",
) -> list[dict[str, Any]]:
    """Return season stats for a team.

    Args:
        group: ``"hitting"``, ``"pitching"``, or ``"fielding"``.
        gameType: ``"R"``=regular season, ``"P"``=postseason, ``"S"``=spring.
    """
    r = get("team_stats", {
        "teamId": teamId,
        "season": season,
        "group": group,
        "gameType": gameType,
        "stats": "season",
    })
    return r.get("stats", [])


def hitting_streaks(
    season: int | str,
    sportId: int = 1,
    streakType: str = "hittingStreakOverall",
    streakSpan: str = "currentStreakInSeason",
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Return active or notable hitting streaks.

    Args:
        streakType: One of ``hittingStreakOverall``, ``hittingStreakHome``,
            ``hittingStreakAway``, ``onBaseOverall``, ``onBaseHome``,
            ``onBaseAway``.
        streakSpan: One of ``career``, ``season``, ``currentStreak``,
            ``currentStreakInSeason``, ``notable``, ``notableInSeason``.
        limit: Max results to return.
    """
    r = get("stats_streaks", {
        "streakType": streakType,
        "streakSpan": streakSpan,
        "season": season,
        "sportId": sportId,
        "limit": limit,
    })
    return r.get("streaks", [])


def transactions(
    startDate: str,
    endDate: str | None = None,
    teamId: int | str | None = None,
    playerId: int | str | None = None,
    sportId: int = 1,
) -> list[dict[str, Any]]:
    """Return player transactions (signings, trades, DFAs, IL moves, etc.).

    The API requires at least one of: a date range (``startDate`` +
    ``endDate``), ``teamId``, or ``playerId``.  When only ``startDate`` is
    provided it is used as a single-day filter.

    Each returned dict includes ``id``, ``typeCode``, ``typeDesc``, ``date``,
    ``effectiveDate``, and (when applicable) ``person`` and ``teams`` keys.

    Args:
        startDate: Start of date range (``YYYY-MM-DD``).
        endDate: End of date range; if omitted, ``startDate`` is used as
            a single-day query.
        teamId: Filter to a specific team's transactions.
        playerId: Filter to a specific player's transactions.
        sportId: Sport (default 1 = MLB).
    """
    params: dict[str, Any] = {"sportId": sportId}
    if teamId:
        params["teamId"] = teamId
    if playerId:
        params["playerId"] = playerId
    if endDate:
        params["startDate"] = startDate
        params["endDate"] = endDate
    else:
        params["date"] = startDate
    r = get("transactions", params)
    return r.get("transactions", [])


# ---------------------------------------------------------------------------
# Game data
# ---------------------------------------------------------------------------


def play_by_play(
    gamePk: int | str,
    timecode: str | None = None,
) -> dict[str, Any]:
    """Return the full play-by-play data for a game.

    The response contains ``allPlays``, ``currentPlay``, and
    ``scoringPlays`` keys.  Each play in ``allPlays`` may include a
    ``reviewDetails`` field at the play level (manager challenges on field
    plays) and within individual ``playEvents`` (pitch-level challenges).
    """
    params: dict[str, Any] = {"gamePk": gamePk}
    if timecode:
        params["timecode"] = timecode
    return get("game_playByPlay", params)


def linescore_data(
    gamePk: int | str,
    timecode: str | None = None,
) -> dict[str, Any]:
    """Return structured linescore data for a game.

    Returns the raw ``linescore`` dict (innings, totals, outs, etc.).
    For a human-readable text table use :func:`linescore` instead.
    """
    params: dict[str, Any] = {"gamePk": gamePk}
    if timecode:
        params["timecode"] = timecode
    r = get("game_linescore", params)
    return r.get("linescore", r)


def win_probability(
    gamePk: int | str,
    timecode: str | None = None,
) -> list[dict[str, Any]]:
    """Return the win probability series for a game.

    Each dict in the list corresponds to a play and includes
    ``homeTeamWinProbability``, ``awayTeamWinProbability``, and
    ``homeTeamWinProbabilityAdded``.

    For just the current win probability, prefer :func:`context_metrics`.
    """
    params: dict[str, Any] = {"gamePk": gamePk}
    if timecode:
        params["timecode"] = timecode
    r = get("game_winProbability", params)
    return r.get("winProbability", r if isinstance(r, list) else [])


def context_metrics(
    gamePk: int | str,
    timecode: str | None = None,
) -> dict[str, Any]:
    """Return current-state context metrics for a game.

    Includes live win probability, leverage index, and base-out state.
    Lighter-weight than :func:`win_probability` (returns only current state,
    not the full series).
    """
    params: dict[str, Any] = {"gamePk": gamePk}
    if timecode:
        params["timecode"] = timecode
    return get("game_contextMetrics", params)




def field_challenges(gamePk: int | str) -> list[dict[str, Any]]:
    """Return all field (play-level) manager challenges for a game.

    Parses ``reviewDetails`` from plays in the live feed.  Each dict includes
    the at-bat result, a human-readable ``description`` of the challenge
    outcome, and whether the call was overturned.
    """
    r = get("game", {"gamePk": gamePk})
    all_plays = r.get("liveData", {}).get("plays", {}).get("allPlays", [])
    results = []
    for play in all_plays:
        rd = play.get("reviewDetails")
        if not rd:
            continue
        about = play.get("about", {})
        matchup = play.get("matchup", {})
        result = play.get("result", {})
        results.append({
            "atBatIndex": play.get("atBatIndex"),
            "inning": about.get("inning"),
            "halfInning": about.get("halfInning"),
            "startTime": about.get("startTime"),
            "endTime": about.get("endTime"),
            "batter": matchup.get("batter"),
            "pitcher": matchup.get("pitcher"),
            "event": result.get("event"),
            "description": result.get("description"),
            "awayScore": result.get("awayScore"),
            "homeScore": result.get("homeScore"),
            "isOverturned": rd.get("isOverturned"),
            "inProgress": rd.get("inProgress"),
            "reviewType": rd.get("reviewType"),
            "challengeTeamId": rd.get("challengeTeamId"),
            "challenger": rd.get("player"),
        })
    return results


def abs_challenges(gamePk: int | str) -> list[dict[str, Any]]:
    """Return all ABS (ball/strike) pitch challenges for a game.

    Parses ``reviewDetails`` from pitch events in the live feed.  Each dict
    includes the original call, pitch location (``pX``/``pZ``), strike zone,
    the challenging player, and whether the call was overturned.
    """
    r = get("game", {"gamePk": gamePk})
    all_plays = r.get("liveData", {}).get("plays", {}).get("allPlays", [])
    results = []
    for play in all_plays:
        about = play.get("about", {})
        matchup = play.get("matchup", {})
        for event in play.get("playEvents", []):
            rd = event.get("reviewDetails")
            if not rd or not event.get("isPitch"):
                continue
            details = event.get("details", {})
            pitch_data = event.get("pitchData", {})
            coords = pitch_data.get("coordinates", {})
            results.append({
                "atBatIndex": play.get("atBatIndex"),
                "pitchNumber": event.get("pitchNumber"),
                "playId": event.get("playId"),
                "inning": about.get("inning"),
                "halfInning": about.get("halfInning"),
                "batter": matchup.get("batter"),
                "pitcher": matchup.get("pitcher"),
                "call": details.get("call", {}).get("description"),
                "callCode": details.get("call", {}).get("code"),
                "pitchType": details.get("type", {}).get("description"),
                "pitchTypeCode": details.get("type", {}).get("code"),
                "zone": pitch_data.get("zone"),
                "pX": coords.get("pX"),
                "pZ": coords.get("pZ"),
                "startTime": event.get("startTime"),
                "count": event.get("count"),
                "isOverturned": rd.get("isOverturned"),
                "inProgress": rd.get("inProgress"),
                "challengeTeamId": rd.get("challengeTeamId"),
                "challenger": rd.get("player"),
            })
    return results


def home_run_derby(
    gamePk: int | str,
    bracket: bool = False,
    pool: bool = False,
) -> dict[str, Any]:
    """Return Home Run Derby data for an All-Star game.

    Args:
        bracket: Return bracket-round data.
        pool: Return pool-round data.
    """
    params: dict[str, Any] = {"gamePk": gamePk}
    if bracket:
        params["bracket"] = "true"
    if pool:
        params["pool"] = "true"
    return get("homeRunDerby", params)


# ---------------------------------------------------------------------------
# Schedule
# ---------------------------------------------------------------------------


def schedule_postseason(
    season: int | str | None = None,
    teamId: int | str | None = None,
    sportId: int = 1,
    gameTypes: str | None = None,
) -> list[dict[str, Any]]:
    """Return postseason schedule records.

    Returns a flat list of game dicts (same structure as :func:`schedule`).
    """
    params: dict[str, Any] = {"sportId": sportId}
    if season:
        params["season"] = season
    if teamId:
        params["teamId"] = teamId
    if gameTypes:
        params["gameTypes"] = gameTypes
    r = get("schedule_postseason", params)
    return [
        game
        for date_entry in r.get("dates", [])
        for game in date_entry.get("games", [])
    ]


def tied_games(
    season: int | str,
    gameTypes: str | None = None,
) -> list[dict[str, Any]]:
    """Return games that ended in a tie for a season."""
    params: dict[str, Any] = {"season": season}
    if gameTypes:
        params["gameTypes"] = gameTypes
    r = get("schedule_tied", params)
    return [
        game
        for date_entry in r.get("dates", [])
        for game in date_entry.get("games", [])
    ]


# ---------------------------------------------------------------------------
# Organization
# ---------------------------------------------------------------------------


def venue(
    venueId: int | str,
    season: int | str | None = None,
    hydrate: str | None = None,
) -> dict[str, Any]:
    """Return details for a venue (name, location, capacity, surface, etc.)."""
    params: dict[str, Any] = {"venueIds": venueId}
    if season:
        params["season"] = season
    if hydrate:
        params["hydrate"] = hydrate
    r = get("venue", params)
    venues = r.get("venues", [])
    return venues[0] if venues else {}


def divisions(
    leagueId: int | str | None = None,
    sportId: int = 1,
    season: int | str | None = None,
) -> list[dict[str, Any]]:
    """Return division records (name, abbreviation, league, sport)."""
    params: dict[str, Any] = {"sportId": sportId}
    if leagueId:
        params["leagueId"] = leagueId
    if season:
        params["season"] = season
    r = get("divisions", params)
    return r.get("divisions", [])


def seasons(sportId: int = 1) -> list[dict[str, Any]]:
    """Return all historical and future seasons for a sport.

    Each dict includes ``seasonId``, ``regularSeasonStartDate``,
    ``regularSeasonEndDate``, and related date fields.
    """
    r = get("seasons", {"sportId": sportId, "all": True})
    return r.get("seasons", [])


def attendance(
    teamId: int | str | None = None,
    leagueId: int | str | None = None,
    season: int | str | None = None,
    gameType: str = "R",
) -> dict[str, Any]:
    """Return attendance data for a team or league.

    Returns the first ``records`` entry which contains aggregated
    attendance totals and a per-game breakdown in ``records[0].gameRecords``.

    At least one of *teamId* or *leagueId* must be provided.
    """
    params: dict[str, Any] = {"gameType": gameType}
    if teamId:
        params["teamId"] = teamId
    if leagueId:
        params["leagueId"] = leagueId
    if season:
        params["season"] = season
    r = get("attendance", params)
    records = r.get("records", [])
    return records[0] if records else {}


# ---------------------------------------------------------------------------
# Draft
# ---------------------------------------------------------------------------


def draft(
    year: int | str,
    round: int | str | None = None,
    teamId: int | str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Return draft picks for a given year.

    Args:
        year: Draft year (e.g. ``2026``).
        round: Filter to a specific round.
        teamId: Filter to picks by a specific team.
        limit: Maximum number of results.
    """
    params: dict[str, Any] = {"year": year}
    if round is not None:
        params["round"] = round
    if teamId:
        params["teamId"] = teamId
    if limit:
        params["limit"] = limit
    r = get("draft", params)
    return r.get("drafts", {}).get("picks", [])


def meta(type: str, fields: list[str] | None = None) -> dict[str, Any]:
    """Return lookup values from the MLB Stats API.

    Common types: awards, eventTypes, gameStatus, gameTypes, pitchTypes,
    positions, reviewReasons (2026+), rosterTypes, standingsTypes,
    statGroups, statTypes, windDirection.
    """
    valid_types = [
        "awards", "baseballStats", "eventTypes", "freeGameTypes", "gameStatus",
        "gameTypes", "hitTrajectories", "jobTypes", "languages", "leagueLeaderTypes",
        "logicalEvents", "metrics", "pitchCodes", "pitchTypes", "platforms",
        "positions", "reviewReasons", "rosterTypes", "runnerDetailTypes",
        "scheduleTypes", "scheduleEventTypes", "situationCodes", "sky",
        "standingsTypes", "statGroups", "statTypes", "violationTypes", "windDirection",
    ]
    if type not in valid_types:
        raise ValueError(f"Invalid meta type {type!r}. Valid types: {valid_types}")
    return get("meta", {"type": type})


def notes(endpoint: str | None = None) -> str:
    """Return developer notes for an endpoint, or list all endpoints."""
    if not endpoint:
        return "Valid endpoints:\n" + "\n".join(f"  {k}" for k in sorted(ENDPOINTS))

    ep = ENDPOINTS.get(endpoint)
    if not ep:
        return f"Unknown endpoint {endpoint!r}. Call notes() with no argument to list all endpoints."

    path_params = list(ep["path_params"])
    required_path = [k for k, v in ep["path_params"].items() if v.get("required")]
    lines = [
        f"Endpoint: {endpoint}",
        f"URL: {ep['url']}",
        f"All path parameters: {path_params}",
        f"Required path parameters: {required_path}",
        f"All query parameters: {ep['query_params']}",
        f"Required query parameters: {ep.get('required_params', [])}",
    ]
    if "hydrate" in ep["query_params"]:
        lines.append("Supports hydrate. Call with {'hydrate':'hydrations'} to list available hydrations.")
    if ep.get("note"):
        lines.append(f"Developer notes: {ep['note']}")
    return "\n".join(lines)
