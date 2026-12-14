import streamlit as st

st.set_page_config(
    page_title="Yolcu Takip Sistemi | Servis Dışı",
    page_icon="🚧",
    layout="centered"
)

st.markdown("""
<style>
.stApp {
    background: #0e1726;
}

header, footer, #MainMenu {
    visibility: hidden;
}

.maintenance {
    text-align: center;
    padding: 65px 15px;
    font-family: Arial, sans-serif;
}

.symbol {
    font-size: 65px;
    margin-bottom: 25px;
}

.system-name {
    color: #94a3b8;
    font-size: 15px;
    letter-spacing: 3px;
    font-weight: bold;
}

.maintenance h1 {
    color: #ffffff;
    font-size: clamp(25px, 5vw, 38px);
    font-weight: 800;
    margin: 20px 0;
}

.description {
    color: #cbd5e1;
    font-size: 17px;
    line-height: 1.8;
}

.status {
    background-color: #322a1b;
    color: #fbbf24;
    padding: 16px;
    border-radius: 10px;
    margin: 30px 0;
    font-weight: bold;
}

.copyright {
    border-top: 1px solid #334155;
    color: #64748b;
    font-size: 12px;
    margin-top: 45px;
    padding-top: 20px;
}
</style>

<div class="maintenance">

    <div class="system-name">
        YOLCU TAKİP SİSTEMİ
    </div>

    <div class="symbol">🚧</div>

    <h1>GEÇİCİ OLARAK SERVİS DIŞIYIZ</h1>

    <div class="description">
        Yolcu Takip Sistemimiz şu anda teknik
        nedenlerden dolayı hizmet verememektedir.
        <br><br>
        Sistemimizi yeniden hizmete sunmak için
        çalışmalarımız devam etmektedir.
    </div>

    <div class="status">
        ◷ Sistem geçici olarak kullanım dışıdır.
    </div>

    <div class="description">
        Anlayışınız için teşekkür ederiz.
    </div>

    <div class="copyright">
        YOLCU TAKİP SİSTEMİ © 2026
    </div>

</div>
""", unsafe_allow_html=True)
