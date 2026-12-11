import os
import pandas as pd
import plotly.express as px
import streamlit as st
from anthropic import Anthropic

st.set_page_config(page_title="Dashboard Penjualan", page_icon="📊", layout="wide")

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv("data/penjualan.csv", parse_dates=["Transaction_Date"])
    return df


def rp(x: float) -> str:
    return "Rp {:,.0f}".format(x).replace(",", ".")


def get_api_key() -> str:
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY", "")
    except Exception:
        key = ""
    return key or os.getenv("ANTHROPIC_API_KEY", "")


df = load_data()

# ---------------- Sidebar: filter ----------------
st.sidebar.header("Filter")
tmin, tmax = df.Transaction_Date.min().date(), df.Transaction_Date.max().date()
rentang = st.sidebar.date_input("Tanggal", (tmin, tmax), min_value=tmin, max_value=tmax)


def multi(label, col):
    opts = sorted(df[col].dropna().unique())
    return st.sidebar.multiselect(label, opts, default=opts)


kota = multi("Kota", "City")
kategori = multi("Kategori", "Category")
sales = multi("Salesperson", "Salesperson")
bayar = multi("Metode Pembayaran", "Payment_Method")
tipe = multi("Tipe Pelanggan", "Customer_Type")

f = df[
    df.City.isin(kota)
    & df.Category.isin(kategori)
    & df.Salesperson.isin(sales)
    & df.Payment_Method.isin(bayar)
    & df.Customer_Type.isin(tipe)
]
if isinstance(rentang, tuple) and len(rentang) == 2:
    f = f[(f.Transaction_Date.dt.date >= rentang[0]) & (f.Transaction_Date.dt.date <= rentang[1])]

# ---------------- Sidebar: API key chatbot ----------------
st.sidebar.divider()
st.sidebar.header("Chatbot API")
api_key = get_api_key()
if not api_key:
    api_key = st.sidebar.text_input("Anthropic API Key", type="password", help="Atau set ANTHROPIC_API_KEY di secrets/env.")

# ---------------- Tabs ----------------
st.title("📊 Dashboard Penjualan")
tab_dash, tab_chat = st.tabs(["Dashboard", "💬 Chatbot"])

with tab_dash:
    if f.empty:
        st.warning("Tidak ada data untuk filter ini.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Penjualan", rp(f.Total_Sales.sum()))
        c2.metric("Jumlah Transaksi", f"{len(f)}")
        c3.metric("Total Unit Terjual", f"{int(f.Quantity.sum())}")
        c4.metric("Rata-rata / Transaksi", rp(f.Total_Sales.mean()))

        a, b = st.columns(2)
        harian = f.groupby("Transaction_Date", as_index=False).Total_Sales.sum()
        a.plotly_chart(px.line(harian, x="Transaction_Date", y="Total_Sales", markers=True,
                               title="Tren Penjualan Harian"), width="stretch")
        kat = f.groupby("Category", as_index=False).Total_Sales.sum()
        b.plotly_chart(px.pie(kat, names="Category", values="Total_Sales", hole=0.45,
                              title="Porsi Penjualan per Kategori"), width="stretch")

        a, b = st.columns(2)
        kt = f.groupby("City", as_index=False).Total_Sales.sum().sort_values("Total_Sales")
        a.plotly_chart(px.bar(kt, x="Total_Sales", y="City", orientation="h",
                              title="Penjualan per Kota"), width="stretch")
        sp = f.groupby("Salesperson", as_index=False).Total_Sales.sum().sort_values("Total_Sales")
        b.plotly_chart(px.bar(sp, x="Total_Sales", y="Salesperson", orientation="h",
                              title="Penjualan per Salesperson"), width="stretch")

        a, b = st.columns(2)
        pr = f.groupby("Product", as_index=False).Total_Sales.sum().nlargest(10, "Total_Sales").sort_values("Total_Sales")
        a.plotly_chart(px.bar(pr, x="Total_Sales", y="Product", orientation="h",
                              title="Top 10 Produk"), width="stretch")
        pm = f.groupby("Payment_Method", as_index=False).Total_Sales.sum()
        b.plotly_chart(px.bar(pm, x="Payment_Method", y="Total_Sales",
                              title="Penjualan per Metode Pembayaran"), width="stretch")

        with st.expander("Lihat data mentah"):
            st.dataframe(f, width="stretch")
            st.download_button("Unduh CSV", f.to_csv(index=False), "penjualan_filtered.csv", "text/csv")

with tab_chat:
    st.caption("Tanya apa saja tentang data penjualan. Chatbot membaca data sesuai filter di sidebar.")

    def build_system(data: pd.DataFrame) -> str:
        ringkas = {
            "total_penjualan": int(data.Total_Sales.sum()),
            "jumlah_transaksi": len(data),
            "periode": f"{data.Transaction_Date.min().date()} s/d {data.Transaction_Date.max().date()}" if len(data) else "-",
            "per_kategori": data.groupby("Category").Total_Sales.sum().to_dict(),
            "per_kota": data.groupby("City").Total_Sales.sum().to_dict(),
            "per_salesperson": data.groupby("Salesperson").Total_Sales.sum().to_dict(),
            "per_pembayaran": data.groupby("Payment_Method").Total_Sales.sum().to_dict(),
        }
        return (
            "Kamu adalah asisten analis data penjualan. Jawab dalam Bahasa Indonesia, singkat dan akurat, "
            "hanya berdasarkan data di bawah. Jika data tidak cukup, katakan terus terang. "
            "Format rupiah seperti Rp 1.250.000. Catatan kualitas data: beberapa baris punya Quantity/Unit_Price kosong "
            "dan sebagian Total_Sales tidak sama dengan Quantity x Unit_Price.\n\n"
            f"RINGKASAN (sesuai filter): {ringkas}\n\n"
            f"DATA TRANSAKSI (CSV):\n{data.assign(Transaction_Date=data.Transaction_Date.dt.strftime('%Y-%m-%d')).to_csv(index=False)}"
        )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if st.button("🗑️ Hapus percakapan"):
        st.session_state.messages = []
        st.rerun()

    if prompt := st.chat_input("Contoh: Siapa salesperson terbaik dan kenapa?"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            if not api_key:
                st.error("API key belum diisi. Masukkan di sidebar atau set ANTHROPIC_API_KEY.")
            elif f.empty:
                st.warning("Data kosong untuk filter ini.")
            else:
                client = Anthropic(api_key=api_key)

                def stream():
                    with client.messages.stream(
                        model=MODEL,
                        max_tokens=1500,
                        system=build_system(f),
                        messages=st.session_state.messages,
                    ) as s:
                        for t in s.text_stream:
                            yield t

                try:
                    answer = st.write_stream(stream())
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                except Exception as e:
                    st.error(f"Gagal memanggil API: {e}")
