# マルマルとソッデの冒険

軽量・小説風UIのStreamlitアプリ。Gemini（Google Generative AI）を使用予定。初回は冒頭文の表示のみ。

## ローカル実行

```bash
pip install -r requirements.txt
streamlit run app.py
```

## APIキー設定

- ローカル: プロジェクト直下に `.env` を置き、`GEMINI_API_KEY=...` を設定
- Streamlit Community Cloud: `Settings > Secrets` に `GEMINI_API_KEY` を登録（推奨）

アプリは `st.secrets` を優先し、無ければ `.env` を読み込みます。

## パフォーマンス方針

- 重い処理は `@st.cache_data` / `@st.cache_resource` を必須適用
- LLM初期化は遅延 + キャッシュ。起動時には呼びません
- データは必要な分のみ読み込む（現状は静的テキストのみ）

