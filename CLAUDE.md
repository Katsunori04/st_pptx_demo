# CLAUDE.md

## プロジェクト概要

StreamlitベースのPPTXデモアプリ。PowerPointファイル(.pptx)を扱うWebアプリケーション。

## 技術スタック

- **言語**: Python 3.13
- **パッケージ管理**: uv
- **Webフレームワーク**: Streamlit (>=1.54.0)
- **仮想環境**: `.venv/` (uv管理)

## プロジェクト構成

```
app.py           # エントリーポイント (st.navigation によるページルーティング)
pages/           # Streamlit マルチページ構成
  home.py        # ホームページ
components/      # 再利用可能なUIコンポーネント
utils/           # ユーティリティ関数
assets/          # 静的アセット
data/            # データファイル
docs/            # 仕様書・ドキュメント・計画・TODO
.streamlit/      # Streamlit設定 (config.toml)
```

## 開発コマンド

```bash
# 依存関係のインストール
uv sync

# アプリの起動
uv run streamlit run app.py

# パッケージの追加
uv add <package-name>
```

## コーディング規約

- ページの追加は `pages/` ディレクトリに `.py` ファイルを作成し、`app.py` の `st.navigation` に登録する
- 再利用可能なUI部品は `components/` に配置する
- ビジネスロジックやヘルパー関数は `utils/` に配置する
- UIテキストは日本語で記述する

## ドキュメント管理

- 仕様書、設計ドキュメント、計画、TODOは `docs/` ディレクトリで一元管理する
- フラット構成とし、`docs/` 直下にMarkdownファイルを配置する
  - 例: `docs/spec.md`, `docs/design.md`, `docs/plan.md`, `docs/todo.md`
- 新機能の開発や大きな変更の前に、まず `docs/` にドキュメントを作成・更新する
- ドキュメントは実装の進行に合わせて更新し、常に最新の状態を保つ
