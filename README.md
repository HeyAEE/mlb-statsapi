# mlb-statsapi

A maintained Python wrapper for the [MLB Stats API](https://statsapi.mlb.com/api/).

Forked from [toddrob99/MLB-StatsAPI](https://github.com/toddrob99/MLB-StatsAPI) (last updated April 2025).

## What's different from the original

| Area | Original | This fork |
|------|----------|-----------|
| Python | 3.6+, no type hints | 3.10+, full type annotations |
| Unknown params | Silently dropped without `force=True` | Logged as warning + dropped; `force=True` to include |
| `stats` endpoint | Missing `sportId` (issue #150) | Fixed — `sportId` is registered |
| 2026 endpoints | Missing | `challenge_reviews`, `game_review_history` added |
| Packaging | `setup.py` | `pyproject.toml` |
| Tests | 4 tests, all mocks | Comprehensive coverage including endpoint registry validation |
| Async | None | Optional `httpx`-based async via `[async]` extra |

## Install

```bash
pip install mlb-statsapi

# With async support:
pip install mlb-statsapi[async]
```

## Quickstart

```python
import mlb_statsapi as mlb

# Schedule
games = mlb.schedule(start_date="2026-04-01", end_date="2026-04-07", sportId=1)
for g in games:
    print(g["summary"])

# Standings
print(mlb.standings(season=2026))

# Roster
print(mlb.roster(teamId=147, season=2026))  # Yankees

# Stats — sportId now works without force=True
data = mlb.get("stats", {
    "stats": "season",
    "group": "hitting",
    "sportId": 21,     # AAA (was silently dropped in the original)
    "season": 2026,
    "limit": 10,
})

# Raw API call
game = mlb.get("game", {"gamePk": 716463})

# 2026: ball/strike challenge reviews
reviews = mlb.get("challenge_reviews", {"season": 2026, "isOverturned": "true"})

# Async (requires pip install mlb-statsapi[async])
import asyncio
import mlb_statsapi._async as amlb

async def main():
    # Fetch 30 games concurrently
    requests = [("game", {"gamePk": pk}) for pk in game_ids]
    results = await amlb.get_many(requests)

asyncio.run(main())
```

## force=True

The `force=True` flag is retained for cases where you need to send parameters
that aren't in the registry (undocumented fields, new endpoints not yet added):

```python
mlb.get("game", {"gamePk": 716463, "someNewParam": "value"}, force=True)
```

With `force=False` (default), unknown parameters produce a `logging.WARNING`
and are dropped. With `force=True` they are included silently.

## Developer notes

```python
# List all endpoints
print(mlb.notes())

# Details for a specific endpoint
print(mlb.notes("challenge_reviews"))
```

## License

GPL-3.0-or-later (same as the original project).

Original work © Todd Roberts. Fork maintained by Adam (adam@motherduck.com).
