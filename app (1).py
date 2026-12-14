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



# Yeni BursaKart API: yalnız normal HTTPS GET istekleri.
# HAR içindeki çerezler, güvenlik tokenları ve doğrulama bilgileri kullanılmaz.
class ApiError(Exception):
    pass

def api_get(path):
    try:
        r = requests.get(API_BASE + path, headers={"Accept": "application/json"}, timeout=(8, 15))
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, dict):
            raise ApiError("Beklenmeyen API yanıtı.")
        if data.get("statusCode", 200) != 200:
            raise ApiError(f"API durum kodu: {data['statusCode']}")
        return data
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        raise ApiError(f"HTTP {code}: BursaKart isteği kabul etmedi veya servis kullanılamıyor.") from e
    except (requests.exceptions.RequestException, ValueError) as e:
        raise ApiError(f"BursaKart bağlantısı/yanıtı: {type(e).__name__}: {e}") from e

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

def parse_overview(data):
    if data.get("ready") is False or not isinstance(data.get("vehicles"), list):
        raise ApiError("Genel araç verisi hazır değil veya yanıt formatı değişmiş.")
    rows = []
    for v in data["vehicles"]:
        p = coords(v.get("lat"), v.get("lon"))
        if not p or not v.get("plate"):
            continue
        rows.append(dict(plaka=str(v["plate"]), hatkodu=str(v.get("routeCode") or ""),
                         enlem=p[0], boylam=p[1], hiz=None, gunlukYolcu=None,
                         seferYolcu=None, yon=None, editDate=None,
                         kaynakZamani=data.get("generatedUtc"), vehicleId=v.get("key")))
    return rows

def parse_details(data):
    values = data.get("result", {}).get("routeVehicles")
    if not isinstance(values, list):
        raise ApiError("Araç detay yanıtı beklenen formatta değil.")
    rows = []
    for v in values:
        try:
            geo = v.get("geom")
            geo = json.loads(geo) if isinstance(geo, str) else geo
            lon, lat = geo["coordinates"][:2]
        except (ValueError, TypeError, KeyError, IndexError):
            continue
        p = coords(lat, lon)
        if not p or not v.get("licencePlate"):
            continue
        rows.append(dict(plaka=str(v["licencePlate"]), hatkodu=str(v.get("routeCode") or ""),
                         enlem=p[0], boylam=p[1], hiz=v.get("speed"), gunlukYolcu=None,
                         seferYolcu=None, yon=v.get("directionTypeTitle"), editDate=v.get("editDate"),
                         kaynakZamani=None, vehicleId=v.get("vehicleId")))
    return rows

def unique(rows):
    out = {}
    for row in rows:
        key = plate_key(row['plaka'])
        if key not in out or str(row.get('editDate') or '') > str(out[key].get('editDate') or ''):
            out[key] = row
    return sorted(out.values(), key=lambda x: plate_key(x['plaka']))

@st.cache_data(ttl=30, show_spinner=False)
def overview():
    return unique(parse_overview(api_get("/overview/vehicles")))

@st.cache_data(ttl=3600, show_spinner=False)
def routes():
    data = api_get("/routes").get("result", {}).get("routes")
    if not isinstance(data, list):
        raise ApiError("Hat listesi alınamadı.")
    return data

@st.cache_data(ttl=3600, show_spinner=False)
def variants(route_id):
    data = api_get(f"/variants/{int(route_id)}").get("result", {}).get("route")
    if not isinstance(data, list):
        raise ApiError("Güzergâh listesi alınamadı.")
    return [v for route in data for v in route.get("routeVariants", [])]

@st.cache_data(ttl=30, show_spinner=False)
def variant_vehicles(variant_id):
    return parse_details(api_get(f"/vehicles/{int(variant_id)}"))

def route_detail(code):
    matches = [r for r in routes() if norm(r.get('routeCode')) == norm(code)]
    if not matches:
        return [], ["Hat, resmî hat listesinde bulunamadı."]
    result, errors = [], []
    for route in matches:
        for variant in variants(route['id']):
            try:
                result.extend(variant_vehicles(variant['id']))
            except ApiError as e:
                errors.append(str(e))
                # Sunucu reddi/yoğunluğunda diğer varyantlara istek yağdırma.
                return unique(result), errors
    return unique(result), errors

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

# Eski hat grupları korunmuştur; yolcu karşılaştırmaları veri yokken hesaplanmaz.
GROUPS = [(['6F', '6FD'], '6F & 6FD'), (['B32', 'B32A'], 'B32 & B32A'), (['1T', '1TG', '1TK'], '1T & 1TG & 1TK'), (['B39', 'B39K'], 'B39 & B39K'), (['B31', 'B31A'], 'B31 & B31A'), (['B35K1', 'B35K2'], 'B35K1 & B35K2'), (['B3', 'B3K'], 'B3 & B3K'), (['B33A', 'B33K'], 'B33A & B33K'), (['H3', 'H3B', 'H3D'], 'H3 & H3B & H3D'), (['B20A', 'B20C'], 'B20A & B20C'), (['14L2', '14L3'], '14L2 & 14L3'), (['B36', 'B36M'], 'B36 & B36M'), (['B25', 'B25Y'], 'B25 & B25Y')]

def fleet_table(snapshot, codes, merge=False):
    count = {norm(code): set() for code in codes}
    for bus in snapshot:
        k = norm(bus['hatkodu'])
        if k in count:
            count[k].add(plate_key(bus['plaka']))
    out = []
    hidden = set()
    if merge:
        for parts,label in GROUPS:
            keys = [norm(p) for p in parts if norm(p) in count]
            if not keys:
                continue
            total = set().union(*(count[k] for k in keys))
            out.append({'Hat':label,'Aktif araç':len(total),'Yolcu':'—'})
            for part in parts:
                if norm(part) in count:
                    out.append({'Hat':'↳ '+part,'Aktif araç':len(count[norm(part)]),'Yolcu':'—'})
                    hidden.add(norm(part))
    out.extend({'Hat':code,'Aktif araç':len(count[norm(code)]),'Yolcu':'—'} for code in codes if norm(code) not in hidden)
    total = len(set().union(*count.values())) if count else 0
    return total,out

# --- ARAYÜZ ---
st.title('🚌 Cntooturk Takip Sistemi')
st.caption('Yeni BursaKart API | 30 sn veri önbelleği | İstek üzerine güncelleme')
st.info('Yeni API yolcu sayısı sunmuyor. — işareti veri yok anlamındadır, sıfır değildir.')
st.link_button('Resmî BursaKart araç takip sayfası', 'https://bursakart.com.tr/wheremybus')
if 'query' not in st.session_state:
    st.session_state.query = ''
if 'selected_bus' not in st.session_state:
    st.session_state.selected_bus = None
if 'fleet_snapshot' not in st.session_state:
    st.session_state.fleet_snapshot = None

live, fleet = st.tabs(['📍 CANLI TAKİP','📊 ÖHO HAT VERİLERİ'])
with live:
    with st.form('search_form'):
        a,b = st.columns([3,1])
        q = a.text_input('Hat veya plaka', placeholder='B/38, 6/E, B12, 16 M 10076')
        submit = b.form_submit_button('SORGULA', type='primary')
    if submit:
        st.session_state.query = q.strip()
        st.session_state.selected_bus = None
    refresh = st.button('🔄 Sorguyu güncelle')
    if refresh:
        # TTL nedeniyle 30 saniye içinde gereksiz yeni istek gönderilmez.
        st.session_state.selected_bus = st.session_state.selected_bus
    selected = st.session_state.selected_bus
    query = selected['plaka'] if selected else st.session_state.query
    if selected and st.button('⬅️ Listeye dön'):
        st.session_state.selected_bus = None
        st.rerun()
    if query:
        try:
            with st.spinner('BursaKart verileri alınıyor...'):
                plate_search = bool(selected) or is_plate(query)
                if plate_search:
                    rows = [v for v in overview() if plate_key(v['plaka']) == plate_key(query)]
                    if rows and rows[0]['hatkodu']:
                        try:
                            details, errors = route_detail(rows[0]['hatkodu'])
                            match = next((v for v in details if plate_key(v['plaka']) == plate_key(query)), None)
                            if match:
                                rows = [match]
                            if errors:
                                st.warning('Araç detayları kısmen alınamadı; genel konum gösteriliyor.')
                        except ApiError:
                            st.warning('Hız/yön bilgisi alınamadı; genel konum gösteriliyor.')
                    if rows:
                        vehicle_detail(rows[0])
                    else:
                        st.warning('Plaka mevcut genel araç listesinde bulunamadı; servis dışı araçlar listelenmeyebilir.')
                elif norm(query) in ('0','3','SERVİSDIŞI','HATSEÇİLMEMİŞ'):
                    st.warning('Yeni API servis dışı araçları güvenilir şekilde ayrı listelemiyor.')
                else:
                    # Hız için hat detayları; başarısız olursa yalnız genel konum verisi.
                    errors = []
                    try:
                        rows, errors = route_detail(query)
                    except ApiError as e:
                        rows, errors = [], [str(e)]
                    if errors or not rows:
                        try:
                            general = [v for v in overview() if norm(v['hatkodu']) == norm(query)]
                            existing = {plate_key(v['plaka']) for v in rows}
                            rows = unique(rows + [v for v in general if plate_key(v['plaka']) not in existing])
                            if errors:
                                st.warning('Hat detayları tam alınamadı; genel araç listesi de kontrol edildi.')
                        except ApiError as e:
                            if not rows:
                                raise ApiError('Hat ve genel liste alınamadı. ' + str(e)) from e
                            st.warning('Kısmi sonuç: bazı güzergâhlar alınamadı.')
                    st.subheader(f'Hat: {query.upper()}')
                    a,b = st.columns(2)
                    metric(a,'TOPLAM YOLCU','—')
                    metric(b,'LİSTELENEN ARAÇ',len(rows))
                    if rows:
                        vehicle_table(rows)
                    else:
                        st.warning('Başarılı yanıtta bu hat için listelenen araç bulunamadı.')
        except ApiError as e:
            print(f'API HATASI: {e}', flush=True)
            show_error(e)

with fleet:
    st.subheader('ÖHO Filo Verileri')
    st.caption('Batı ve Doğu hatları tek genel araç listesi üzerinden hesaplanır. Yolcu verisi mevcut değil.')
    if st.button('🔄 Tüm Verileri Yükle / Güncelle', type='primary', use_container_width=True):
        try:
            st.session_state.fleet_snapshot = overview()
            st.session_state.fleet_time = datetime.now(timezone.utc).isoformat()
        except ApiError as e:
            st.session_state.fleet_snapshot = None
            show_error(e)
    snapshot = st.session_state.fleet_snapshot
    if snapshot is not None:
        bat,total_b = fleet_table(snapshot,OHO_BATI,True)
        dog,total_d = fleet_table(snapshot,OHO_DOGU)
        a,b = st.columns(2)
        metric(a,'ÖHO BATI AKTİF ARAÇ',bat)
        metric(b,'ÖHO DOĞU AKTİF ARAÇ',dog)
        st.caption('Son başarılı sorgu: '+fmt_time(st.session_state.get('fleet_time'))+' (önbellek en fazla 30 sn)')
        with st.expander('ÖHO BATI HATLARI', expanded=True):
            st.dataframe(pd.DataFrame(total_b), hide_index=True, use_container_width=True)
        with st.expander('ÖHO DOĞU HATLARI', expanded=True):
            st.dataframe(pd.DataFrame(total_d), hide_index=True, use_container_width=True)
