import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.llm import ChartSpec

BRAND_COLORS = ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#5B8C5A", "#6A4C93"]


def render_chart(result_df: pd.DataFrame, spec: ChartSpec, title: str) -> go.Figure:
    """ChartSpec に基づいて Plotly Figure を動的に生成する。"""
    common = {
        "data_frame": result_df,
        "title": title,
        "color_discrete_sequence": BRAND_COLORS,
    }

    match spec.chart_type:
        case "line":
            fig = px.line(
                **common, x=spec.x, y=spec.y, color=spec.color, markers=True
            )
        case "bar":
            fig = px.bar(**common, x=spec.x, y=spec.y, color=spec.color)
        case "grouped_bar":
            fig = px.bar(
                **common, x=spec.x, y=spec.y, color=spec.color, barmode="group"
            )
        case "pie":
            fig = px.pie(
                **common,
                names=spec.x,
                values=spec.y,
            )
        case "scatter":
            fig = px.scatter(**common, x=spec.x, y=spec.y, color=spec.color)
        case _:
            fig = px.bar(**common, x=spec.x, y=spec.y, color=spec.color)

    fig.update_layout(
        template="plotly_white",
        xaxis_title=spec.x_label,
        yaxis_title=spec.y_label,
        font=dict(size=13),
        margin=dict(t=60, b=40, l=60, r=30),
    )
    return fig


def figure_to_png_bytes(
    fig: go.Figure, width: int = 900, height: int = 500
) -> bytes:
    """Plotly Figure を PNG bytes にエクスポートする。"""
    return fig.to_image(format="png", width=width, height=height, scale=2)
