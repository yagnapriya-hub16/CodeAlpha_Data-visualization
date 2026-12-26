from __future__ import annotations

import numpy as np
import pandas as pd


def build_insights(
    frame: pd.DataFrame,
    metric: str | None,
    category: str | None = None,
    date: str | None = None,
) -> list[str]:
    """Create concise observations supported by the supplied data only."""
    if metric is None or metric not in frame or not pd.api.types.is_numeric_dtype(frame[metric]):
        return ["No numeric metric is available for statistical insight generation."]
    values = frame[metric].dropna()
    if values.empty:
        return [f"No non-missing values are available for {metric}."]

    findings = [
        f"{metric} has {len(values):,} observed values, with a mean of {values.mean():,.3g} "
        f"and a median of {values.median():,.3g}."
    ]
    minimum, maximum = values.min(), values.max()
    findings.append(f"The observed range for {metric} is {minimum:,.3g} to {maximum:,.3g}.")

    if category and category in frame:
        grouped = frame.groupby(category, dropna=False, observed=False)[metric].mean().dropna()
        if len(grouped) >= 2:
            high_category, low_category = grouped.idxmax(), grouped.idxmin()
            findings.append(
                f"Among categories with observed {metric} values, "
                f"{high_category!s} has the highest mean ({grouped.max():,.3g}) and "
                f"{low_category!s} the lowest ({grouped.min():,.3g})."
            )

    if date and date in frame:
        trend_data = frame[[date, metric]].dropna().copy()
        if len(trend_data) >= 2:
            trend_data[date] = pd.to_datetime(trend_data[date], errors="coerce")
            trend_data = trend_data.dropna().sort_values(date)
            if len(trend_data) >= 2:
                buckets = trend_data.groupby(pd.Grouper(key=date, freq="MS"))[metric].mean().dropna()
                if len(buckets) >= 2:
                    change = buckets.iloc[-1] - buckets.iloc[0]
                    direction = "higher" if change > 0 else "lower" if change < 0 else "unchanged"
                    findings.append(
                        f"The first-to-last observed monthly mean of {metric} is {direction} "
                        f"by {abs(change):,.3g} ({buckets.index[0].date()} to {buckets.index[-1].date()}); "
                        "this describes those endpoints, not a causal trend."
                    )

    numeric = frame.select_dtypes(include=np.number)
    if numeric.shape[1] >= 2:
        correlations = numeric.corr()
        if metric in correlations:
            related = correlations[metric].drop(labels=[metric], errors="ignore").dropna()
            if not related.empty:
                strongest = related.abs().idxmax()
                strength = related[strongest]
                if abs(strength) >= 0.7:
                    relationship = "positive" if strength > 0 else "negative"
                    findings.append(
                        f"{metric} and {strongest} have a strong {relationship} linear association "
                        f"(Pearson r = {strength:.2f}); association does not imply causation."
                    )

    q1, q3 = values.quantile([0.25, 0.75])
    spread = q3 - q1
    if spread > 0:
        outliers = ((values < q1 - 1.5 * spread) | (values > q3 + 1.5 * spread)).sum()
        if outliers:
            findings.append(
                f"{outliers:,} value(s) in {metric} fall outside the 1.5×IQR range. "
                "Review them in context; this rule flags unusual values, not errors."
            )

    if len(findings) == 2:
        findings.append("No additional category, time, or strong-correlation pattern was established from the selected data.")
    return findings
