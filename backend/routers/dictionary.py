"""Dictionary search, Kanji detail, and morphological selection analysis endpoints."""

from __future__ import annotations

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database.db import get_db
from backend.models.schemas import (
    AnalyzeSelectionRequest,
    AnalyzeSelectionResponse,
    DictSearchResponse,
    KanjiDetailResponse,
)
from backend.services.dictionary import (
    analyze_selection,
    get_kanji_detail,
    search_dictionary,
)

router = APIRouter(prefix="/api/dict", tags=["dictionary"])


@router.get("/search", response_model=DictSearchResponse)
def dict_search(
    q: str = Query(..., min_length=1),
    tab: Literal["all", "vocab", "kanji", "grammar"] = Query(default="all"),
    limit: int = Query(default=20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
) -> DictSearchResponse:
    result = search_dictionary(conn, q=q, tab=tab, limit=limit)
    return DictSearchResponse(**result)


@router.get("/kanji/{literal}", response_model=KanjiDetailResponse)
def dict_kanji_detail(
    literal: str,
    conn: sqlite3.Connection = Depends(get_db),
) -> KanjiDetailResponse:
    detail = get_kanji_detail(conn, literal)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Kanji '{literal}' not found")
    return KanjiDetailResponse(**detail)


@router.post("/analyze-selection", response_model=AnalyzeSelectionResponse)
def dict_analyze_selection_post(
    req: AnalyzeSelectionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> AnalyzeSelectionResponse:
    result = analyze_selection(conn, req.text)
    return AnalyzeSelectionResponse(**result)


@router.get("/analyze-selection", response_model=AnalyzeSelectionResponse)
def dict_analyze_selection_get(
    text: str = Query(..., min_length=1),
    conn: sqlite3.Connection = Depends(get_db),
) -> AnalyzeSelectionResponse:
    result = analyze_selection(conn, text)
    return AnalyzeSelectionResponse(**result)
