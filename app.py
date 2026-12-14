import streamlit as st
import requests
import pandas as pd
import folium
from streamlit_folium import st_folium
import re
from urllib.parse import quote
from datetime import datetime, timezone
from html import escape

st.set_page_config(page_title="Cntooturk Takip Sistemi", page_icon="🚌", layout="centered")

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
            padding: 10px;
            margin-bottom: 10px;
            color: white;
            border-radius: 4px;
        }

        .address-card {
            background-color: #262730;
            border-left: 5px solid #ff4b4b;
            padding: 12px;
            margin: 15px 0px;
            border-radius: 4px;
            color: #e0e0e0;
            font-size: 14px;
            font-weight: 500;
            display: flex; align-items: center;
        }
        
        .note-card {
            background-color: #3e2a00;
            border-left: 5px solid #ffc107;
            color: #e0e0e0;
            padding: 12px;
            margin-top: 20px;
            margin-bottom: 10px;
            border-radius: 4px;
            font-size: 12px;
            line-height: 1.5;
        }
        
        .oho-note {
            background-color: #1a2a3a;
            border-left: 5px solid #3498db;
            color: #e0e0e0;
            padding: 12px;
            margin-bottom: 15px;
            border-radius: 4px;
            font-size: 12px;
            line-height: 1.5;
        }
        
        .type-summary-card {
            background-color: #1e1e1e;
            border: 1px solid #444;
            border-left: 4px solid #f39c12;
            padding: 12px;
            border-radius: 5px;
            margin-bottom: 15px;
        }

        .table-header {
            font-size: 11px;
            font-weight: bold;
            color: #ff4b4b;
            margin-bottom: 4px;
            text-align: center;
            display: block;
        }

        hr { margin: 2px 0px !important; border-top: 1px solid #333; }
        p { margin: 0px !important; font-size: 13px; color: #ccc; }
        
        .stTabs [data-baseweb="tab-list"] {
            gap: 10px;
        }
        .stTabs [data-baseweb="tab"] {
            height: 40px;
            white-space: pre-wrap;
            background-color: #1e1e1e;
            border-radius: 4px 4px 0px 0px;
            padding: 10px 20px;
        }
        .stTabs [aria-selected="true"] {
            background-color: #ff4b4b !important;
            color: white !important;
        }
    </style>
""", unsafe_allow_html=True)


# --- HAT LİSTELERİ ---
TUM_HATLAR = [
    "1A", "1C", "1D", "1GY", "1H", "1K", "1M", "1MB", "1SY", "1T", "1TG", "1TK", 
    "2B", "2BT", "2C", "2E", "2G1", "2G2", "2GH", "2GK", "2GM", "2GY", "2K", "2KÇ", 
    "2M", "2MU", "2U", "3C", "3G", "3İ", "3MU", "3P", "4A", "4B", "4G", "4İ", 
    "5A", "5B", "5E", "5G", "6A", "6E", "6F", "6F1", "6F2", "6FD", "6K1", "7A", 
    "7B", "7C", "7S", "8L", "9D", "9M", "9PA", "14F", "14L", "14L2", "14L3", "14N", 
    "14U", "15", "15A", "15B", "15D", "15H", "16A", "16İ", "16S", "17A", "17B", 
    "17C", "17D", "17E", "17F", "17H", "17M", "17S", "17Y", "18", "18B", "18İ", 
    "18Y", "19A", "19B", "19C", "19D", "19E", "19İ", "20", "20A", "21", "21C", 
    "21CK", "22C", "23", "23A", "24B", "24D", "25", "25A", "25B", "25D", "27A", 
    "28", "28A", "29A", "30", "31A", "35B", "35C", "35E1", "35E2", "35G", "35H", 
    "35L", "35R", "35S", "35SE", "35U", "36", "36A", "37", "38", "38B", "38B2", "38D", 
    "38D2", "38G", "40H", "43A", "43D", "43H", "43HB", "60B", "60K",
    "B1", "B1B", "B2", "B2A", "B2C", "B2D", "B2K", "B3", "B3K", "B4", "B5", "B6", 
    "B7", "B8", "B9", "B10", "B10K", "B12", "B13", "B15", "B15C", "B16A", "B16B", 
    "B17", "B17A", "B17B", "B20A", "B20B", "B20C", "B20D", "B20G", "B22", "B22K", 
    "B24", "B25", "B25Y", "B27", "B29", "B30", "B31", "B31A", "B32", "B32A", "B33", "B33A", 
    "B33G", "B33H", "B33K", "B33M", "B34", "B34U", "B35", "B35K1", "B35K2", "B35M", 
    "B36", "B36A", "B36C", "B36M", "B36U", "B37", "B38", "B39", "B39K", "B40", 
    "B41B", "B41C", "B42A", "B43", "B44B", "B46", 
    "91", "91G", "92", "92B", "93", "93E", "94", "95", "95A", "95B", "96", "97", 
    "97A", "97B", "97F", "97G", "98", "98E", "99", "101", "102", "103", "103A", 
    "104", "105", "111A", "111B", "112", "112A", "113", "113A", "114", "114A", 
    "115", "116", "116C", "117", "118A", "119", "119A", "120", "130", "131", 
    "132", "132İ", "133", "134", "134F", "135", "135H", "136", "137", "139", 
    "140", "401", "501", "601", "601U", "610", "610H", "611", "612", "612T", 
    "613", "614", "615", "616", "616H", "617", "617H", "618", "619", "620", 
    "620K", "621", "622", "623", "630", "631", "632", "642", "675", "741M", 
    "755B", "772", "801", "811", "811D", "812S", "812T", "813C", "813D", "813H", 
    "814", "815", "816", "817", "817TK", "818", "818H", "820", "901", "903", 
    "911A", "912", "913", "914", "914A", "991", "992", "D1", "D1A", "D1B", 
    "D2", "D2A", "D2B", "D3", "D4", "D4A", "D5", "D6", "D6A", "D7", "D7A", 
    "D8", "D8A", "D9", "D10", "D11", "D11A", "D11B", "D12", "D12A", "D12E", 
    "D12H", "D12R", "D12Y", "D13", "D13A", "D14", "D14A", "D15", "D16", "D16A", 
    "D16B", "D17", "D17B", "D18", "D19", "D20", "D21", "D22", "D23", "D24", 
    "D24E", "D25", "D26", "E2", "E12", "E13", "F1", "F3", "G1", "G2", "G3", 
    "G4S", "G4T", "G5", "G6", "G7", "G8", "H1", "H2", "H3", "H3B", "H3D", "H4", 
    "S1", "S2"
]

OHO_BATI = ["1C", "1T", "1TG", "1TK", "2B", "2BT", "2E", "B2", "B3", "B3K", "B4", "B5", "6F", "6FD", "6E", "6A", "6K1", "B8", "8L", "9D", "9M", "9PA", "B9", "B10", "B10K", "B12", "B13", "14L", "14L2", "14L3", "14N", "14F", "B16A", "B16B", "B17", "B17B", "B17A", "B20A", "B20B", "B20C", "B20D", "B24", "B25", "B25Y", "B27", "B29", "B31", "B31A", "B32", "B32A", "B33", "B33H", "B33A", "B33K", "B34", "B34U", "B35K1", "B35K2", "35H", "35L", "B36", "B36M", "B36C", "B36A", "B36U", "B38", "B39", "B39K", "B40", "40H", "B41B", "B41C", "B42A", "B43", "43A", "B44B", "B46", "97A", "H2", "H3", "H3B", "H3D", "6F1", "6F2", "B20G"]
OHO_DOGU = ["19B", "19D", "19İ", "D1B", "20", "20A", "21", "23", "23A", "24B", "24D", "27A", "28A"]

# --- OTOBÜS TİPLERİ LİSTESİ ---
SIRKET_HATLARI = ["6E", "6A", "97A"]
OTOBUS_12M_HATLARI = ["1T", "1TG", "1TK", "6F", "6FD", "6K1", "8L", "9D", "B24", "B25", "B25Y", "B40", "40H", "B41B", "B41C", "B42A", "43A", "B44B", "H2", "35L"]
DOGU_MIKROBUS_HATLARI = ["19D", "24D", "27A", "28A"]



class ApiError(Exception):
    pass

def norm(value):
    return re.sub(r"[^0-9A-ZİÇĞÖŞÜ]", "", str(value or "").replace("i", "İ").replace("ı", "I").upper())

def plate_key(value):
    return norm(value).replace("İ", "I")

def is_plate(value):
    return bool(re.fullmatch(r"[0-9]{2}[A-Z]{1,3}[0-9]{2,5}", plate_key(value)))

def coords(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
        if -90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon):
            return lat, lon
    except (ValueError, TypeError):
        pass
    return None

def unique(rows):
    out = {}
    for row in rows:
        key = plate_key(row['plaka'])
        if key not in out or str(row.get('editDate') or '') > str(out[key].get('editDate') or ''):
            out[key] = row
    return sorted(out.values(), key=lambda x: plate_key(x['plaka']))

def fmt_time(value):
    if not value:
        return "Bilinmiyor"
    try:
        from zoneinfo import ZoneInfo
        return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(ZoneInfo('Europe/Istanbul')).strftime('%d.%m.%Y %H:%M:%S')
    except (ValueError, TypeError):
        return "Bilinmiyor"

def show_error(error):
    st.error(str(error))
    st.caption("Bağlantı hatası, sıfır araç anlamına gelmez. Erişim engeli varsa yetkili API bağlantısı gerekir.")

def metric(col, title, value):
    col.markdown(f'<div class="metric-card"><div class="metric-title">{escape(str(title))}</div><div class="metric-value">{escape(str(value))}</div></div>', unsafe_allow_html=True)

def open_vehicle(bus):
    st.session_state.selected_bus = bus
    st.rerun()

def vehicle_table(rows):
    cols = st.columns([2.1, 1.0, 1.1, 1.0, 1.0])
    for col, label in zip(cols, ['PLAKA', 'HIZ', 'YOLCU', 'KONUM', 'İZLE']):
        col.markdown(f"<span class='table-header'>{label}</span>", unsafe_allow_html=True)
    for i, bus in enumerate(rows):
        a,b,c,d,e = st.columns([2.1, 1.0, 1.1, 1.0, 1.0])
        a.write(f"**{bus['plaka']}**")
        b.write('—' if bus['hiz'] is None else str(bus['hiz']))
        c.write('—')
        d.link_button('📍', f"https://www.google.com/maps?q={bus['enlem']},{bus['boylam']}")
        if e.button('▶️', key=f"vehicle_{i}_{plate_key(bus['plaka'])}"):
            open_vehicle(bus)
        st.divider()

def vehicle_detail(bus):
    st.subheader(bus['plaka'])
    a,b,c,d = st.columns(4)
    metric(a, 'HAT', bus['hatkodu'] or '—')
    metric(b, 'HIZ', '—' if bus['hiz'] is None else f"{bus['hiz']} km/sa")
    metric(c, 'ANLIK YOLCU', '—')
    metric(d, 'GÜNLÜK YOLCU', '—')
    st.caption(f"Yön: {bus.get('yon') or 'Bilinmiyor'} | GPS: {fmt_time(bus.get('editDate'))} | Liste zamanı: {fmt_time(bus.get('kaynakZamani'))}")
    lat, lon = bus['enlem'], bus['boylam']
    a,b = st.columns(2)
    a.link_button('Google Haritalar', f'https://www.google.com/maps?q={lat},{lon}', use_container_width=True)
    b.link_button('Yandex Haritalar', f'https://yandex.com.tr/harita/?text={lat},{lon}', use_container_width=True)
    m = folium.Map(location=[lat,lon], zoom_start=15)
    folium.Marker([lat,lon], tooltip=escape(bus['plaka']), icon=folium.Icon(color='red', icon='bus', prefix='fa')).add_to(m)
    st_folium(m, width=700, height=350, key='vehicle_map')

# Alternatif sağlayıcı: yalnız açıkça yetkilendirilmiş kullanım için.
# Varsayılan kapalıdır; kimlik, çerez veya erişim kontrolü taklidi yapılmaz.
@st.cache_data(ttl=60, show_spinner=False)
def alternative_direction(code, direction):
    try:
        r = requests.get(
            "https://otobusnerede.com/api/routes/" + quote(code, safe="") + "/buses",
            params={"direction": direction},
            headers={"x-kentkart-region": "116", "Accept": "application/json"},
            timeout=(8, 15),
        )
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, dict) or not isinstance(data.get("buses"), list):
            raise ApiError("Beklenmeyen alternatif API yanıtı.")
        if data["buses"] and not any(isinstance(v, dict) and v.get("plateNumber") and coords(v.get("lat"),v.get("lng")) for v in data["buses"]):
            raise ApiError("Yanıtta geçerli plaka ve konum bulunamadı.")
        rows = []
        for v in data["buses"]:
            if not isinstance(v, dict):
                continue
            p = coords(v.get("lat"), v.get("lng"))
            if not p or not v.get("plateNumber"):
                continue
            rows.append(dict(plaka=str(v["plateNumber"]), hatkodu=code,
                             enlem=p[0], boylam=p[1], hiz=None, gunlukYolcu=None,
                             seferYolcu=None, yon="Gidiş" if direction == 0 else "Dönüş",
                             editDate=None, kaynakZamani=None, vehicleId=v.get("busId"),
                             stopId=v.get("stopId")))
        return rows
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else "?"
        raise ApiError(f"Alternatif sağlayıcı HTTP {status}: sorgu durduruldu.") from e
    except (requests.exceptions.RequestException, ValueError) as e:
        raise ApiError(f"Alternatif sağlayıcı bağlantı/yanıt hatası: {type(e).__name__}") from e


def alternative_ui():
    st.title("🚌 Cntooturk Takip Sistemi")
    st.caption("Veri kaynağı: Otobüs Nerede | 60 sn önbellek | Manuel sorgu")
    st.info("Yolcu ve hız verisi sunulmuyor. Plaka filtresi yalnız seçilen hattaki araçlara uygulanır. Genel filo taraması bu kaynakta kapalıdır.")
    with st.form("alternate_route_form"):
        code = st.text_input("Hat numarası", placeholder="B16A, B/38, 6/E")
        plate = st.text_input("Plaka filtresi (isteğe bağlı)")
        go = st.form_submit_button("SORGULA", type="primary")
    if go:
        st.session_state.alt_result = None
        code = norm(code)
        if not code or not re.fullmatch(r"[0-9A-ZİÇĞÖŞÜ]{1,12}", code):
            st.error("Geçerli hat numarası girin.")
        else:
            try:
                with st.spinner("Hat araçları alınıyor..."):
                    first = alternative_direction(code, 0)
                    second = alternative_direction(code, 1)
                st.session_state.alt_result = (code, unique(first + second), plate, datetime.now(timezone.utc).isoformat(), len(first), len(second))
            except ApiError as e:
                show_error(e)
    result = st.session_state.get("alt_result")
    if result is not None:
        code, rows, plate, timestamp, n0, n1 = result
        st.subheader(f"Hat: {code}")
        a,b = st.columns(2)
        metric(a,"LİSTELENEN ARAÇ",len(rows))
        metric(b,"TOPLAM YOLCU","—")
        st.caption(f"Gidiş: {n0} | Dönüş: {n1} | Mükerrer plakalar toplamdan çıkarıldı.")
        st.caption("Sorgu zamanı: " + fmt_time(timestamp) + " (yanıt 60 sn önbellekten gelebilir; GPS zamanı bilinmiyor)")
        visible = [v for v in rows if not plate.strip() or plate_key(v["plaka"]) == plate_key(plate)]
        if not visible:
            st.warning("Başarılı yanıtta filtreye uygun araç bulunamadı.")
        else:
            st.dataframe(pd.DataFrame([{"Plaka":v["plaka"],"Yön":v["yon"],"Durak ID":v.get("stopId"),"Hız":"—","Yolcu":"—"} for v in visible]),hide_index=True,use_container_width=True)
            selected_plate = st.selectbox("Haritada gösterilecek araç", [v["plaka"] for v in visible], key="alt_vehicle_select")
            vehicle_detail(next(v for v in visible if v["plaka"] == selected_plate))

# Tek veri kaynağı: Otobüs Nerede. Yetki yoksa başka sunucuya istek atılmaz.
try:
    alt_enabled = st.secrets.get("OTOBUSNEREDE_AUTHORIZED", False) is True
except Exception:
    alt_enabled = False

if not alt_enabled:
    st.title("🚌 Cntooturk Takip Sistemi")
    st.caption("Veri kaynağı: Otobüs Nerede")
    st.warning("Veri sağlayıcısının kullanım izni bekleniyor. Yetkilendirme tamamlanmadan sorgu gönderilmez.")
    st.stop()

alternative_ui()
