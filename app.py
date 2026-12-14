import streamlit as st
import requests
import pandas as pd
import folium
from streamlit_folium import st_folium
import re
import json
from datetime import datetime, timezone
from html import escape

st.set_page_config(page_title="Cntooturk Takip Sistemi", page_icon="🚌", layout="centered")
API_BASE = "https://bursakart.com.tr/api/wheremybus"

# Manuel, tek istekli alternatif API bağlantı testi.
if st.sidebar.button("Otobüs Nerede API Testi"):
    try:
        test = requests.get(
            "https://otobusnerede.com/api/routes/B16A/buses",
            params={"direction": 0},
            headers={"x-kentkart-region": "116"},
            timeout=15,
        )
        st.sidebar.write(f"HTTP KODU: {test.status_code}")
        print(f"OTOBUS NEREDE HTTP KODU: {test.status_code}", flush=True)
        if test.status_code == 200:
            data = test.json()
            buses = data.get("buses", [])
            st.sidebar.success(f"Dönen araç sayısı: {len(buses)}")
        else:
            st.sidebar.warning("Test isteği başarılı olmadı.")
    except (requests.exceptions.RequestException, ValueError) as e:
        st.sidebar.error(f"Bağlantı/yanıt hatası: {e}")
        print(f"OTOBUS NEREDE TEST HATASI: {e}", flush=True)


# --- CSS TASARIM ---
st.markdown("""
    <style>
        .block-container { padding-top: 0.5rem; padding-bottom: 1rem; }
        [data-testid="column"] { padding: 0px !important; margin: 0px !important; }
        
        .stButton button {
            height: 24px !important;
            min_height: 24px !important;
            width: 100% !important;
            padding: 0px !important;
            font-size: 11px !important;
            margin: 4px 0px !important;
            line-height: 24px !important;
            background-color: #2b2b2b; 
            color: #e0e0e0;
            border: 1px solid #444;
        }
        .stButton button:hover { border-color: #ff4b4b; color: #ff4b4b; }
        
        .stLinkButton a {
            height: 24px !important;
            min_height: 24px !important;
            width: 100% !important;
            font-size: 11px !important;
            padding: 0px !important;
            margin: 4px 0px !important;
            display: flex; justify-content: center; align-items: center;
            line-height: 24px !important;
            background-color: #2b2b2b;
            color: #e0e0e0 !important;
            border: 1px solid #444;
        }

        .metric-card {
            background-color: #1e1e1e;
            border: 1px solid #333;
            border-radius: 8px;
            padding: 10px 5px;
            text-align: center;
            margin: 0px 2px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }
        .metric-title {
            color: #aaaaaa;
            font-size: 11px;
            text-transform: uppercase;
            font-weight: bold;
            margin-bottom: 2px;
        }
        .metric-value {
            color: #ffffff;
            font-size: 24px;
            font-weight: 800;
            margin: 0;
            line-height: 1.2;
        }

        .info-box {
            background-color: #262730;
            border-left: 5px solid #00bc8c;
