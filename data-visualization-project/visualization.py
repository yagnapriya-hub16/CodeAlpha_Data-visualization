from __future__ import annotations

from io import BytesIO

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import seaborn as sns


PALETTE = ["#3468A8", "#45A7A0", "#EF9B45", "#9274C8", "#D66A6A", "#70A35B"]


def build_chart(
    frame: pd.DataFrame,
    chart_type: str,
    x: str | None,
    y: str | None,
    color: str | None,
):
    """Build an interactive Plotly chart with validated inputs."""
    if chart_type == "Heatmap":
        numeric = frame.select_dtypes(include=np.number)
        if numeric.shape[1] < 2:
            raise ValueError("At least two numeric columns are needed for a heatmap.")
        corr = numeric.corr()
        return px.imshow(
            corr,
            text_auto=".2f",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            title="Correlation between numeric variables",
            labels={"color": "Correlation"},
            aspect="auto",
        )
    if chart_type == "Histogram":
        if y is None or y not in frame:
            raise ValueError("Choose a numeric column for the histogram.")
        return px.histogram(
            frame, x=y, color=color, marginal="box", nbins=30,
            color_discrete_sequence=PALETTE, title=f"Distribution of {y}",
        )
    if x is None or x not in frame:
        raise ValueError("Choose a valid X-axis column.")

    if chart_type == "Pie":
        if y in frame and y is not None:
            grouped = frame.groupby(x, dropna=False, observed=False)[y].sum(min_count=1).reset_index()
            values = y
        else:
            grouped = frame[x].fillna("(missing)").astype(str).value_counts().rename_axis(x).reset_index(name="Records")
            values = "Records"
        return px.pie(
            grouped, names=x, values=values, hole=0.35,
            color_discrete_sequence=PALETTE, title=f"{values} by {x}",
        )

    if chart_type in {"Bar", "Line", "Area", "Scatter", "Box"}:
        if y is None or y not in frame:
            raise ValueError(f"Choose a numeric Y-axis column for the {chart_type.lower()} chart.")
        title = f"{y} by {x}"
        common = {"data_frame": frame, "x": x, "y": y, "color": color, "title": title}
        if chart_type == "Bar":
            return px.bar(**common, color_discrete_sequence=PALETTE)
        if chart_type == "Line":
            return px.line(**common, markers=True, color_discrete_sequence=PALETTE)
        if chart_type == "Area":
            return px.area(**common, color_discrete_sequence=PALETTE)
        if chart_type == "Scatter":
            return px.scatter(**common, color_discrete_sequence=PALETTE, opacity=0.78)
        if chart_type == "Box":
            return px.box(**common, points="outliers", color_discrete_sequence=PALETTE)
    raise ValueError(f"Unsupported chart type: {chart_type}")


def render_chart_png(
    frame: pd.DataFrame,
    chart_type: str,
    x: str | None,
    y: str | None,
    color: str | None,
) -> bytes:
    """Render chart selections to a PNG without requiring Plotly's image engine."""
    sns.set_theme(style="whitegrid", palette=PALETTE)
    fig, ax = plt.subplots(figsize=(10, 5.5), constrained_layout=True)
    try:
        if chart_type == "Heatmap":
            numeric = frame.select_dtypes(include=np.number)
            if numeric.shape[1] < 2:
                raise ValueError("At least two numeric columns are needed for a heatmap.")
            sns.heatmap(numeric.corr(), annot=True, fmt=".2f", cmap="vlag", center=0, ax=ax)
            ax.set_title("Correlation between numeric variables")
        elif chart_type == "Histogram":
            if y is None:
                raise ValueError("Choose a numeric column for the histogram.")
            sns.histplot(data=frame, x=y, hue=color, bins=30, kde=True, ax=ax)
            ax.set_title(f"Distribution of {y}")
        elif chart_type == "Pie":
            if x is None:
                raise ValueError("Choose a category column for the pie chart.")
            if y and y in frame:
                values = frame.groupby(x, dropna=False, observed=False)[y].sum(min_count=1)
            else:
                values = frame[x].fillna("(missing)").astype(str).value_counts()
            values = values.nlargest(12)
            ax.pie(values.values, labels=values.index.astype(str), autopct="%1.1f%%", startangle=90)
            ax.set_title(f"Distribution by {x}")
        else:
            if x is None or y is None:
                raise ValueError("Choose X and numeric Y columns.")
            if chart_type == "Bar":
                sns.barplot(data=frame, x=x, y=y, hue=color, errorbar=None, ax=ax)
            elif chart_type == "Line":
                sns.lineplot(data=frame, x=x, y=y, hue=color, estimator="mean", errorbar=None, marker="o", ax=ax)
            elif chart_type == "Area":
                ordered = frame.sort_values(x)
                ax.fill_between(
                    np.arange(len(ordered)),
                    ordered[y].to_numpy(dtype=float),
                    alpha=0.35,
                    color=PALETTE[0],
                )
                ax.plot(np.arange(len(ordered)), ordered[y].to_numpy(dtype=float), color=PALETTE[0])
                ax.set_xticks(np.arange(len(ordered)))
                ax.set_xticklabels(ordered[x].astype(str), rotation=35, ha="right")
            elif chart_type == "Scatter":
                sns.scatterplot(data=frame, x=x, y=y, hue=color, alpha=0.8, ax=ax)
            elif chart_type == "Box":
                sns.boxplot(data=frame, x=x, y=y, hue=color, ax=ax)
            else:
                raise ValueError(f"Unsupported chart type: {chart_type}")
            ax.set_title(f"{y} by {x}")
            ax.tick_params(axis="x", rotation=35)
        output = BytesIO()
        fig.savefig(output, format="png", dpi=180, bbox_inches="tight")
        return output.getvalue()
    finally:
        plt.close(fig)
