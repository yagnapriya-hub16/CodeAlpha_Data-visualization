from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import numpy as np
import pandas as pd


def load_dataset(source: str | Path | BinaryIO, filename: str | None = None) -> pd.DataFrame:
    """Read a CSV or Excel dataset and reject unsupported or empty inputs."""
    suffix = Path(filename or str(getattr(source, "name", source))).suffix.lower()
    try:
        if suffix == ".csv":
            frame = pd.read_csv(source)
        elif suffix in {".xlsx", ".xls"}:
            frame = pd.read_excel(source, engine="openpyxl" if suffix == ".xlsx" else None)
        else:
            raise ValueError("Unsupported file type. Upload a CSV or Excel (.xlsx, .xls) file.")
    except (pd.errors.ParserError, UnicodeDecodeError, ValueError, ImportError) as error:
        if isinstance(error, ValueError) and str(error).startswith("Unsupported file type"):
            raise
        raise ValueError(f"Unable to parse {suffix or 'file'}: {error}") from error
    if frame.empty and len(frame.columns) == 0:
        raise ValueError("The file contains no tabular data.")
    if len(frame.columns) == 0:
        raise ValueError("The dataset has no columns.")
    frame.columns = _unique_column_names([str(column).strip() for column in frame.columns])
    return frame


def _unique_column_names(names: list[str]) -> list[str]:
    used: set[str] = set()
    result: list[str] = []
    for index, name in enumerate(names):
        base = name or f"column_{index + 1}"
        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f"{base}_{suffix}"
            suffix += 1
        used.add(candidate)
        result.append(candidate)
    return result


def parse_date_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Convert object columns only when values are consistently date-like."""
    result = frame.copy()
    for column in result.select_dtypes(include=["object"]).columns:
        sample = result[column].dropna()
        if sample.empty:
            continue
        name_suggests_date = any(token in column.lower() for token in ("date", "time", "timestamp"))
        if not name_suggests_date and not any(char in column for char in ("-", "/")):
            continue
        converted = pd.to_datetime(result[column], errors="coerce")
        valid_ratio = converted.notna().sum() / max(sample.size, 1)
        if valid_ratio >= 0.85:
            result[column] = converted
    return result


def clean_dataset(frame: pd.DataFrame, strategy: str) -> pd.DataFrame:
    """Return a cleaned copy using one of the dashboard's explicit strategies."""
    cleaned = frame.copy()
    if strategy == "Keep as-is":
        return cleaned
    if strategy == "Drop duplicate rows":
        return cleaned.drop_duplicates().reset_index(drop=True)
    if strategy == "Drop rows with missing values":
        return cleaned.dropna().reset_index(drop=True)
    if strategy == "Impute numeric median / categorical mode":
        for column in cleaned.columns:
            if cleaned[column].isna().any():
                if pd.api.types.is_numeric_dtype(cleaned[column]):
                    median = cleaned[column].median()
                    if pd.notna(median):
                        cleaned[column] = cleaned[column].fillna(median)
                else:
                    modes = cleaned[column].mode(dropna=True)
                    if not modes.empty:
                        cleaned[column] = cleaned[column].fillna(modes.iloc[0])
        return cleaned.drop_duplicates().reset_index(drop=True)
    raise ValueError(f"Unknown cleaning strategy: {strategy}")


def dataset_profile(frame: pd.DataFrame) -> dict[str, int]:
    missing_by_column = frame.isna().sum()
    return {
        "rows": len(frame),
        "columns": len(frame.columns),
        "duplicate_rows": int(frame.duplicated().sum()),
        "missing_cells": int(missing_by_column.sum()),
        "columns_with_missing": int((missing_by_column > 0).sum()),
    }
