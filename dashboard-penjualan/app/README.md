# Dashboard Penjualan + Chatbot (Streamlit)

Jalankan lokal:
    pip install -r requirements.txt
    streamlit run app.py

API key chatbot (pilih salah satu):
- `.streamlit/secrets.toml` -> `ANTHROPIC_API_KEY = "sk-ant-..."`
- environment variable `ANTHROPIC_API_KEY`
- atau ketik langsung di sidebar aplikasi

Opsional: `ANTHROPIC_MODEL` untuk mengganti model (default `claude-sonnet-5-5`).

Deploy: Streamlit Community Cloud / Render / Railway (lihat catatan Vercel di chat).
