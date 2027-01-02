"""Semantic Scholar and DBLP metadata search integrations."""

from typing import Any, Dict, List

import httpx

from app.core.config import settings


def search_semantic_scholar(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    if not query.strip():
        return []
    headers = {"x-api-key": settings.SEMANTIC_SCHOLAR_API_KEY} if settings.SEMANTIC_SCHOLAR_API_KEY else {}
    url = f"{settings.SEMANTIC_SCHOLAR_API_URL.rstrip('/')}/paper/search"
    params = {
        "query": query.strip(),
        "limit": max(1, min(limit, 20)),
        "fields": "title,abstract,authors,year,venue,externalIds,url",
    }
    try:
        response = httpx.get(url, params=params, headers=headers, timeout=10.0)
        response.raise_for_status()
        return [
            {
                "title": item.get("title") or "",
                "abstract": item.get("abstract") or "",
                "authors": [author.get("name") for author in item.get("authors") or [] if author.get("name")],
                "publication": item.get("venue") or "",
                "year": item.get("year"),
                "external_ids": item.get("externalIds") or {},
                "url": item.get("url") or "",
                "source": "semantic_scholar",
            }
            for item in response.json().get("data") or []
        ]
    except (httpx.HTTPError, ValueError):
        return []


def search_dblp(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    if not query.strip():
        return []
    try:
        response = httpx.get(
            settings.DBLP_API_URL,
            params={"q": query.strip(), "h": max(1, min(limit, 20)), "format": "json"},
            timeout=10.0,
        )
        response.raise_for_status()
        hits = response.json().get("result", {}).get("hits", {}).get("hit", []) or []
        records = []
        for hit in hits:
            info = hit.get("info") or {}
            raw_authors = (info.get("authors") or {}).get("author") or []
            if isinstance(raw_authors, dict):
                raw_authors = [raw_authors]
            elif isinstance(raw_authors, str):
                raw_authors = [{"text": raw_authors}]
            records.append(
                {
                    "title": info.get("title") or "",
                    "abstract": "",
                    "authors": [
                        author.get("text")
                        for author in raw_authors
                        if isinstance(author, dict) and author.get("text")
                    ],
                    "publication": info.get("venue") or "",
                    "year": int(info["year"]) if str(info.get("year", "")).isdigit() else None,
                    "external_ids": {"dblp": info.get("key")},
                    "url": info.get("ee") or "",
                    "source": "dblp",
                }
            )
        return records
    except (httpx.HTTPError, ValueError, TypeError):
        return []
