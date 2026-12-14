import streamlit as st
import requests
import pandas as pd
import folium
from streamlit_folium import st_folium
import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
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
# 14.12.2026 HAR otobüs hatları + önceki kayıtlı hatlar; çevrimdışı liste.
TUM_HATLAR = ['35SE', 'D12Y', '1TG', '630', '631', '632', '635', '4G', 'B3K', '3C', '1T', '18İ', '93E', '15', '17D',
 '19E', '25', '25A', '25B', '98E', '25D', '28', '28A', '29A', '30', '31A', '2U', '43A', 'E13', 'E12',
 'S1', 'S2', '3İ', '4İ', '14U', '36', '36A', '37', 'E2', '35B', '35C', 'B8', '38D', 'F3', 'B33K', 'BTM',
 'B12', 'B4', '43H', '1M', 'B5', '38B', '5G', '2K', '1K', '3G', '60K', 'B6', 'B7', '97G', 'D13A', '38G',
 '38', 'D2', '4A', '4B', '19İ', 'D19', '19A', '5A', '15A', '15B', '16A', '16İ', 'F1', 'D20', '91', '92',
 '93', '94', '95', '96', '97', '91G', '98', 'D1B', 'B17A', 'B16B', 'B13', 'B31', '14F', 'B33H', 'B9',
 'B20B', 'B10', 'B16A', '14N', 'B32', 'B17', 'B36C', 'B38', 'B34', 'B39', '40H', 'B36', 'B27', '1C',
 '18Y', '14L2', 'B33', 'B15', 'B36A', '35H', 'B42A', '6F', '2E', '2B', 'B25', '9M', '2BT', 'B43', '6K1',
 'B41C', 'B40', 'B35K2', '8L', '9D', '9PA', 'B46', 'B1', '14L', '6E', 'B29', '6F2', '43D', 'B24', '92B',
 '6F1', 'B35K1', 'B41B', '1A', 'B44B', 'B20A', 'B36M', 'B36U', '38D2', 'B35', 'B2', '5E', 'H1', 'H2',
 'H3', '95B', '97B', 'H4', '43HB', '6FD', '1MB', '2KÇ', '2MU', 'B32A', 'H3D', 'B33A', '27A', '20A',
 '21C', '20', '23A', '17A', '21', '19D', '23', '22C', '19B', '24D', '19C', 'B35M', '24B', 'B17B', 'G4T',
 '675', '132İ', '18B', 'D13', '99', '15H', 'B30', 'B3', 'D1A', 'D2A', 'D4', '17B', 'D5', '35G', '97A',
 'D6', 'D7', 'D8', 'D15', 'D14', 'D16', '35S', 'D14A', 'G1', 'D22', 'D17', 'D18', 'D9', 'B33M', '35U',
 'D21', 'D16A', '95A', '2M', 'D23', '18', '17Y', 'B33G', 'D10', 'D7A', 'D11', 'D12', '17C', 'D1', 'D6A',
 'D16B', '38B2', '17E', 'D11A', 'D8A', 'D24', 'D25', '17S', 'G2', 'B15C', 'B34U', 'B10K', 'D26', 'D24E',
 'B20C', '35E1', '35E2', 'B20D', 'B20G', 'D4A', 'DSP', 'BSP', 'B2A', '612', '613', '614', '615', '616',
 '616H', '617', '617H', '618', '619', '620', '621', '622', '623', '641', '642', 'B22', '7A', '7B', '7S',
 '7C', 'B22K', '102', '104', '101', '112', '113', '114', '115', '116', '105', '120', '134', '111A',
 '113A', '114A', '118A', '119', '134F', '119A', '111B', '103', '103A', '116C', '131', '132', '130',
 '112A', '117', '133', '136', '135', '137', '135H', '1GY', '1SY', '2GM', '139', '140', '991', '992',
 'B37', 'B37A', '97F', 'G4A', '401', '501', '601', '60B', '601U', 'G4S', 'H3B', '801', '901', '901A',
 '811', '811D', '812T', '813C', '814', '815', '816', '817', '818', '820', '812S', '817TK', '875', '876',
 '875D', '876Y', '813D', '813H', '818H', '912', '914', '914A', '911A', '801B', '1H', 'D12H', '903',
 '755B', '611E', '35R', 'B2C', 'B2D', '17F', '610', '610H', '612T', 'G3', '2G1', '2G2', 'D12A', 'G5',
 '3P', '3MU', '620K', '2GK', 'G6', 'B31A', 'D12E', '17H', 'B39K', '2GY', 'B2K', 'D12R', 'D3', 'G7', 'G8',
 '5B', '16S', 'D11B', '2C', '17M', 'D17B', '1TK', '2GH', '80T', '741M', '1D', '772', 'B1B', '14L3',
 '1TH', 'D13D', '93B', '94B', '35L', '714', '732', 'B16C', '17YE', '2GÇ', '2GA', 'B25Y', '611C', '7SB',
 '801T', '6A', '15D', '21CK', '611', '913', 'D2B']

OHO_BATI = ["1C", "1T", "1TG", "1TK", "2B", "2BT", "2E", "B2", "B3", "B3K", "B4", "B5", "6F", "6FD", "6E", "6A", "6K1", "B8", "8L", "9D", "9M", "9PA", "B9", "B10", "B10K", "B12", "B13", "14L", "14L2", "14L3", "14N", "14F", "B16A", "B16B", "B17", "B17B", "B17A", "B20A", "B20B", "B20C", "B20D", "B24", "B25", "B25Y", "B27", "B29", "B31", "B31A", "B32", "B32A", "B33", "B33H", "B33A", "B33K", "B34", "B34U", "B35K1", "B35K2", "35H", "35L", "B36", "B36M", "B36C", "B36A", "B36U", "B38", "B39", "B39K", "B40", "40H", "B41B", "B41C", "B42A", "B43", "43A", "B44B", "B46", "97A", "H2", "H3", "H3B", "H3D", "6F1", "6F2", "B20G"]
OHO_DOGU = ["19B", "19D", "19İ", "D1B", "20", "20A", "21", "23", "23A", "24B", "24D", "27A", "28A"]

# --- OTOBÜS TİPLERİ LİSTESİ ---
SIRKET_HATLARI = ["6E", "6A", "97A"]
OTOBUS_12M_HATLARI = ["1T", "1TG", "1TK", "6F", "6FD", "6K1", "8L", "9D", "B24", "B25", "B25Y", "B40", "40H", "B41B", "B41C", "B42A", "43A", "B44B", "H2", "35L"]
DOGU_MIKROBUS_HATLARI = ["19D", "24D", "27A", "28A"]



class ApiError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def norm(value):
    return re.sub(r"[^0-9A-ZİÇĞÖŞÜ]", "", str(value or "").replace("i", "İ").replace("ı", "I").upper())

def plate_key(value):
    return norm(value).replace("İ", "I")

def is_plate(value):
    return bool(re.fullmatch(r"16[A-Z]{1,3}[0-9]{2,5}", plate_key(value)))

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

# Tek sağlayıcı. Tüm kullanıcılar için ortak hız sınırı ve önbellek.
# 4 eşzamanlı bağlantı, saniyede en fazla 4 yeni istek (sağlayıcının
# resmi limiti bilinmediğinden 429/403/503 durumunda tarama durur).
MAX_WORKERS = 4
MIN_INTERVAL = 0.25
CACHE_TTL = 60
SPECIAL_ROUTES = ["SERVİS DIŞI", "GÖREVLİ", "HAT SEÇİLMEMİŞ", "HAT DIŞI"]

def route_key(value):
    return norm(value).translate(str.maketrans("İÇĞÖŞÜ", "ICGOSU"))

def route_code(value):
    key = route_key(value)
    for c in SPECIAL_ROUTES + TUM_HATLAR + OHO_BATI + OHO_DOGU:
        if route_key(c) == key:
            return c
    return norm(value)

@st.cache_resource
def shared_state():
    return {"lock": threading.RLock(), "next": 0.0, "blocked_until": 0.0,
            "blocked_status": None, "cache": {}, "last": {},
            "local": threading.local(), "slots": threading.BoundedSemaphore(MAX_WORKERS)}

def provider_get(code, direction, store):
    with store["slots"]:
        # Başlangıçlar arası mesafe; ağ beklerken diğer istekler de çalışabilir.
        with store["lock"]:
            if time.monotonic() < store["blocked_until"]:
                raise ApiError("Sağlayıcı geçici olarak sorguyu durdurdu.", store["blocked_status"])
            delay = store["next"] - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            store["next"] = time.monotonic() + MIN_INTERVAL
        local = store["local"]
        if not hasattr(local, "session"):
            local.session = requests.Session()
            local.session.headers.update({"x-kentkart-region": "116", "Accept": "application/json"})
        r = local.session.get(
            "https://otobusnerede.com/api/routes/" + quote(code, safe="") + "/buses",
            params={"direction": direction}, timeout=(5, 10),
        )
        if r.status_code in (401, 403, 429, 503):
            delay = 60
            try:
                delay = max(delay, int(r.headers.get("Retry-After", "60")))
            except (TypeError, ValueError):
                try:
                    from email.utils import parsedate_to_datetime
                    delay = max(delay, (parsedate_to_datetime(r.headers["Retry-After"]) - datetime.now(timezone.utc)).total_seconds())
                except (KeyError, TypeError, ValueError, OverflowError):
                    pass
            with store["lock"]:
                store["blocked_until"] = max(store["blocked_until"], time.monotonic() + delay)
                store["blocked_status"] = r.status_code
        return r

def alternative_direction(code, direction, store):
    key = (code, direction)
    with store["lock"]:
        cached = store["cache"].get(key)
        if cached and time.monotonic() - cached[0] < CACHE_TTL:
            return cached[1]
    try:
        r = provider_get(code, direction, store)
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, dict):
            raise ApiError("Beklenmeyen API yanıtı.")
        buses = data.get("buses", data.get("vehicles"))
        if not isinstance(buses, list):
            raise ApiError("Araç listesi yanıt içinde yok.")
        rows = []
        now = datetime.now(timezone.utc).isoformat()
        for v in buses:
            if not isinstance(v, dict):
                continue
            p = coords(v.get("lat"), v.get("lng"))
            if not p or not v.get("plateNumber"):
                continue
            rows.append(dict(plaka=str(v["plateNumber"]), hatkodu=code,
                             enlem=p[0], boylam=p[1], hiz=None, gunlukYolcu=None,
                             seferYolcu=None, yon="Gidiş" if direction == 0 else "Dönüş",
                             editDate=None, kaynakZamani=now, vehicleId=v.get("busId"),
                             stopId=v.get("stopId")))
        if len(rows) != len(buses):
            raise ApiError("Bazı araç kayıtları eksik; sorgu tam doğrulanamadı.")
        with store["lock"]:
            store["cache"][key] = (time.monotonic(), rows)
            for v in rows:
                store["last"][plate_key(v["plaka"])] = key
        return rows
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else None
        raise ApiError(f"Sağlayıcı HTTP {status}", status=status) from e
    except (requests.exceptions.RequestException, ValueError) as e:
        raise ApiError(f"Sağlayıcı bağlantı/yanıt hatası: {type(e).__name__}") from e

def scan_order():
    return list(dict.fromkeys(OHO_BATI + OHO_DOGU + SPECIAL_ROUTES + TUM_HATLAR))

def run_queries(keys, store, target=None, update=lambda *args: None):
    # Kuyruğa yalnızca dört istek konur; eşleşme veya sınır durumunda
    # yeni istek başlatılmaz. Başlamış en fazla üç istek tamamlanabilir.
    keys = list(dict.fromkeys(keys))
    results, errors = {}, []
    found = None
    halt = None
    count = 0
    consecutive_errors = 0
    todo = iter(keys)
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        pending = {}
        def enqueue():
            k = next(todo, None)
            if k is not None:
                pending[pool.submit(alternative_direction, *k, store)] = k
        for _ in range(min(MAX_WORKERS, len(keys))):
            enqueue()
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for f in done:
                k = pending.pop(f)
                count += 1
                try:
                    rows = f.result()
                    results[k] = rows
                    consecutive_errors = 0
                    if target:
                        match = next((v for v in rows if plate_key(v["plaka"]) == target), None)
                        if match and not found:
                            found = match
                except ApiError as exc:
                    errors.append(f"{k[0]} / {k[1]}: {exc}")
                    if exc.status not in (400, 404):
                        consecutive_errors += 1
                    if exc.status in (401,403,429,503):
                        halt = f"{k[0]}: {exc}. Yeni istekler durduruldu."
                    elif consecutive_errors >= 4:
                        halt = "Art arda bağlantı hatası; tarama durduruldu."
                update(count, len(keys), k[0])
            if found or halt:
                for f in pending:
                    f.cancel()
                break
            for _ in done:
                enqueue()
    return results, errors, found, halt, count

def find_plate(plate, store, update):
    target = plate_key(plate)
    with store["lock"]:
        # Taze önbellekteki gerçek eşleşme varsa ağ isteğine gerek yok.
        now = time.monotonic()
        for _, (t, rows) in sorted(store["cache"].items(), key=lambda pair: pair[1][0], reverse=True):
            if now - t < CACHE_TTL:
                for v in rows:
                    if plate_key(v["plaka"]) == target:
                        return {}, [], v, None, 0
        last = store["last"].get(target)
    keys = [(code, d) for code in scan_order() for d in (0, 1)]
    if last:
        keys = [last, (last[0], 1-last[1])] + keys
    return run_queries(keys, store, target, update)

def alternative_ui():
    st.title("🚌 Cntooturk Takip Sistemi")
    st.caption("Otobüs Nerede • Tek arama • Hızlı tarama • 60 sn önbellek")
    st.caption("Yolcu ve hız verisi mevcut değil. Özel hat adlarının API desteği henüz doğrulanmadı.")
    with st.form("unified_search"):
        query = st.text_input("Hat numarası veya plaka", placeholder="B/3, B/12, 131, 16M10171, SERVİS DIŞI")
        go = st.form_submit_button("SORGULA", type="primary")
    if go:
        st.session_state.pop("unified_result", None)
        st.session_state.pop("unified_selected", None)
        raw = query.strip()
        if not raw:
            st.warning("Hat numarası veya plaka girin.")
            return
        store = shared_state()
        progress = st.progress(0.0)
        status = st.empty()
        def update(n, total, code):
            progress.progress(min(1.0, n / max(1, total)))
            status.caption(f"{n}/{total} yön sorgusu tamamlandı • {code}")
        if is_plate(raw):
            results, errors, found, halt, count = find_plate(raw, store, update)
            st.session_state.unified_result = {"kind":"plate", "query":raw,"rows":[found] if found else [],"errors":errors,"halt":halt,"count":count}
        else:
            code = route_code(raw)
            if code not in SPECIAL_ROUTES and not re.fullmatch(r"[0-9A-ZİÇĞÖŞÜ]{1,12}", code):
                st.error("Geçerli hat numarası girin.")
                return
            results, errors, _, halt, count = run_queries([(code, 0), (code, 1)], store, update=update)
            st.session_state.unified_result = {"kind":"route","query":code,"rows":unique([v for rows in results.values() for v in rows]),"errors":errors,"halt":halt,"count":count,"directions":{d:len(rows) for (c,d),rows in results.items()}}
        progress.empty()
        status.empty()
    result = st.session_state.get("unified_result")
    if not result:
        return
    rows = result["rows"]
    if result["halt"]:
        st.warning(result["halt"])
    if result["errors"]:
        with st.expander(f"Başarısız yön sorguları ({len(result['errors'])})"):
            st.text("\n".join(result["errors"]))
    if result["kind"] == "plate":
        if rows:
            v = rows[0]
            st.success(f"{v['plaka']} bulundu — {v['hatkodu']} | {v['yon']}")
            st.caption("İlk eşleşme; GPS güncelleme zamanı sağlayıcıdan alınmıyor.")
            vehicle_detail(v)
        elif result["errors"] or result["halt"]:
            st.warning("Başarılı sorgularda araç bulunamadı. Eksik sorgular nedeniyle kesin sonuç verilemez.")
        else:
            st.warning("Taranan kayıtlı hatlarda plaka bulunamadı. Araç konumu yayınlanmıyor olabilir.")
        return
    code = result["query"]
    st.subheader(f"Hat: {code}")
    a,b = st.columns(2)
    metric(a,"LİSTELENEN ARAÇ",len(rows) if result["directions"] else "—")
    metric(b,"TOPLAM YOLCU","—")
    ds = result["directions"]
    st.caption(f"Gidiş: {ds.get(0,'—')} | Dönüş: {ds.get(1,'—')} | Tekil plaka sayısı")
    if code in SPECIAL_ROUTES and result["errors"]:
        st.warning("Bu özel hat adı sağlayıcının API'sinde farklı kodla tanımlanmış veya hiç yayınlanmıyor olabilir.")
    if not rows:
        st.warning("Araç bulunamadı." if not result["errors"] and not result["halt"] else "Tam araç listesi alınamadı.")
        return
    st.dataframe(pd.DataFrame([{"Plaka":v["plaka"],"Yön":v["yon"],"Durak ID":v.get("stopId"),"Hız":"—","Yolcu":"—"} for v in rows]),hide_index=True,use_container_width=True)
    selected = st.selectbox("Haritada gösterilecek araç", [v["plaka"] for v in rows], key="unified_selected")
    vehicle_detail(next(v for v in rows if v["plaka"] == selected))

# Tek veri kaynağı: Otobüs Nerede. Yetki yoksa başka sunucuya istek atılmaz.
try:
    alt_enabled = st.secrets.get("OTOBUSNEREDE_AUTHORIZED", True) is True
except Exception:
    alt_enabled = True

if not alt_enabled:
    st.title("🚌 Cntooturk Takip Sistemi")
    st.caption("Veri kaynağı: Otobüs Nerede")
    st.warning("API kullanımı ayarlardan kapatılmış. Sorgu gönderilmez.")
    st.stop()

alternative_ui()
