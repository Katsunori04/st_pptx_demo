import duckdb
import pandas as pd


def execute_query(df: pd.DataFrame, sql: str) -> pd.DataFrame:
    """DuckDB で SQL を実行し結果を DataFrame で返す。

    DataFrame は 'sales' テーブルとして登録される。
    """
    conn = duckdb.connect()
    conn.register("sales", df)
    return conn.execute(sql).fetchdf()
