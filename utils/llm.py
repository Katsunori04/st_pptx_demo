import os
from typing import Literal

import streamlit as st
from google import genai
from pydantic import BaseModel, Field


# ---------- Pydantic スキーマ ----------


class ColumnMetadata(BaseModel):
    name: str = Field(description="カラム名")
    description: str = Field(description="カラムの説明")


class TableMetadata(BaseModel):
    table_description: str = Field(description="テーブル全体の説明")
    columns: list[ColumnMetadata] = Field(description="各カラムの説明")


class ChartSpec(BaseModel):
    chart_type: Literal["line", "bar", "grouped_bar", "pie", "scatter"] = Field(
        description="チャートの種類"
    )
    x: str = Field(description="X軸に使うカラム名（SQL結果のカラム）")
    y: str = Field(description="Y軸に使うカラム名（SQL結果のカラム）")
    color: str | None = Field(
        default=None, description="色分けに使うカラム名（optional）"
    )
    x_label: str = Field(description="X軸の表示ラベル")
    y_label: str = Field(description="Y軸の表示ラベル")


class AnalysisStep(BaseModel):
    title: str = Field(description="スライドタイトル（例: '地域別売上推移'）")
    sql: str = Field(description="DuckDB SQL クエリ。テーブル名は 'sales'。")
    chart_spec: ChartSpec = Field(description="チャート描画仕様")
    insight: str = Field(description="この分析からの示唆（2-3文）")
    bullet_points: list[str] = Field(description="箇条書きの要点（3-5項目）")


class AnalysisPlan(BaseModel):
    executive_summary: str = Field(description="エグゼクティブサマリー（3-4文）")
    analyses: list[AnalysisStep] = Field(description="分析ステップ（3-5件）")
    recommendations: list[str] = Field(description="提言（3-5件）")


# ---------- Gemini クライアント ----------


def _get_gemini_client() -> genai.Client:
    api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY が設定されていません。"
            ".streamlit/secrets.toml または環境変数に設定してください。"
        )
    return genai.Client(api_key=api_key)


# ---------- メタデータの生成 ----------

_METADATA_SYSTEM_PROMPT = """\
あなたはデータアナリストです。与えられたデータのスキーマ情報から、
テーブル全体の説明と各カラムの意味・用途を推測してください。

ルール:
- テーブルの説明は1-2文で簡潔に記述してください。
- 各カラムの説明はそのカラムが何を表しているかを1文で記述してください。
- 日本語で回答してください。
"""


def generate_metadata(
    schema_info: str, user_description: str = ""
) -> TableMetadata:
    """データのスキーマ情報からメタデータを自動生成する。"""
    client = _get_gemini_client()

    description_section = ""
    if user_description.strip():
        description_section = f"""
## ユーザーからのデータ説明
{user_description}
"""

    prompt = f"""\
以下のデータのスキーマ情報を読み、テーブル全体の説明と各カラムの説明を生成してください。

{schema_info}
{description_section}"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={
            "system_instruction": _METADATA_SYSTEM_PROMPT,
            "response_mime_type": "application/json",
            "response_schema": TableMetadata,
        },
    )
    return TableMetadata.model_validate_json(response.text)


# ---------- 分析計画の生成 ----------

_SYSTEM_PROMPT = """\
あなたはシニアデータアナリストです。与えられたデータのスキーマ情報を分析し、
ビジネスプレゼンテーション用の分析計画を立案してください。

ルール:
- テーブル名は 'sales' 固定です。
- SQL は DuckDB 方言を使ってください。
- 3〜5件の分析ステップを出力してください。
- 各ステップには SQL クエリ、チャート仕様、示唆、箇条書きを含めてください。
- chart_spec の x, y, color は SQL 結果のカラム名を正確に参照してください。
- SQL の SELECT で使うカラム名のエイリアスと chart_spec の x/y/color を一致させてください。
- 日本語で回答してください。
- 分析は多角的に行い、トレンド・比較・構成比など異なる切り口を含めてください。
- ユーザーからの分析リクエストがある場合、その要望を最優先で反映してください。
"""


def generate_analysis_plan(
    schema_info: str, user_request: str = "", metadata: str = ""
) -> AnalysisPlan:
    """データスキーマ情報から Gemini で分析計画を生成する。"""
    client = _get_gemini_client()

    request_section = ""
    if user_request.strip():
        request_section = f"""
## ユーザーのリクエスト
{user_request}
"""

    metadata_section = ""
    if metadata.strip():
        metadata_section = f"""
## データのメタデータ
{metadata}
"""

    prompt = f"""\
以下のデータを分析して、プレゼンテーション用の分析計画を作成してください。

{schema_info}
{metadata_section}
{request_section}"""

    response = client.models.generate_content(
        model="gemini-2.5-pro",
        contents=prompt,
        config={
            "system_instruction": _SYSTEM_PROMPT,
            "response_mime_type": "application/json",
            "response_schema": AnalysisPlan,
        },
    )
    return AnalysisPlan.model_validate_json(response.text)


# ---------- スライドHTML生成 ----------

_HTML_GENERATION_SYSTEM_PROMPT = """\
あなたはデータ分析スライドのHTMLを生成するエキスパートデザイナーです。
与えられた分析計画・SQLクエリ結果・チャート情報から、プレゼンテーション用の完全なHTMLドキュメントを生成してください。

## 出力形式
- 完全なHTMLドキュメント（<!DOCTYPE html>から</html>まで）を出力してください。
- HTMLコードのみを出力してください。マークダウンのコードブロック記法（```html等）で囲まないでください。
- JavaScriptは使用しないでください（静的HTMLのみ）。

## スライド仕様
- 各スライドは <section class="slide"> で囲む。
- スライドサイズ: 1280x720px固定。
- CSSに必ず @page { size: 1280px 720px; margin: 0; } を含める。
- 各スライドに page-break-after: always; を設定（最後のスライドは auto）。
- フォント: "Noto Sans JP", "Helvetica Neue", Arial, sans-serif を使用。

## WeasyPrint互換性（必須）
以下のCSS制約を厳守してください:
- CSS Gridは使用不可。レイアウトはFlexboxの基本用法（flex-direction, justify-content, align-items, flex, gap）のみ使用。
- position: fixedは使用不可。position: absoluteとposition: relativeは使用可。
- backdrop-filter, clip-path は使用不可。
- transform は使用不可。
- linear-gradient, radial-gradient は使用可。
- border-radius は使用可。

## チャート画像
- チャート画像は {{CHART_1}}, {{CHART_2}}, ... のプレースホルダーを使用。
- <img src="{{CHART_1}}" alt="チャート名"> の形式で埋め込む。
- プレースホルダー番号は1始まりで、分析ステップの順序に対応。

## デザインガイドライン
- プロフェッショナルでモダンなビジネスプレゼンテーションのデザイン。
- ダークグラデーションのタイトルスライド、白背景の分析スライド。
- アクセントカラーを各スライドで変化させ、視覚的な変化をつける。
- 数値データは具体的な値を引用し、太字やカラーで強調する。

## スライド構成
1. タイトルスライド（テーマ、日付）
2. エグゼクティブサマリースライド
3. 各分析結果スライド（チャート + インサイト + 箇条書き）
4. 提言スライド
"""


def generate_slide_html(
    plan: AnalysisPlan,
    chart_b64_uris: list[str],
    query_results: list[str],
) -> str:
    """分析計画とクエリ結果からLLMでスライドHTMLを一括生成する。

    Args:
        plan: 分析計画（エグゼクティブサマリー、各ステップ、提言を含む）
        chart_b64_uris: 各ステップのチャート画像のdata URI（b64_img()の戻り値）
        query_results: 各ステップのSQLクエリ実行結果テキスト

    Returns:
        完全なHTMLドキュメント文字列（プレースホルダー未置換）
    """
    client = _get_gemini_client()

    # 各分析ステップの情報をテキスト化
    steps_text = ""
    for i, step in enumerate(plan.analyses, 1):
        result_text = query_results[i - 1] if i - 1 < len(query_results) else "(結果なし)"
        has_chart = i - 1 < len(chart_b64_uris) and chart_b64_uris[i - 1]
        chart_note = f"チャート画像: {{{{CHART_{i}}}}} を <img> タグで埋め込んでください。" if has_chart else "（チャートなし — エラーのためスキップ）"

        steps_text += f"""
### 分析ステップ {i}: {step.title}
- SQL: {step.sql}
- 実行結果:
{result_text}
- 仮インサイト: {step.insight}
- 仮箇条書き: {'; '.join(step.bullet_points)}
- {chart_note}
"""

    recommendations_text = "\n".join(f"- {r}" for r in plan.recommendations)

    prompt = f"""\
以下の分析結果をもとに、プレゼンテーション用のスライドHTMLを生成してください。
SQL実行結果の**実際の数値**を引用して、具体的で説得力のあるインサイトを記述してください。

## エグゼクティブサマリー
{plan.executive_summary}

## 分析ステップ
{steps_text}

## 提言
{recommendations_text}

上記の情報をもとに、完全なHTMLドキュメントを生成してください。
"""

    response = client.models.generate_content(
        model="gemini-2.5-pro",
        contents=prompt,
        config={
            "system_instruction": _HTML_GENERATION_SYSTEM_PROMPT,
        },
    )
    return response.text
