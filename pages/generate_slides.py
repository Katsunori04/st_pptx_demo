import re

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from utils.chart_renderer import figure_to_png_bytes, render_chart
from utils.data_loader import get_schema_info, load_sales_data
from utils.llm import generate_analysis_plan, generate_metadata, generate_slide_html
from utils.query_executor import execute_query
from utils.slides import b64_img, html_to_pdf

st.title("AI スライドジェネレーター")
st.markdown("データを AI が分析し、チャートと示唆を含むスライド PDF を自動生成します。")

# 1. データ読み込み
uploaded_file = st.file_uploader("CSV をアップロード", type=["csv"])
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
else:
    df = load_sales_data()
    st.caption("サンプルデータを使用しています")

with st.expander("データプレビュー", expanded=False):
    st.dataframe(df, use_container_width=True, height=300)

st.divider()

# 2. メタデータ生成・編集
st.subheader("メタデータ")
st.caption("データの説明をAIで自動生成し、必要に応じて編集できます。分析精度の向上に役立ちます。")

data_description = st.text_area(
    "データの説明（任意）",
    placeholder="例: このデータは2020〜2024年の地域別・カテゴリ別の売上データです。利益率の分析に使いたいです。",
    help="データの概要や背景を入力すると、より正確なメタデータが生成されます。",
)

if st.button("メタデータを生成", icon=":material/magic_button:"):
    with st.spinner("メタデータを生成中..."):
        schema_info = get_schema_info(df)
        metadata = generate_metadata(schema_info, user_description=data_description)
        st.session_state.metadata = metadata

if "metadata" in st.session_state:
    metadata = st.session_state.metadata
    metadata.table_description = st.text_area(
        "テーブルの説明", value=metadata.table_description
    )
    for col_meta in metadata.columns:
        col_meta.description = st.text_input(
            f"{col_meta.name}", value=col_meta.description
        )

st.divider()

# 3. 分析指示入力
user_request = st.text_area(
    "分析の指示（任意）",
    placeholder="例: 地域別の売上トレンドを詳しく分析して、利益率が低い領域を特定してほしい",
)

# 4. 分析実行
if st.button("AI で分析・スライド生成", type="primary", icon=":material/auto_awesome:"):
    # 4a. LLM に分析計画を生成させる
    with st.status("AI が分析計画を立案中...", expanded=True) as status:
        schema_info = get_schema_info(df)

        # メタデータがあればテキスト化して渡す
        metadata_text = ""
        if "metadata" in st.session_state:
            md = st.session_state.metadata
            lines = [f"テーブル説明: {md.table_description}"]
            for col in md.columns:
                lines.append(f"- {col.name}: {col.description}")
            metadata_text = "\n".join(lines)

        plan = generate_analysis_plan(schema_info, user_request, metadata_text)
        status.update(label="分析計画の立案が完了しました", state="complete")

    # エグゼクティブサマリー表示
    st.subheader("エグゼクティブサマリー")
    st.info(plan.executive_summary)

    st.divider()

    # 4b. 各分析ステップの SQL を DuckDB で実行 → チャート生成
    chart_b64_uris: list[str] = []
    query_results: list[str] = []

    for i, step in enumerate(plan.analyses):
        st.subheader(step.title)
        st.code(step.sql, language="sql")

        try:
            result_df = execute_query(df, step.sql)
            fig = render_chart(result_df, step.chart_spec, step.title)
            st.plotly_chart(fig, use_container_width=True)
            chart_b64_uris.append(b64_img(figure_to_png_bytes(fig)))
            query_results.append(result_df.to_string(index=False))
        except Exception as e:
            st.error(f"SQL 実行またはチャート生成でエラーが発生しました: {e}")
            chart_b64_uris.append("")
            query_results.append("(エラーにより結果なし)")
            continue

        # プランの仮インサイトをプレビュー表示
        st.markdown(f"**示唆:** {step.insight}")
        for bp in step.bullet_points:
            st.markdown(f"- {bp}")

        if i < len(plan.analyses) - 1:
            st.divider()

    # 提言
    st.divider()
    st.subheader("提言")
    for j, rec in enumerate(plan.recommendations, 1):
        st.markdown(f"{j}. {rec}")

    # 4c. LLM でスライド HTML を一括生成
    st.divider()
    with st.spinner("スライド HTML を生成中..."):
        raw_html = generate_slide_html(plan, chart_b64_uris, query_results)

    # コードフェンス除去
    raw_html = re.sub(r"^```html\s*\n?", "", raw_html.strip())
    raw_html = re.sub(r"\n?```\s*$", "", raw_html.strip())

    # プレースホルダー置換
    for i, uri in enumerate(chart_b64_uris, 1):
        if uri:
            raw_html = raw_html.replace(f"{{{{CHART_{i}}}}}", uri)

    # 残存プレースホルダー検出
    remaining = re.findall(r"\{\{CHART_\d+\}\}", raw_html)
    if remaining:
        st.warning(f"未置換のチャートプレースホルダーがあります: {', '.join(remaining)}")

    slide_html = raw_html

    # HTML プレビュー表示
    st.subheader("スライドプレビュー")
    components.html(slide_html, height=760, scrolling=True)

    # ダウンロードボタン
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            label="HTML をダウンロード",
            data=slide_html,
            file_name="sales_report.html",
            mime="text/html",
            icon=":material/download:",
        )
    with col2:
        try:
            with st.spinner("PDF を生成中..."):
                pdf_bytes = html_to_pdf(slide_html)
            st.download_button(
                label="PDF をダウンロード",
                data=pdf_bytes,
                file_name="sales_report.pdf",
                mime="application/pdf",
                type="primary",
                icon=":material/download:",
            )
        except Exception as e:
            st.error(f"PDF 生成に失敗しました: {e}")
            st.caption("HTML ダウンロードをご利用ください。")
