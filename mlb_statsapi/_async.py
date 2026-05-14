# encoding=utf-8
"""Async variant of mlb_statsapi using httpx.

Requires the ``[async]`` extra::

    pip install mlb-statsapi[async]

Usage::

    import asyncio
    import mlb_statsapi._async as mlb

    async def main():
        data = await mlb.get("schedule", {"sportId": 1, "date": "2026-05-01"})
        games = await mlb.schedule(date="2026-05-01")

    asyncio.run(main())
"""

from __future__ import annotations

import logging
from typing import Any

try:
    import httpx
except ImportError as exc:
    raise ImportError(
        "The async variant requires httpx. Install it with: pip install mlb-statsapi[async]"
    ) from exc

from . import endpoints as _endpoints

logger = logging.getLogger("mlb_statsapi.async")

ENDPOINTS = _endpoints.ENDPOINTS


async def get(
    endpoint: str,
    params: dict[str, Any] | None = None,
    force: bool = False,
    *,
    client: httpx.AsyncClient | None = None,
    request_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Async equivalent of :func:`mlb_statsapi.get`.

    Accepts an optional ``client`` so callers can share a single
    :class:`httpx.AsyncClient` across many requests (recommended for
    concurrent pipelines).

    Args:
        endpoint: Endpoint key from ENDPOINTS.
        params: Query/path parameters.
        force: Include unknown parameters instead of warning and dropping.
        client: Optional shared httpx.AsyncClient for connection pooling.
        request_kwargs: Extra kwargs forwarded to httpx.

    Returns:
        Parsed JSON response dict.
    """
    if params is None:
        params = {}
    if request_kwargs is None:
        request_kwargs = {}

    ep = ENDPOINTS.get(endpoint)
    if not ep:
        raise ValueError(f"Unknown endpoint: {endpoint!r}")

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
                query_params[p] = str(pv)
            else:
                logger.warning("Parameter %r not registered for %r; dropping. Pass force=True to include.", p, endpoint)

    for k, v in path_params.items():
        spec = ep["path_params"][k]
        url = url.replace(
            "{" + k + "}",
            ("/" if spec["leading_slash"] else "") + v + ("/" if spec["trailing_slash"] else ""),
        )

    while "{" in url and "}" in url:
        start, end = url.index("{"), url.index("}")
        param = url[start + 1 : end]
        spec = ep.get("path_params", {}).get(param, {})
        if spec.get("required") and spec.get("default"):
            url = url.replace(
                "{" + param + "}",
                ("/" if spec["leading_slash"] else "") + str(spec["default"]) + ("/" if spec["trailing_slash"] else ""),
            )
        elif spec.get("required") and not force:
            raise ValueError(f"Missing required path parameter {{{param}}} for endpoint {endpoint!r}.")
        else:
            url = url.replace("{" + param + "}", "")

    for k, v in query_params.items():
        sep = "?" if "?" not in url else "&"
        url += f"{sep}{k}={v}"

    satisfied = any(not group or all(p in query_params for p in group) for group in ep.get("required_params", [[]]))
    if not satisfied and not force:
        raise ValueError(f"Missing required parameters for endpoint {endpoint!r}. See mlb_statsapi.notes({endpoint!r}).")

    logger.debug("GET %s", url)

    if client is not None:
        response = await client.get(url, **request_kwargs)
        response.raise_for_status()
        return response.json()

    async with httpx.AsyncClient() as c:
        response = await c.get(url, **request_kwargs)
        response.raise_for_status()
        return response.json()


async def get_many(
    requests: list[tuple[str, dict[str, Any]]],
    force: bool = False,
    **request_kwargs: Any,
) -> list[dict[str, Any]]:
    """Fire multiple API calls concurrently and return results in order.

    Args:
        requests: List of ``(endpoint, params)`` tuples.
        force: Passed to each :func:`get` call.
        **request_kwargs: Extra kwargs forwarded to httpx.

    Returns:
        List of response dicts, same order as input.
    """
    import asyncio

    async with httpx.AsyncClient() as client:
        tasks = [
            get(endpoint, params, force=force, client=client, request_kwargs=request_kwargs)
            for endpoint, params in requests
        ]
        return await asyncio.gather(*tasks)


async def schedule(
    date: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    team: int | str = "",
    sportId: int = 1,
    season: int | str | None = None,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    """Async version of :func:`mlb_statsapi.schedule`."""
    from . import __init__ as _sync

    if end_date and not start_date:
        date, end_date = end_date, None
    if start_date and not end_date:
        date, start_date = start_date, None

    params: dict[str, Any] = {"sportId": str(sportId)}
    if date:
        params["date"] = date
    elif start_date and end_date:
        params.update({"startDate": start_date, "endDate": end_date})
    if team:
        params["teamId"] = str(team)
    if season:
        params["season"] = season
    params["hydrate"] = "decisions,probablePitcher(note),linescore,seriesStatus"

    r = await get("schedule", params)
    if r.get("totalItems") == 0:
        return []

    # Reuse the sync parsing logic
    return _sync.schedule.__wrapped__(r) if hasattr(_sync.schedule, "__wrapped__") else []
