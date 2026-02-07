from pathlib import Path

import pandas as pd
import streamlit as st


@st.cache_data
def load_sales_data() -> pd.DataFrame:
    """固定サンプル CSV を読み込んで DataFrame を返す。"""
    csv_path = Path(__file__).parent.parent / "data" / "sales_data.csv"
    return pd.read_csv(csv_path)


def get_schema_info(df: pd.DataFrame) -> str:
    """LLM に渡すスキーマ情報を生成する。

    カラム名・型・サンプル行・基本統計・カテゴリ値を含む。
    """
    lines: list[str] = []

    # カラム情報
    lines.append("## テーブル: sales")
    lines.append("")
    lines.append("### カラム")
    for col in df.columns:
        lines.append(f"- {col} ({df[col].dtype})")

    # サンプル行
    lines.append("")
    lines.append("### サンプル行（先頭5行）")
    lines.append(df.head().to_string(index=False))

    # 数値カラムの基本統計
    lines.append("")
    lines.append("### 数値カラムの基本統計")
    numeric_cols = df.select_dtypes(include="number").columns
    for col in numeric_cols:
        lines.append(
            f"- {col}: min={df[col].min()}, max={df[col].max()}, "
            f"mean={df[col].mean():.0f}, sum={df[col].sum()}"
        )

    # カテゴリカラムのユニーク値
    lines.append("")
    lines.append("### カテゴリカラムのユニーク値")
    object_cols = df.select_dtypes(include="object").columns
    for col in object_cols:
        unique_vals = df[col].unique().tolist()
        lines.append(f"- {col}: {unique_vals}")

    # 行数
    lines.append("")
    lines.append(f"### 行数: {len(df)}")

    return "\n".join(lines)
