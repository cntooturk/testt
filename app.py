import streamlit as st
import requests
import pandas as pd
import folium
from streamlit_folium import st_folium
import re
import unicodedata
import time
import threading
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from urllib.parse import quote
from datetime import datetime, timezone
from html import escape

st.set_page_config(page_title="Cntooturk Takip Sistemi", page_icon="🚌", layout="wide")

# --- CSS TASARIM ---
st.markdown("""
    <style>
        .block-container { padding-top: 0.5rem; padding-bottom: 1rem; }
        [data-testid="column"] { padding: 0px !important; margin: 0px !important; }
        
        .stButton button {
            height: 38px !important;
            min_height: 38px !important;
            width: 100% !important;
            padding: 0px !important;
            font-size: 13px !important;
            margin: 4px 0px !important;
            line-height: 24px !important;
            background-color: #2b2b2b; 
            color: #e0e0e0;
            border: 1px solid #444;
        }
        .stButton button:hover { border-color: #ff4b4b; color: #ff4b4b; }
        
        .stLinkButton a {
            height: 24px !important;
            min-height: 38px !important;
            width: 100% !important;
            font-size: 13px !important;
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

# Tek sağlayıcı. Tüm kullanıcılar için ortak hız sınırı ve önbellek.
# 4 eşzamanlı bağlantı, saniyede en fazla 4 yeni istek (sağlayıcının
# resmi limiti bilinmediğinden 429/403/503 durumunda tarama durur).
MAX_WORKERS = 4
MIN_INTERVAL = 0.25
REFRESH_SECONDS = 15
CACHE_TTL = 12  # 15 sn zamanlayıcıda ağ gecikmesi nedeniyle eski veri kullanılmasını azaltır.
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
            "local": threading.local(), "slots": threading.BoundedSemaphore(MAX_WORKERS),
            "details": {}}

def provider_request(path, params, store):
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
            local.session.headers.update({"x-kentkart-region": "116", "x-aots-lang": "tr", "Accept": "application/json"})
        r = local.session.get(
            "https://otobusnerede.com/api/" + path,
            params=params, timeout=(5, 10),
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
        r = provider_request("routes/" + quote(code, safe="") + "/buses", {"direction": direction}, store)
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
                             stopId=v.get("stopId"), direction=direction, busLabel=v.get("busLabel")))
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
    multi = isinstance(target, (set, frozenset))
    found = {} if multi else None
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
                    if multi:
                        for v in rows:
                            kplate = plate_key(v["plaka"])
                            if kplate in target:
                                found.setdefault(kplate, v)
                    elif target:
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
            if (target.issubset(found) if multi else bool(found)) or halt:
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

def detail_json(path, params, store, ttl, allow_list=False):
    key = (path, tuple(sorted(params.items())))
    with store["lock"]:
        cached = store["details"].get(key)
        if cached and time.monotonic() - cached[0] < ttl:
            return cached[1]
    try:
        r = provider_request(path, params, store)
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, dict) and not (allow_list and isinstance(data, list)):
            raise ApiError(f"Beklenmeyen detay yanıtı: {type(data).__name__}.")
        with store["lock"]:
            store["details"][key] = (time.monotonic(), data)
        return data
    except requests.exceptions.HTTPError as e:
        raise ApiError(f"Detay HTTP {e.response.status_code}", e.response.status_code) from e
    except (requests.exceptions.RequestException, ValueError) as e:
        raise ApiError(f"Detay bağlantı/yanıt hatası: {type(e).__name__}") from e


def route_stops(code, direction, store):
    data = detail_json("routes/" + quote(code, safe="") + "/stops", {"direction": direction}, store, CACHE_TTL)
    if not isinstance(data.get("stops"), list):
        raise ApiError("Durak listesi yanıt içinde yok.")
    return data


def normalize_stop_response(raw, stop_id):
    # /lines yanıtları: doğrulanmış arrivals/upcoming biçimi ve güvenli
    # alternatifler. Bilinmeyen alanlara varış tahmini atfedilmez.
    requested = str(stop_id)
    data = raw
    if isinstance(raw, dict):
        if raw.get('success') is False or raw.get('error'):
            raise ApiError('Durak API hata yanıtı döndürdü. Alanlar: ' + ', '.join(map(str, raw.keys()))[:250])
        for key in ('result', 'data'):
            if not any(k in raw for k in ('arrivals', 'upcoming', 'lines', 'routes')) and isinstance(raw.get(key), (dict, list)):
                data = raw[key]
                break
    if isinstance(data, list):
        data = {'lines': data}
    if not isinstance(data, dict):
        raise ApiError('Durak API yanıt tipi: ' + type(data).__name__)
    meta = data.get('stop') if isinstance(data.get('stop'), dict) else {}
    outer = raw if isinstance(raw, dict) else {}
    ids = [x for x in (outer.get('stopId'), data.get('stopId'), meta.get('stopId'), meta.get('id')) if x is not None and x != '']
    if any(str(x).lstrip('0') != requested.lstrip('0') for x in ids):
        raise ApiError(f'Durak kimliği uyuşmuyor. İstenen: {requested}, dönen: {ids}. Yanlış durak gösterilmedi.')
    arrays = {k: data[k] for k in ('arrivals', 'upcoming', 'lines', 'routes') if isinstance(data.get(k), list)}
    if not arrays:
        raise ApiError('Durak API HTTP 200 ancak beklenen liste yok. Yanıt alanları: ' + (', '.join(map(str, data.keys()))[:300] or '(boş nesne)'))
    for key in ('arrivals', 'upcoming', 'lines', 'routes'):
        if key in data and data[key] is not None and not isinstance(data[key], list):
            raise ApiError(f'Durak yanıtındaki {key} alanı liste değil: {type(data[key]).__name__}.')
    lines = []
    for group in ('lines', 'routes'):
        for item in arrays.get(group, []):
            if isinstance(item, dict):
                code = item.get('displayRouteCode') or item.get('routeCode') or item.get('lineCode') or item.get('shortTitle')
                if code:
                    lines.append({'displayRouteCode': str(code), 'headSign': item.get('headSign') or item.get('destination'), 'direction': item.get('direction')})
            elif isinstance(item, str) and item.strip():
                lines.append({'displayRouteCode': item.strip()})
    if not ('arrivals' in arrays or 'upcoming' in arrays) and not lines and any(arrays.values()):
        sample = next((v for vals in arrays.values() for v in vals if isinstance(v, dict)), {})
        raise ApiError('Durak hat listesi tanınamadı. Kayıt alanları: ' + (', '.join(map(str, sample.keys()))[:250] or '(bilinmiyor)'))
    return {**data, 'stopId': ids[0] if ids else requested,
            'stopName': data.get('stopName') or meta.get('stopName') or meta.get('name') or outer.get('stopName'),
            'updatedAt': data.get('updatedAt') or outer.get('updatedAt'),
            'arrivals': arrays.get('arrivals', []), 'upcoming': arrays.get('upcoming', []),
            '_listed_lines': lines, '_id_verified': bool(ids),
            '_has_arrivals': 'arrivals' in arrays, '_has_upcoming': 'upcoming' in arrays,
            '_response_fields': ', '.join(map(str, data.keys()))[:300]}


def stop_arrivals(stop_id, store):
    if not re.fullmatch(r"[0-9]+", str(stop_id)):
        raise ApiError("Geçersiz durak kimliği.")
    data = detail_json("stops/" + quote(str(stop_id), safe="") + "/lines", {}, store, CACHE_TTL, allow_list=True)
    return normalize_stop_response(data, stop_id)


def ordered_stops(data):
    rows = [x for x in data.get("stops", []) if isinstance(x, dict) and x.get("stopId") is not None]
    try:
        rows.sort(key=lambda x: int(x["seq"]))
    except (ValueError, TypeError, KeyError):
        return []
    if len({int(x["seq"]) for x in rows}) != len(rows):
        return []
    return rows


# ---- GÜZERGÂH / NAVİGASYON DIŞA AKTARIMI ----
# Araç takip haritası ile aynı route_stops() yanıtını kullanır.
# Yeni ağ isteği, harita ekranından piksel dönüşümü, yol tahmini veya
# duraklar arasına düz çizgi ekleme yapılmaz.
def navigation_geometry(data, code, direction):
    if not isinstance(data, dict) or data.get('error') or data.get('success') is False:
        raise ValueError('Geçerli güzergâh yanıtı yok.')
    for field in ('routeCode', 'displayRouteCode'):
        if data.get(field) and route_key(data[field]) != route_key(code):
            raise ValueError('Yanıttaki hat kodu ile sorgulanan hat uyuşmuyor.')
    response_direction = str(data.get('direction', ''))
    if response_direction in ('0', '1') and response_direction != str(direction):
        raise ValueError('Yanıttaki yön ile sorgulanan yön uyuşmuyor.')
    raw_path = data.get('path')
    if not isinstance(raw_path, list) or len(raw_path) < 2:
        raise ValueError('API yol geometrisi (path) göndermedi.')
    path = []
    for xy in raw_path:
        p = coords(*xy) if isinstance(xy, (list, tuple)) and len(xy) == 2 else None
        if not p:
            raise ValueError('Yol geometrisinde geçersiz koordinat var.')
        path.append(p)
    if len(set(path)) < 2:
        raise ValueError('Yol geometrisi tek konumdan oluşuyor.')
    raw_stops = data.get('stops')
    if not isinstance(raw_stops, list) or len(raw_stops) < 2:
        raise ValueError('API durak listesi eksik.')
    stops = ordered_stops(data)
    if len(stops) != len(raw_stops):
        raise ValueError('Durak sıra/kimlik bilgisi eksik veya hatalı.')
    ordered = []
    for stop in stops:
        p = coords(stop.get('lat'), stop.get('lng'))
        name = str(stop.get('stopName') or '').strip()
        sid = str(stop.get('stopId') or '').strip()
        if not p or not name or not sid:
            raise ValueError('En az bir durağın adı, kimliği veya koordinatı eksik.')
        ordered.append({'seq': int(stop['seq']), 'stopId': sid, 'stopName': name,
                        'lat': p[0], 'lng': p[1]})
    return path, ordered


def navigation_files(code, direction, path, stops):
    # GPX koordinat sırası enlem/boylam; KML boylam/enlem.
    # GPX trkpt sırasının ve nokta sayısının tamamı API yol geometrisidir.
    from xml.etree import ElementTree as ET
    import json

    gpx_ns = 'http://www.topografix.com/GPX/1/1'
    kml_ns = 'http://www.opengis.net/kml/2.2'
    label = f'{code} • Bursa • Yön {direction}'
    description = ('Kaynak: Otobüs Nerede, mevcut araç takip haritasının API koordinatları. '
                   'GPX izi yol geometrisini korur; uygulamanın rotayı yeniden hesaplamaması önerilir. '
                   'Otobüs kullanımına uygunluk, geçici yol kapanışları ve güncel güzergâh saha ekibince doğrulanmalıdır.')

    # Construct namespaces locally without mutating ElementTree's process-wide
    # namespace registry on concurrent Streamlit sessions.
    def elem(parent, tag, value=None, **attrs):
        child = ET.SubElement(parent, tag, attrs)
        if value is not None:
            child.text = str(value)
        return child

    def xml(root):
        return ET.tostring(root, encoding='utf-8', xml_declaration=True)

    gpx = ET.Element('gpx', {'xmlns': gpx_ns, 'version': '1.1', 'creator': 'CNTOOTURK Ulaşım Kontrol Merkezi'})
    metadata = elem(gpx, 'metadata')
    elem(metadata, 'name', label)
    gpx_description = 'Taha Güler tarafından güzergah modlanmıştır.\n' + description
    elem(metadata, 'desc', gpx_description)
    for stop in stops:
        wpt = elem(gpx, 'wpt', lat=str(stop['lat']), lon=str(stop['lng']))
        elem(wpt, 'name', f"{stop['seq']:02d}. {stop['stopName']}")
        elem(wpt, 'desc', f"Durak ID: {stop['stopId']}")
        elem(wpt, 'sym', 'Bus Stop')
    trk = elem(gpx, 'trk')
    elem(trk, 'name', label)
    elem(trk, 'desc', gpx_description)
    seg = elem(trk, 'trkseg')
    for lat, lon in path:
        elem(seg, 'trkpt', lat=str(lat), lon=str(lon))

    kml = ET.Element('kml', {'xmlns': kml_ns})
    doc = elem(kml, 'Document')
    elem(doc, 'name', label)
    elem(doc, 'description', description)
    style = elem(doc, 'Style', id='busroute')
    line = elem(style, 'LineStyle')
    elem(line, 'color', 'ff88940d')
    elem(line, 'width', '5')
    pm = elem(doc, 'Placemark')
    elem(pm, 'name', label)
    elem(pm, 'styleUrl', '#busroute')
    line = elem(pm, 'LineString')
    elem(line, 'tessellate', '1')
    elem(line, 'coordinates', ' '.join(f'{lon},{lat},0' for lat, lon in path))
    folder = elem(doc, 'Folder')
    elem(folder, 'name', 'Sıralı duraklar')
    for stop in stops:
        pm = elem(folder, 'Placemark')
        elem(pm, 'name', f"{stop['seq']:02d}. {stop['stopName']}")
        elem(pm, 'description', f"Durak ID: {stop['stopId']}")
        p = elem(pm, 'Point')
        elem(p, 'coordinates', f"{stop['lng']},{stop['lat']},0")

    # Dışa aktarılan JSON yalnızca yol/durak verisi içerir; canlı araç ya da
    # oturum bilgisi içermez. Diğer araçlarla yeniden işlenebilir.
    route_json = json.dumps({'routeCode': code, 'direction': str(direction),
                             'path': path, 'stops': stops},
                            ensure_ascii=False, indent=2).encode('utf-8')

    # Reject malformed XML rather than offer unreadable download files.
    gpx_bytes, kml_bytes = xml(gpx), xml(kml)
    ET.fromstring(gpx_bytes)
    ET.fromstring(kml_bytes)
    return gpx_bytes, kml_bytes, route_json


def navigation_panel(code, details, scope, show_map=False):
    ready = []
    missing = []
    for (c, d), data in sorted(details.items(), key=lambda item: item[0][1]):
        if c != code:
            continue
        try:
            path, stops = navigation_geometry(data, c, d)
            files = navigation_files(c, d, path, stops)
            ready.append((d, path, stops, files))
        except (ValueError, TypeError, KeyError, SyntaxError) as exc:
            missing.append(f'Yön {d}: {exc}')
    with st.expander('🧭 Güzergâh ve navigasyon dosyaları', expanded=True):
        if not ready:
            st.caption('İndirilebilir doğrulanmış güzergâh koordinatları alınamadı.')
            for msg in missing:
                st.caption(msg)
            return
        st.caption('Araç takip haritası ile aynı API yol çizgisi ve durak koordinatları; tahmini rota oluşturulmaz.')
        for d, path, stops, files in ready:
            st.markdown(f"**{code} · Yön {d}**")
            st.caption(f"{stops[0]['stopName']} → {stops[-1]['stopName']} | {len(stops)} durak · {len(path)} yol noktası")
            fname = re.sub(r'[^\w-]+', '', str(code).replace('/', ''), flags=re.UNICODE) or 'hat'
            prefix = f'{fname}_yon{d}'
            a, b, c = st.columns(3)
            a.download_button('GPX · OsmAnd', data=files[0], file_name=prefix+'.gpx',
                              mime='application/gpx+xml', key=f'{scope}_{prefix}_nav_gpx', on_click='ignore')
            b.download_button('KML · Google My Maps', data=files[1], file_name=prefix+'.kml',
                              mime='application/vnd.google-earth.kml+xml', key=f'{scope}_{prefix}_nav_kml', on_click='ignore')
            c.download_button('Güzergâh JSON', data=files[2], file_name=prefix+'.json',
                              mime='application/json', key=f'{scope}_{prefix}_nav_json', on_click='ignore')
        for msg in missing:
            st.caption(msg)
        if show_map:
            # Canlı araç bulunmasa da aynı koordinatlardan sabit harita göster.
            m = folium.Map(location=ready[0][1][0], zoom_start=13)
            bounds = []
            colors = ['#0d9488', '#2563eb']
            for d, path, stops, _ in ready:
                color = colors[int(d) % len(colors)]
                layer = folium.FeatureGroup(name=f'Yön {d}', show=True).add_to(m)
                folium.PolyLine(path, color=color, weight=4, opacity=.85).add_to(layer)
                for stop in stops:
                    tooltip = escape(f"{stop['seq']}. {stop['stopName']}")
                    p = [stop['lat'], stop['lng']]
                    folium.CircleMarker(p, radius=4, tooltip=tooltip, color=color,
                                        fill=True, fill_opacity=.7).add_to(layer)
                    bounds.append(p)
                bounds.extend(path)
            if len(ready) > 1:
                folium.LayerControl().add_to(m)
            m.fit_bounds(bounds)
            st_folium(m, height=380, use_container_width=True,
                      key=f'{scope}_{code}_route_only_map', returned_objects=[])
        st.caption('GPX izi sabit hat güzergâhıdır. Aktif kullanım öncesinde yol kısıtları ve güzergâh doğrulanmalıdır.')


def associated_stops(bus, data):
    stops = ordered_stops(data)
    matches = [i for i,x in enumerate(stops) if str(x["stopId"]) == str(bus.get("stopId"))]
    if len(matches) != 1:
        return None, None, None
    i = matches[0]
    return stops[i], stops[i+1] if i+1 < len(stops) else None, len(stops)-i-1


def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(text).replace('ı','i').replace('İ','I')).upper() if not unicodedata.combining(c))


def parse_query(raw):
    # Sayısal hat kodunu, plakanın içindeki rakamlardan ve durak ID'sinden ayır.
    text = fold(raw).strip()
    plate_matches = list(dict.fromkeys(plate_key(m.group()) for m in re.finditer(r"(?<![A-Z0-9])16\s*[A-Z]{1,3}\s*[0-9]{2,5}(?![A-Z0-9])", text)))
    stop_match = re.search(r"\b(?:DURAK(?:\s*(?:ID|NO|NUMARASI))?\s*[:#]?\s*)([0-9]{1,10})\b", text)
    stop_id = stop_match.group(1) if stop_match else None
    if len(plate_matches) == 2:
        return {"kind":"plate_pair", "value":plate_matches, "stop_id":stop_id}
    if len(plate_matches) > 2:
        return {"kind":"unknown", "value":None, "stop_id":stop_id}
    if plate_matches:
        return {"kind":"plate", "value":plate_matches[0], "stop_id":stop_id}
    if stop_id:
        text = text[:stop_match.start()] + ' ' + text[stop_match.end():]
    for c in SPECIAL_ROUTES:
        if re.search(r"(?<![A-Z0-9])"+re.escape(fold(c))+r"(?![A-Z0-9])", text):
            return {"kind":"route", "value":c, "stop_id":stop_id}
    found = []
    for token in re.findall(r"(?<![A-Z0-9])(?:[A-Z]+\s*/\s*\d+[A-Z0-9]*|\d+\s*/\s*[A-Z]+[A-Z0-9]*|[A-Z]*\d+[A-Z0-9]*)(?![A-Z0-9])", text):
        code = route_code(token)
        if code in scan_order() and code not in found:
            found.append(code)
    if len(found)>1:
        return {"kind":"compare", "value":found[:4], "stop_id":stop_id}
    if found:
        return {"kind":"route", "value":found[0], "stop_id":stop_id}
    if stop_id:
        return {"kind":"stop", "value":stop_id, "stop_id":stop_id}
    # Yalnızca tek bir kod girilmişse kayıtlı olmayan yeni hattı da dene.
    if re.fullmatch(r"[A-Z0-9/ ]{1,14}", text) and re.search(r"\d", text):
        return {"kind":"route", "value":route_code(text), "stop_id":None}
    return {"kind":"unknown", "value":None, "stop_id":None}


def nonnegative(value):
    try:
        number = float(value)
        return number if 0 <= number < float('inf') else None
    except (TypeError, ValueError):
        return None


def shown(value):
    return '—' if value is None or value == '' else value


def arrival_records(data):
    # arrivals = sağlayıcının canlı tahmini. upcoming içinden yalnızca açıkça canlı
    # işaretlenen kayıtlar eklenir; planlı seferler ayrı tutulur.
    result = {}
    for group in (data.get('arrivals', []), [v for v in data.get('upcoming', []) if isinstance(v,dict) and v.get('isLive') is True]):
        for v in group:
            if not isinstance(v,dict) or v.get('isLive') is False:
                continue
            k = (route_key(v.get('displayRouteCode')), str(v.get('direction')), plate_key(v.get('plateNumber') or v.get('busId')), str(v.get('tripId') or '') if not (v.get('plateNumber') or v.get('busId')) else '')
            result.setdefault(k,v)
    return sorted(result.values(),key=lambda v: (nonnegative(v.get('minutesUntil')) is None, nonnegative(v.get('minutesUntil')) or 0))


def arrival_match(v, bus):
    return (plate_key(v.get('plateNumber') or v.get('busId')) == plate_key(bus['plaka']) and
            route_key(v.get('displayRouteCode')) == route_key(bus['hatkodu']) and
            str(v.get('direction')) == str(bus['direction']))


def show_arrivals(data, plate=None, route=None, direction=None):
    st.subheader(f"🚏 {data.get('stopName') or data.get('stopId')}")
    st.caption(f"Durak ID: {data.get('stopId')} • Sağlayıcı güncellemesi: {fmt_time(data.get('updatedAt'))} • Süreler tahminidir.")
    live = arrival_records(data)
    planned = [v for v in data.get('upcoming',[]) if isinstance(v,dict) and v.get('isLive') is False]
    listed = data.get('_listed_lines', [])
    routes = {route_key(v.get('displayRouteCode')) for v in live + planned + listed if v.get('displayRouteCode')}
    if not data.get('_id_verified', True):
        st.caption('Yanıtta durak kimliği yok; gösterim istenen durak URL’sine dayanıyor.')
    if not data.get('_has_arrivals', True):
        st.warning('Bu yanıtta canlı varış listesi yok. Kalan durak ve dakika bilgisi doğrulanamadı.')
    if not data.get('_has_upcoming', True):
        st.caption('Tarifeli sefer listesi bu yanıtta yayınlanmıyor.')
    with st.expander('Durak API teşhis bilgisi'):
        st.text(f"HTTP 200 · /api/stops/{data.get('stopId')}/lines\nYanıt alanları: {data.get('_response_fields', '—')}")
    a,b,c = st.columns(3)
    a.metric('Listelenen hat',len(routes))
    b.metric('Canlı varış kaydı',len(live) if data.get('_has_arrivals', True) else '—')
    known = [nonnegative(v.get('minutesUntil')) for v in live]
    known = [x for x in known if x is not None]
    c.metric('En yakın canlı varış',f'{min(known):g} dk' if known else '—')
    if plate or route:
        selected = [v for v in live if (not plate or plate_key(v.get('plateNumber') or v.get('busId')) == plate_key(plate)) and (not route or route_key(v.get('displayRouteCode'))==route_key(route)) and (direction is None or str(v.get('direction')) == str(direction))]
        if selected:
            v=selected[0]
            st.info(f"Seçilen araç/hat: {shown(v.get('plateNumber'))} • {shown(v.get('displayRouteCode'))} • {shown(v.get('remainingStops'))} durak • {shown(v.get('minutesUntil'))} dk (tahmini).")
        else:
            st.warning('Seçilen araç/hat için canlı varış kaydı yok. Aşağıda durağın tüm kayıtları gösteriliyor.')
    # One summary row per line/direction, including lines without live predictions.
    grouped={}
    for v in live+planned+listed:
        if not v.get('displayRouteCode'):
            continue
        k=(route_key(v['displayRouteCode']),str(v.get('direction')))
        grouped.setdefault(k,{'code':v['displayRouteCode'],'head':v.get('headSign'),'live':[],'planned':[]})
    for v in live:
        k=(route_key(v.get('displayRouteCode')),str(v.get('direction')))
        if k in grouped: grouped[k]['live'].append(v)
    for v in planned:
        k=(route_key(v.get('displayRouteCode')),str(v.get('direction')))
        if k in grouped: grouped[k]['planned'].append(v)
    summary=[]
    for (code,d),g in grouped.items():
        nearest=min(g['live'],key=lambda v:(nonnegative(v.get('minutesUntil')) is None,nonnegative(v.get('minutesUntil')) or 0),default=None)
        timetable=min((v for v in g['planned'] if nonnegative(v.get('minutesUntil')) is not None),key=lambda v:nonnegative(v['minutesUntil']),default=None)
        summary.append({'Hat':g['code'],'Yön':'Gidiş' if d=='0' else 'Dönüş' if d=='1' else d,'Hedef':g['head'] or '—','Canlı araç kaydı':len(g['live']) if data.get('_has_arrivals', True) else '—','En yakın plaka':(nearest.get('plateNumber') or '—') if nearest else '—','Kalan durak':nonnegative(nearest.get('remainingStops')) if nearest else None,'Canlı tahmin (dk)':nonnegative(nearest.get('minutesUntil')) if nearest else None,'Tarifeli dk':nonnegative(timetable.get('minutesUntil')) if timetable else None})
    if summary:
        st.markdown('#### Hat bazında en yakın araç')
        st.dataframe(pd.DataFrame(summary).sort_values(['Canlı tahmin (dk)','Tarifeli dk','Hat'],na_position='last'),hide_index=True,use_container_width=True)
    st.markdown('#### Canlı yaklaşan araçlar · tüm hatlar')
    if live:
        st.dataframe(pd.DataFrame([{'Hat':shown(v.get('displayRouteCode')), 'Plaka':shown(v.get('plateNumber')), 'Hedef':shown(v.get('headSign')), 'Kalan durak':nonnegative(v.get('remainingStops')), 'Tahmini dk':nonnegative(v.get('minutesUntil')), 'Mesafe (m)':nonnegative(v.get('distanceToStopM'))} for v in live]),hide_index=True,use_container_width=True)
    else:
        st.caption('Canlı yaklaşan araç kaydı yok; servis bulunmadığı anlamına gelmez.')
    st.markdown('#### Tarifeli seferler · canlı olmayan')
    if planned:
        planned.sort(key=lambda v:(nonnegative(v.get('minutesUntil')) is None,nonnegative(v.get('minutesUntil')) or 0))
        st.dataframe(pd.DataFrame([{'Hat':shown(v.get('displayRouteCode')),'Hedef':shown(v.get('headSign')),'Planlı saat':shown(v.get('arrivalTime')),'Tarifeye göre dk':nonnegative(v.get('minutesUntil')),'Kalan durak': '—','Durum':'Bugün tamamlandı' if v.get('bugunBitti') else 'Tarifeli','Yarın ilk':shown(v.get('yarinIlk'))} for v in planned]),hide_index=True,use_container_width=True)
    else:
        st.caption('Tarifeli sefer kaydı yok.')
    st.caption('—: sağlayıcı veri vermedi. Tarifeli süreler canlı GPS tahmini değildir.')


def find_pair(plates, store, update):
    wanted = set(plates)
    found = {}
    priority = []
    with store['lock']:
        now = time.monotonic()
        for _, (t, rows) in sorted(store['cache'].items(), key=lambda pair:pair[1][0],reverse=True):
            if now-t < CACHE_TTL:
                for v in rows:
                    k=plate_key(v['plaka'])
                    if k in wanted:
                        found.setdefault(k,v)
        for k in wanted-found.keys():
            last=store['last'].get(k)
            if last:
                priority.extend([last,(last[0],1-last[1])])
    missing=wanted-found.keys()
    if not missing:
        return found,[],None,0
    keys=priority+[(c,d) for c in scan_order() for d in (0,1)]
    _,errors,new,halt,count=run_queries(keys,store,target=set(missing),update=update)
    found.update(new)
    return found,errors,halt,count


def stop_index(bus, data):
    stops=ordered_stops(data)
    matches=[i for i,x in enumerate(stops) if str(x['stopId'])==str(bus.get('stopId'))]
    return matches[0] if len(matches)==1 else None


def compare_estimate(a,b,data_a,data_b,target_id,arrival_data):
    same=route_key(a['hatkodu'])==route_key(b['hatkodu']) and str(a['direction'])==str(b['direction'])
    sa,sb=ordered_stops(data_a),ordered_stops(data_b)
    ia,ib=stop_index(a,data_a),stop_index(b,data_b)
    out={'same':same,'gap':None,'minutes':None,'leader':None,'method':None,'target':None,'eta_a':None,'eta_b':None}
    if same and ia is not None and ib is not None and [str(x['stopId']) for x in sa]==[str(x['stopId']) for x in sb]:
        out['gap']=abs(ia-ib)
        out['leader']=a['plaka'] if ia>ib else b['plaka'] if ib>ia else None
        ta,tb=nonnegative(sa[ia].get('arrivalOffsetSec')),nonnegative(sb[ib].get('arrivalOffsetSec'))
        if ia != ib and ta is not None and tb is not None:
            out.update(minutes=abs(ta-tb)/60,method='Planlanan durak süreleri (yaklaşık, canlı zaman farkı değil)')
    if arrival_data and str(arrival_data.get('stopId'))==str(target_id):
        live=arrival_records(arrival_data)
        ma=[v for v in live if arrival_match(v,a)]
        mb=[v for v in live if arrival_match(v,b)]
        if len(ma)==1 and len(mb)==1:
            va,vb=ma[0],mb[0]
            ea,eb=nonnegative(va.get('minutesUntil')),nonnegative(vb.get('minutesUntil'))
            ra,rb=nonnegative(va.get('remainingStops')),nonnegative(vb.get('remainingStops'))
            out.update(target=arrival_data.get('stopName') or target_id,eta_a=ea,eta_b=eb)
            if ea is not None and eb is not None:
                out.update(minutes=abs(ea-eb),method='Ortak hedef durağa canlı tahmini varış farkı')
            if same and ra is not None and rb is not None:
                out['gap']=abs(ra-rb)
                out['leader']=a['plaka'] if ra<rb else b['plaka'] if rb<ra else None
    return out


def remember_select(label, options, key, index=0):
    # Widget keys can reset when their option list changes. Remember separately.
    memory_key = "remember_" + key
    previous = st.session_state.get(memory_key)
    if previous in options:
        index = options.index(previous)
    chosen = st.selectbox(label, options, index=index, key=key)
    st.session_state[memory_key] = chosen
    return chosen


def pair_detail(rows,store,target_id=None):
    a,b=rows
    st.subheader('Araçlar arası mesafe ve sefer aralığı')
    try:
        da=route_stops(a['hatkodu'],a['direction'],store)
    except ApiError:
        da={}
    try:
        db=da if (a['hatkodu'],a['direction'])==(b['hatkodu'],b['direction']) else route_stops(b['hatkodu'],b['direction'],store)
    except ApiError:
        db={}
    sa,sb=ordered_stops(da),ordered_stops(db)
    ia,ib=stop_index(a,da),stop_index(b,db)
    if ia is not None and ib is not None:
        downstream={str(x['stopId']) for x in sb[ib+1:]}
        common=[x for x in sa[ia+1:] if str(x['stopId']) in downstream]
    else:
        common=[]
    options={f"{x.get('stopName')} ({x['stopId']})":str(x['stopId']) for x in common}
    if not target_id and options:
        choice=remember_select('Ortak hedef durak (canlı varış farkı için)',list(options),index=len(options)-1,key='pair_target')
        target_id=options[choice]
    arrivals=None
    if target_id:
        try:
            arrivals=stop_arrivals(target_id,store)
        except ApiError as e:
            st.warning(f'Ortak durak verisi alınamadı: {e}')
    out=compare_estimate(a,b,da,db,target_id,arrivals)
    def num(x): return '—' if x is None else f'{x:g}' if x==int(x) else f'{x:.1f}'
    c1,c2,c3=st.columns(3)
    c1.metric('Durak farkı',num(out['gap']))
    c2.metric('Tahmini zaman farkı',num(out['minutes'])+' dk' if out['minutes'] is not None else '—')
    c3.metric('Önde görünen araç',out['leader'] or '—')
    if out['method']:
        st.caption(out['method'])
    if not out['same']:
        st.info('Araçlar farklı hat veya yönlerde. Aralarındaki doğrudan durak farkı hesaplanmaz; yalnızca ortak hedefe varış farkı anlamlıdır.')
    if out['minutes'] is None:
        st.warning('Zaman farkı için yeterli veri bulunamadı.')
    elif out['gap'] is not None:
        st.info(f"Akıllı asistan: {a['plaka']} ve {b['plaka']} arasında yaklaşık {num(out['gap'])} durak ve {num(out['minutes'])} dakika fark var.")
    st.caption('Aynı ilişkili duraktaki iki aracın gerçek zaman aralığı, canlı ortak varış tahmini olmadan hesaplanamaz.')
    st.caption('Durak farkı stopId sırası veya ortak hedefteki kalan durak tahmininden hesaplanır. stopId son geçilen/sonraki durak anlamı doğrulanmadı; GPS ölçüm zamanı yok. Canlı ETA farkı gerçek geçiş aralığı değildir.')
    if out['target']:
        st.markdown(f"**Ortak hedef:** {out['target']} · {a['plaka']}: {num(out['eta_a'])} dk · {b['plaka']}: {num(out['eta_b'])} dk")
    st.dataframe(pd.DataFrame([{'Plaka':v['plaka'],'Hat':v['hatkodu'],'Yön':v['yon'],'İlişkili durak':ds[i].get('stopName') if i is not None else '—','Alınma zamanı':fmt_time(v.get('kaynakZamani'))} for v,ds,i in [(a,sa,ia),(b,sb,ib)]]),hide_index=True,use_container_width=True)
    m=folium.Map(location=[a['enlem'],a['boylam']],zoom_start=13)
    for v,d,c in ((a,da,'blue'),(b,db,'red')):
        path=[p for xy in d.get('path',[]) if isinstance(xy,(list,tuple)) and len(xy)==2 and (p:=coords(*xy))]
        if len(path)>1: folium.PolyLine(path,color=c,weight=3,opacity=.5).add_to(m)
        folium.Marker([v['enlem'],v['boylam']],tooltip=escape(v['plaka']),icon=folium.Icon(color=c,icon='bus',prefix='fa')).add_to(m)
    m.fit_bounds([[v['enlem'],v['boylam']] for v in rows])
    st_folium(m,height=420,use_container_width=True,key='pair_map',returned_objects=[])
    if arrivals:
        show_arrivals(arrivals)


def vehicle_detail(bus, store, target_id=None, raw="", show_navigation=True):
    st.subheader(bus['plaka'])
    a,b,c,d = st.columns(4)
    metric(a, 'HAT', bus['hatkodu'] or '—')
    metric(b, 'HIZ', '—')
    metric(c, 'ANLIK YOLCU', '—')
    metric(d, 'GÜNLÜK YOLCU', '—')
    st.caption(f"Yön: {bus.get('yon')} | Liste zamanı: {fmt_time(bus.get('kaynakZamani'))} | GPS ölçüm zamanı API'de yok")
    lat,lon=bus['enlem'],bus['boylam']
    data={}
    current,next_stop,remaining=None,None,None
    try:
        data=route_stops(bus['hatkodu'],bus['direction'],store)
        current,next_stop,remaining=associated_stops(bus,data)
    except ApiError as e:
        st.caption(f"Durak/güzergâh verisi alınamadı: {e}")
    st.info(f"Akıllı asistan: {bus['plaka']} plakalı araç {bus['hatkodu']} hattında {bus.get('yon','')} yönünde listeleniyor." + (f" İlişkili durak: {current['stopName']}." if current else ""))
    if current:
        st.markdown(f"**API ile ilişkili durak:** {current.get('stopName')}")
        if next_stop:
            st.markdown(f"**Güzergâhta bunu izleyen durak:** {next_stop.get('stopName')}")
        st.caption(f"İlişkili duraktan sonra listelenen durak sayısı: {remaining}. stopId'nin son geçilen mi yaklaşılacak durak mı olduğu doğrulanmadı.")
    else:
        st.caption(f"İlişkili durak eşleştirilemedi (ID: {bus.get('stopId') or '—'}).")
    stops=ordered_stops(data)
    # Açıkça adı yazılan durak, yalnızca tek bir eşleşme varsa hedef olur.
    matches=[x for x in stops if len(fold(x.get('stopName','')))>=4 and fold(x.get('stopName') or '') in fold(raw)]
    if not target_id and len(matches)==1:
        target_id=str(matches[0]['stopId'])
    if target_id:
        try:
            show_arrivals(stop_arrivals(target_id,store),plate=bus['plaka'],route=bus['hatkodu'],direction=bus['direction'])
        except ApiError as e:
            st.warning(str(e))
    elif stops:
        options={f"{x['seq']} • {x.get('stopName','—')} ({x['stopId']})":str(x['stopId']) for x in stops}
        choice=remember_select("Varış süresi için hedef durak",["Seçiniz"]+list(options), key=f"target_{plate_key(bus['plaka'])}")
        if choice in options:
            try:
                show_arrivals(stop_arrivals(options[choice],store),plate=bus['plaka'],route=bus['hatkodu'],direction=bus['direction'])
            except ApiError as e:
                st.warning(str(e))
    a,b=st.columns(2)
    a.link_button('Google Haritalar',f'https://www.google.com/maps?q={lat},{lon}')
    b.link_button('Yandex Haritalar',f'https://yandex.com.tr/harita/?text={lat},{lon}')
    m=folium.Map(location=[lat,lon],zoom_start=15)
    path=[p for xy in data.get('path',[]) if isinstance(xy,(list,tuple)) and len(xy)==2 and (p:=coords(*xy))]
    if len(path)>1:
        folium.PolyLine(path,color='#0d9488',weight=4).add_to(m)
    for x in stops:
        p=coords(x.get('lat'),x.get('lng'))
        if p:
            folium.CircleMarker(p,radius=4,tooltip=escape(str(x.get('stopName',''))),color='#0d9488').add_to(m)
    folium.Marker([lat,lon],tooltip=escape(bus['plaka']),icon=folium.Icon(color='red',icon='bus',prefix='fa')).add_to(m)
    st_folium(m,width=700,height=350,key='vehicle_map',returned_objects=[])
    if show_navigation and data:
        navigation_panel(bus['hatkodu'], {(bus['hatkodu'], bus['direction']): data},
                         scope='vehicle_'+plate_key(bus['plaka']))
    if stops:
        with st.expander('Sıralı duraklar'):
            st.dataframe(pd.DataFrame([{'Sıra':x['seq'],'Durak':x.get('stopName'),'ID':x['stopId']} for x in stops]),hide_index=True,use_container_width=True)


# Refresh only the active result; never repeatedly launch a full city scan.
RECOVERY_BATCH = 8


def refresh_plates(wanted, store, previous, update):
    wanted = set(wanted)
    known = dict(previous.get('known_routes', {}))
    for v in previous.get('rows', []):
        known[plate_key(v['plaka'])] = (v['hatkodu'], v['direction'])
    with store['lock']:
        for p in wanted:
            if p in store['last']:
                known.setdefault(p, store['last'][p])
    keys = list(dict.fromkeys(k for p in wanted if p in known
                              for k in (known[p], (known[p][0], 1-known[p][1]))))
    _, errors, found, halt, count = run_queries(keys, store, target=wanted, update=update)
    missing = wanted - found.keys()
    cursor = previous.get('recovery_cursor', 0)
    if missing and not halt:
        # A vehicle may change lines. Recheck a bounded rotating set per tick.
        all_keys = [(c,d) for c in scan_order() for d in (0,1)]
        batch = []
        examined = 0
        while all_keys and len(batch) < RECOVERY_BATCH and examined < len(all_keys):
            k = all_keys[cursor % len(all_keys)]
            cursor = (cursor + 1) % len(all_keys)
            examined += 1
            if k not in keys:
                batch.append(k)
        if batch:
            _, err, more, halt, n = run_queries(batch, store, target=set(missing), update=update)
            errors.extend(err)
            found.update(more)
            count += n
    for p,v in found.items():
        known[p] = (v['hatkodu'], v['direction'])
    return found, errors, halt, count, known, cursor


def execute_search(parsed, raw, store, previous, update):
    kind,value=parsed['kind'],parsed['value']
    result={'kind':kind,'query':value,'raw':raw,'target_id':parsed['stop_id'],
            'rows':[],'errors':[],'halt':None}
    # Moovit ve Otobüs Nerede ID uzayları ayrı. Doğrulanmış Moovit
    # ID'sini eski sağlayıcıya göndermeyiz.
    if parsed['stop_id'] and str(parsed['stop_id']) in moovit_stop_ids():
        result['moovit_target']=str(parsed['stop_id'])
        result['target_id']=None
        if kind=='stop':
            result['checked_at']=datetime.now(timezone.utc).isoformat()
            return result
    if kind in ('plate','plate_pair'):
        wanted = value if kind=='plate_pair' else [value]
        if previous is None:
            if kind=='plate_pair':
                found,errors,halt,count=find_pair(value,store,update)
            else:
                _,errors,one,halt,count=find_plate(value,store,update)
                found={value:one} if one else {}
            known={p:(v['hatkodu'],v['direction']) for p,v in found.items()}
            cursor=0
        else:
            found,errors,halt,count,known,cursor=refresh_plates(wanted,store,previous,update)
        result.update(rows=[found[k] for k in wanted if k in found],errors=errors,
                      halt=halt,count=count,known_routes=known,recovery_cursor=cursor,
                      recovering=any(k not in found for k in wanted) and previous is not None)
    elif kind in ('route','compare'):
        codes=value if kind=='compare' else [value]
        results,errors,_,halt,count=run_queries([(c,d) for c in codes for d in (0,1)],store,update=update)
        result.update(rows=unique([v for rr in results.values() for v in rr]),errors=errors,halt=halt,count=count,groups=results)
    else:
        try:
            result['stop']=stop_arrivals(value,store)
        except ApiError as e:
            result['errors']=[str(e)]
    result['checked_at']=datetime.now(timezone.utc).isoformat()
    return result


# --- MOOVIT AÇIK TARİFE + OTOBÜS NEREDE CANLI VARIŞ ---
# Bu sürüm Moovit'in korumalı /api/ uçlarına hiç istek göndermez.
# Yalnızca doğrulanmış, herkese açık B33 HTML tarife sayfaları kullanılır.
MOOVIT_PUBLIC_URLS = {
    "B33": {
        7168376: ("Küçük Sanayi → Üniversite",
                  "https://moovitapp.com/index/tr/toplu_ta%C5%9F%C4%B1ma-time-b33-Bursa-3663-3732394-155946262-7168376-0"),
        7168368: ("Üniversite → Küçük Sanayi",
                  "https://moovitapp.com/index/tr/toplu_ta%C5%9F%C4%B1ma-time-b33-Bursa-3663-3732394-155946262-7168368-0"),
    }
}
MOOVIT_ARCHIVE_DATE = "2026-12-25"
MOOVIT_PUBLIC_TTL = 6 * 3600
MOOVIT_DAYS = {"weekday": "Hafta içi", "saturday": "Cumartesi", "sunday": "Pazar"}

# Kullanıcının 25.12.2026 HAR dosyasından alınan statik tarife/durak verisi.
# Eski GPS, oturum bilgisi, kullanıcı anahtarı ve WAF tokenı içermez.
MOOVIT_ARCHIVE = {7168368: {'stops': [{'id': 1375191, 'name': 'Uludağ Üniversitesi Peron 5'}, {'id': 1541210326, 'name': 'Atatürk Cd. (B33 Duraği)'}, {'id': 803960, 'name': 'Atlı Çayır Blv. 14'}, {'id': 46512084, 'name': 'Kayapa Toki 9'}, {'id': 46512082, 'name': 'Kayapa Toki 7'}, {'id': 46512079, 'name': 'Kayapa Toki 5'}, {'id': 46512085, 'name': 'Kayapa Toki 10'}, {'id': 46512089, 'name': 'Kayapa Toki 11'}, {'id': 46514379, 'name': 'Atlı Çayır Blv. 1'}, {'id': 46510706, 'name': 'Atlı Çayır Blv. 7'}, {'id': 46515369, 'name': 'Atlı Çayır Blv. 5'}, {'id': 46514382, 'name': 'Atlı Çayır Blv. 3'}, {'id': 46511056, 'name': 'Kayapa Toki Yolu 6'}, {'id': 46512551, 'name': 'Kayapa 14'}, {'id': 46512093, 'name': 'Kayapa 10'}, {'id': 46512091, 'name': 'Mehmet Akif Ersoy Cd. 1'}, {'id': 46512090, 'name': 'Kayapa 9'}, {'id': 46512087, 'name': 'Kayapa 7'}, {'id': 46513848, 'name': 'Kayapa Yolu 2'}, {'id': 46512086, 'name': 'Kayapa 6'}, {'id': 1180061219, 'name': 'Tahtalı 15'}, {'id': 46510172, 'name': 'Tahtalı 13'}, {'id': 46510170, 'name': 'Tahtalı 11'}, {'id': 46515280, 'name': 'Tahtalı 5'}, {'id': 46510167, 'name': 'Tahtalı 9'}, {'id': 46515265, 'name': 'Tahtalı 2'}, {'id': 46515259, 'name': 'Tahtalı 1'}, {'id': 46510166, 'name': 'Tahtalı 8'}, {'id': 46514504, 'name': 'Yaylacık 18 (Nilüfer)'}, {'id': 46510163, 'name': 'Yaylacık 7 (Nilüfer)'}, {'id': 46510175, 'name': 'Yaylacık 9 (Nilüfer)'}, {'id': 46512549, 'name': 'Yaylacık 12 (Nilüfer)'}, {'id': 46510158, 'name': 'Yaylacık 3 (Nilüfer)'}, {'id': 46513332, 'name': 'Yaylacık 16 (Nilüfer)'}, {'id': 46513331, 'name': 'Yaylacık 15 (Nilüfer)'}, {'id': 46511632, 'name': 'Yaylacık Yolu Cd. 6'}, {'id': 46511613, 'name': 'Yaylacık Yolu Cd. 4'}, {'id': 46511449, 'name': 'Yaylacık Yolu Cd. 2'}, {'id': 46511364, 'name': 'Koşuyolu Cd. 4'}, {'id': 1541637814, 'name': 'Koşuyolu Cd. 2'}, {'id': 1541639978, 'name': 'Çali Meydani'}, {'id': 1541639983, 'name': 'Çali 4'}, {'id': 1541639980, 'name': 'Çali Mezarliği'}, {'id': 1541639987, 'name': 'Çali 5'}, {'id': 1541639986, 'name': 'Çali Kapali Yüzme Havuzu 1'}, {'id': 1541641613, 'name': 'Çali 6'}, {'id': 1541641614, 'name': 'Ömer Biltekin Caddesi 31'}, {'id': 534512798, 'name': 'Dere Sk. 6'}, {'id': 46514457, 'name': 'Dere Sk. 2'}, {'id': 626432186, 'name': 'Dere Cd.2'}, {'id': 1371824, 'name': 'Demirci Cd. 19'}, {'id': 1373052, 'name': 'Demirci Cd. 13'}, {'id': 1370571, 'name': 'Demirci Cd. 9'}, {'id': 1373988, 'name': 'Demirci Cd. 11'}, {'id': 46513385, 'name': 'Demirci Cd. 17'}, {'id': 46514475, 'name': 'Demirci Cd. 10'}, {'id': 1541673599, 'name': 'Çali Yolu 24'}, {'id': 1541673602, 'name': 'Çali Yolu 25'}, {'id': 1541673603, 'name': 'Çali Yolu 26'}, {'id': 1421433, 'name': 'Küçük Sanayi 4'}, {'id': 1422085, 'name': 'Küçük Sanayi 5'}, {'id': 1541673611, 'name': 'Küçük Sanayi Cami 1'}, {'id': 1541673612, 'name': 'Küçük Sanayi 1'}, {'id': 46510448, 'name': 'Küçük Sanayi Peron 4'}], 'table': {'rows': [{'name': 'Uludağ Üniversitesi Peron 5', 'times': ['06:30', '06:50', '07:10', '07:20', '07:30', '07:40', '07:50', '08:00', '08:10', '08:20', '08:35', '08:50', '09:05', '09:20', '09:40', '10:00', '10:20', '10:40', '11:00', '11:30', '12:00', '12:30', '13:00', '13:30', '14:00', '14:30', '15:00', '15:30', '16:00', '16:15', '16:30', '16:45', '17:00', '17:15', '17:30', '17:45', '18:00', '18:15', '18:30', '18:50', '19:10', '19:30', '19:50', '20:10', '20:30', '21:00']}, {'name': 'Atatürk Cd. (B33 Duraği)', 'times': ['06:32', '06:52', '07:13', '07:23', '07:33', '07:43', '07:53', '08:03', '08:13', '08:23', '08:38', '08:53', '09:08', '09:23', '09:43', '10:02', '10:22', '10:42', '11:02', '11:32', '12:02', '12:32', '13:02', '13:32', '14:02', '14:32', '15:03', '15:33', '16:03', '16:18', '16:33', '16:48', '17:03', '17:18', '17:33', '17:48', '18:03', '18:18', '18:33', '18:53', '19:13', '19:33', '19:53', '20:12', '20:32', '21:02']}, {'name': 'Atlı Çayır Blv. 14', 'times': ['06:34', '06:54', '07:15', '07:25', '07:35', '07:45', '07:55', '08:05', '08:15', '08:25', '08:40', '08:55', '09:10', '09:25', '09:45', '10:04', '10:24', '10:44', '11:04', '11:34', '12:04', '12:34', '13:04', '13:34', '14:04', '14:34', '15:05', '15:35', '16:05', '16:20', '16:35', '16:50', '17:05', '17:20', '17:35', '17:50', '18:05', '18:20', '18:35', '18:55', '19:15', '19:35', '19:55', '20:14', '20:34', '21:04']}, {'name': 'Kayapa Toki 9', 'times': ['06:35', '06:55', '07:17', '07:27', '07:37', '07:47', '07:57', '08:07', '08:17', '08:27', '08:42', '08:57', '09:12', '09:27', '09:47', '10:06', '10:26', '10:46', '11:06', '11:36', '12:06', '12:36', '13:06', '13:36', '14:06', '14:36', '15:07', '15:37', '16:07', '16:22', '16:37', '16:52', '17:07', '17:22', '17:37', '17:52', '18:07', '18:22', '18:37', '18:57', '19:17', '19:37', '19:57', '20:15', '20:35', '21:05']}, {'name': 'Kayapa Toki 7', 'times': ['06:36', '06:56', '07:17', '07:27', '07:37', '07:47', '07:57', '08:07', '08:17', '08:27', '08:42', '08:57', '09:12', '09:27', '09:47', '10:06', '10:26', '10:46', '11:06', '11:36', '12:06', '12:36', '13:06', '13:36', '14:06', '14:36', '15:07', '15:37', '16:07', '16:22', '16:37', '16:52', '17:07', '17:22', '17:37', '17:52', '18:07', '18:22', '18:37', '18:57', '19:17', '19:37', '19:57', '20:15', '20:35', '21:05']}, {'name': 'Kayapa Toki 5', 'times': ['06:36', '06:56', '07:18', '07:28', '07:38', '07:48', '07:58', '08:08', '08:18', '08:28', '08:43', '08:58', '09:13', '09:28', '09:48', '10:07', '10:27', '10:47', '11:07', '11:37', '12:07', '12:37', '13:07', '13:37', '14:07', '14:37', '15:08', '15:38', '16:08', '16:23', '16:38', '16:53', '17:08', '17:23', '17:38', '17:53', '18:08', '18:23', '18:38', '18:58', '19:18', '19:38', '19:58', '20:16', '20:36', '21:06']}, {'name': 'Kayapa Toki 10', 'times': ['06:37', '06:57', '07:18', '07:28', '07:38', '07:48', '07:58', '08:08', '08:18', '08:28', '08:43', '08:58', '09:13', '09:28', '09:48', '10:07', '10:27', '10:47', '11:07', '11:37', '12:07', '12:37', '13:07', '13:37', '14:07', '14:37', '15:08', '15:38', '16:08', '16:23', '16:38', '16:53', '17:08', '17:23', '17:38', '17:53', '18:08', '18:23', '18:38', '18:58', '19:18', '19:38', '19:58', '20:16', '20:36', '21:06']}, {'name': 'Kayapa Toki 11', 'times': ['06:37', '06:57', '07:19', '07:29', '07:39', '07:49', '07:59', '08:09', '08:19', '08:29', '08:44', '08:59', '09:14', '09:29', '09:49', '10:08', '10:28', '10:48', '11:08', '11:38', '12:08', '12:38', '13:08', '13:38', '14:08', '14:38', '15:09', '15:39', '16:09', '16:24', '16:39', '16:54', '17:09', '17:24', '17:39', '17:54', '18:09', '18:24', '18:39', '18:59', '19:19', '19:39', '19:59', '20:17', '20:37', '21:07']}, {'name': 'Atlı Çayır Blv. 1', 'times': ['06:38', '06:58', '07:21', '07:31', '07:41', '07:51', '08:01', '08:11', '08:21', '08:31', '08:46', '09:01', '09:16', '09:31', '09:51', '10:09', '10:29', '10:49', '11:09', '11:39', '12:09', '12:39', '13:09', '13:39', '14:09', '14:39', '15:11', '15:41', '16:11', '16:26', '16:41', '16:56', '17:11', '17:26', '17:41', '17:56', '18:11', '18:26', '18:41', '19:01', '19:21', '19:41', '20:01', '20:18', '20:38', '21:08']}, {'name': 'Atlı Çayır Blv. 7', 'times': ['06:39', '06:59', '07:22', '07:32', '07:42', '07:52', '08:02', '08:12', '08:22', '08:32', '08:47', '09:02', '09:17', '09:32', '09:52', '10:10', '10:30', '10:50', '11:10', '11:40', '12:10', '12:40', '13:10', '13:40', '14:10', '14:40', '15:12', '15:42', '16:12', '16:27', '16:42', '16:57', '17:12', '17:27', '17:42', '17:57', '18:12', '18:27', '18:42', '19:02', '19:22', '19:42', '20:01', '20:19', '20:39', '21:09']}, {'name': 'Atlı Çayır Blv. 5', 'times': ['06:40', '07:00', '07:23', '07:33', '07:43', '07:53', '08:03', '08:13', '08:23', '08:33', '08:48', '09:03', '09:18', '09:33', '09:53', '10:11', '10:31', '10:51', '11:11', '11:41', '12:11', '12:41', '13:11', '13:41', '14:11', '14:41', '15:13', '15:43', '16:13', '16:28', '16:43', '16:58', '17:13', '17:28', '17:43', '17:58', '18:13', '18:28', '18:43', '19:03', '19:23', '19:43', '20:02', '20:20', '20:40', '21:10']}, {'name': 'Atlı Çayır Blv. 3', 'times': ['06:41', '07:01', '07:24', '07:34', '07:44', '07:54', '08:04', '08:14', '08:24', '08:34', '08:49', '09:04', '09:19', '09:34', '09:54', '10:11', '10:31', '10:51', '11:11', '11:41', '12:11', '12:41', '13:11', '13:41', '14:11', '14:41', '15:14', '15:44', '16:14', '16:29', '16:44', '16:59', '17:14', '17:29', '17:44', '17:59', '18:14', '18:29', '18:44', '19:04', '19:24', '19:44', '20:03', '20:20', '20:40', '21:10']}, {'name': 'Kayapa Toki Yolu 6', 'times': ['06:42', '07:03', '07:26', '07:36', '07:46', '07:56', '08:06', '08:16', '08:26', '08:36', '08:51', '09:06', '09:21', '09:36', '09:56', '10:13', '10:33', '10:53', '11:13', '11:43', '12:13', '12:43', '13:13', '13:43', '14:13', '14:43', '15:16', '15:46', '16:16', '16:31', '16:46', '17:01', '17:16', '17:31', '17:46', '18:01', '18:16', '18:31', '18:46', '19:06', '19:26', '19:46', '20:05', '20:22', '20:42', '21:12']}, {'name': 'Kayapa 14', 'times': ['06:43', '07:04', '07:27', '07:37', '07:47', '07:57', '08:07', '08:17', '08:27', '08:37', '08:52', '09:07', '09:22', '09:37', '09:57', '10:14', '10:34', '10:54', '11:14', '11:44', '12:14', '12:44', '13:14', '13:44', '14:14', '14:44', '15:17', '15:47', '16:17', '16:32', '16:47', '17:02', '17:17', '17:32', '17:47', '18:02', '18:17', '18:32', '18:47', '19:07', '19:27', '19:47', '20:05', '20:23', '20:43', '21:13']}, {'name': 'Kayapa 10', 'times': ['06:44', '07:05', '07:27', '07:37', '07:47', '07:57', '08:07', '08:17', '08:27', '08:37', '08:52', '09:07', '09:22', '09:37', '09:57', '10:15', '10:35', '10:55', '11:15', '11:45', '12:15', '12:45', '13:15', '13:45', '14:15', '14:45', '15:17', '15:47', '16:17', '16:32', '16:47', '17:02', '17:17', '17:32', '17:47', '18:02', '18:17', '18:32', '18:47', '19:07', '19:27', '19:47', '20:06', '20:23', '20:43', '21:13']}, {'name': 'Mehmet Akif Ersoy Cd. 1', 'times': ['06:45', '07:06', '07:29', '07:39', '07:49', '07:59', '08:09', '08:19', '08:29', '08:39', '08:54', '09:09', '09:24', '09:39', '09:59', '10:16', '10:36', '10:56', '11:16', '11:46', '12:16', '12:46', '13:16', '13:46', '14:16', '14:46', '15:19', '15:49', '16:19', '16:34', '16:49', '17:04', '17:19', '17:34', '17:49', '18:04', '18:19', '18:34', '18:49', '19:09', '19:29', '19:49', '20:07', '20:24', '20:44', '21:14']}, {'name': 'Kayapa 9', 'times': ['06:45', '07:07', '07:29', '07:39', '07:49', '07:59', '08:09', '08:19', '08:29', '08:39', '08:54', '09:09', '09:24', '09:39', '09:59', '10:16', '10:36', '10:56', '11:16', '11:46', '12:16', '12:46', '13:16', '13:46', '14:16', '14:46', '15:19', '15:49', '16:19', '16:34', '16:49', '17:04', '17:19', '17:34', '17:49', '18:04', '18:19', '18:34', '18:49', '19:09', '19:29', '19:49', '20:07', '20:25', '20:45', '21:15']}, {'name': 'Kayapa 7', 'times': ['06:46', '07:08', '07:31', '07:41', '07:51', '08:01', '08:11', '08:21', '08:31', '08:41', '08:56', '09:11', '09:26', '09:41', '10:01', '10:17', '10:37', '10:57', '11:17', '11:47', '12:17', '12:47', '13:17', '13:47', '14:17', '14:47', '15:21', '15:51', '16:21', '16:36', '16:51', '17:06', '17:21', '17:36', '17:51', '18:06', '18:21', '18:36', '18:51', '19:11', '19:31', '19:51', '20:09', '20:26', '20:46', '21:16']}, {'name': 'Kayapa Yolu 2', 'times': ['06:47', '07:09', '07:32', '07:42', '07:52', '08:02', '08:12', '08:22', '08:32', '08:42', '08:57', '09:12', '09:27', '09:42', '10:02', '10:18', '10:38', '10:58', '11:18', '11:48', '12:18', '12:48', '13:18', '13:48', '14:18', '14:48', '15:22', '15:52', '16:22', '16:37', '16:52', '17:07', '17:22', '17:37', '17:52', '18:07', '18:22', '18:37', '18:52', '19:12', '19:32', '19:52', '20:09', '20:27', '20:47', '21:17']}, {'name': 'Kayapa 6', 'times': ['06:48', '07:10', '07:33', '07:43', '07:53', '08:03', '08:13', '08:23', '08:33', '08:43', '08:58', '09:13', '09:28', '09:43', '10:03', '10:19', '10:39', '10:59', '11:19', '11:49', '12:19', '12:49', '13:19', '13:49', '14:19', '14:49', '15:23', '15:53', '16:23', '16:38', '16:53', '17:08', '17:23', '17:38', '17:53', '18:08', '18:23', '18:38', '18:53', '19:13', '19:33', '19:53', '20:10', '20:28', '20:48', '21:18']}, {'name': 'Tahtalı 15', 'times': ['06:49', '07:11', '07:34', '07:44', '07:54', '08:04', '08:14', '08:24', '08:34', '08:44', '08:59', '09:14', '09:29', '09:44', '10:04', '10:20', '10:40', '11:00', '11:20', '11:50', '12:20', '12:50', '13:20', '13:50', '14:20', '14:50', '15:24', '15:54', '16:24', '16:39', '16:54', '17:09', '17:24', '17:39', '17:54', '18:09', '18:24', '18:39', '18:54', '19:14', '19:34', '19:54', '20:11', '20:29', '20:49', '21:19']}, {'name': 'Tahtalı 13', 'times': ['06:49', '07:12', '07:35', '07:45', '07:55', '08:05', '08:15', '08:25', '08:35', '08:45', '09:00', '09:15', '09:30', '09:45', '10:04', '10:21', '10:41', '11:01', '11:21', '11:51', '12:21', '12:51', '13:21', '13:51', '14:21', '14:51', '15:25', '15:55', '16:25', '16:40', '16:55', '17:10', '17:25', '17:40', '17:55', '18:10', '18:25', '18:40', '18:55', '19:15', '19:35', '19:55', '20:12', '20:29', '20:49', '21:19']}, {'name': 'Tahtalı 11', 'times': ['06:51', '07:14', '07:37', '07:47', '07:57', '08:07', '08:17', '08:27', '08:37', '08:47', '09:02', '09:17', '09:32', '09:47', '10:06', '10:22', '10:42', '11:02', '11:22', '11:52', '12:22', '12:52', '13:22', '13:52', '14:22', '14:52', '15:27', '15:57', '16:27', '16:42', '16:57', '17:12', '17:27', '17:42', '17:57', '18:12', '18:27', '18:42', '18:57', '19:17', '19:37', '19:57', '20:13', '20:30', '20:50', '21:20']}, {'name': 'Tahtalı 5', 'times': ['06:51', '07:15', '07:38', '07:48', '07:58', '08:08', '08:18', '08:28', '08:38', '08:48', '09:03', '09:18', '09:33', '09:48', '10:06', '10:23', '10:43', '11:03', '11:23', '11:53', '12:23', '12:53', '13:23', '13:53', '14:23', '14:53', '15:28', '15:58', '16:28', '16:43', '16:58', '17:13', '17:28', '17:43', '17:58', '18:13', '18:28', '18:43', '18:58', '19:18', '19:38', '19:58', '20:14', '20:31', '20:51', '21:21']}, {'name': 'Tahtalı 9', 'times': ['06:52', '07:16', '07:38', '07:48', '07:58', '08:08', '08:18', '08:28', '08:38', '08:48', '09:03', '09:18', '09:33', '09:48', '10:07', '10:24', '10:44', '11:04', '11:24', '11:54', '12:24', '12:54', '13:24', '13:54', '14:24', '14:54', '15:28', '15:58', '16:28', '16:43', '16:58', '17:13', '17:28', '17:43', '17:58', '18:13', '18:28', '18:43', '18:58', '19:18', '19:38', '19:58', '20:14', '20:32', '20:52', '21:22']}, {'name': 'Tahtalı 2', 'times': ['06:52', '07:16', '07:39', '07:49', '07:59', '08:09', '08:19', '08:29', '08:39', '08:49', '09:04', '09:19', '09:34', '09:49', '10:07', '10:24', '10:44', '11:04', '11:24', '11:54', '12:24', '12:54', '13:24', '13:54', '14:24', '14:54', '15:29', '15:59', '16:29', '16:44', '16:59', '17:14', '17:29', '17:44', '17:59', '18:14', '18:29', '18:44', '18:59', '19:19', '19:39', '19:59', '20:15', '20:32', '20:52', '21:22']}, {'name': 'Tahtalı 1', 'times': ['06:53', '07:17', '07:40', '07:50', '08:00', '08:10', '08:20', '08:30', '08:40', '08:50', '09:05', '09:20', '09:35', '09:50', '10:09', '10:25', '10:45', '11:05', '11:25', '11:55', '12:25', '12:55', '13:25', '13:55', '14:25', '14:55', '15:30', '16:00', '16:30', '16:45', '17:00', '17:15', '17:30', '17:45', '18:00', '18:15', '18:30', '18:45', '19:00', '19:20', '19:40', '20:00', '20:16', '20:33', '20:53', '21:23']}, {'name': 'Tahtalı 8', 'times': ['06:54', '07:18', '07:41', '07:51', '08:01', '08:11', '08:21', '08:31', '08:41', '08:51', '09:06', '09:21', '09:36', '09:51', '10:09', '10:26', '10:46', '11:06', '11:26', '11:56', '12:26', '12:56', '13:26', '13:56', '14:26', '14:56', '15:31', '16:01', '16:31', '16:46', '17:01', '17:16', '17:31', '17:46', '18:01', '18:16', '18:31', '18:46', '19:01', '19:21', '19:41', '20:01', '20:16', '20:34', '20:54', '21:24']}, {'name': 'Yaylacık 18 (Nilüfer)', 'times': ['06:55', '07:20', '07:42', '07:52', '08:02', '08:12', '08:22', '08:32', '08:42', '08:52', '09:07', '09:22', '09:37', '09:52', '10:10', '10:27', '10:47', '11:07', '11:27', '11:57', '12:27', '12:57', '13:27', '13:57', '14:27', '14:57', '15:32', '16:02', '16:32', '16:47', '17:02', '17:17', '17:32', '17:47', '18:02', '18:17', '18:32', '18:47', '19:02', '19:22', '19:42', '20:02', '20:17', '20:35', '20:55', '21:25']}, {'name': 'Yaylacık 7 (Nilüfer)', 'times': ['06:56', '07:21', '07:43', '07:53', '08:03', '08:13', '08:23', '08:33', '08:43', '08:53', '09:08', '09:23', '09:38', '09:53', '10:11', '10:28', '10:48', '11:08', '11:28', '11:58', '12:28', '12:58', '13:28', '13:58', '14:28', '14:58', '15:33', '16:03', '16:33', '16:48', '17:03', '17:18', '17:33', '17:48', '18:03', '18:18', '18:33', '18:48', '19:03', '19:23', '19:43', '20:03', '20:18', '20:36', '20:56', '21:26']}, {'name': 'Yaylacık 9 (Nilüfer)', 'times': ['06:56', '07:21', '07:44', '07:54', '08:04', '08:14', '08:24', '08:34', '08:44', '08:54', '09:09', '09:24', '09:39', '09:54', '10:12', '10:28', '10:48', '11:08', '11:28', '11:58', '12:28', '12:58', '13:28', '13:58', '14:28', '14:58', '15:34', '16:04', '16:34', '16:49', '17:04', '17:19', '17:34', '17:49', '18:04', '18:19', '18:34', '18:49', '19:04', '19:24', '19:44', '20:03', '20:19', '20:36', '20:56', '21:26']}, {'name': 'Yaylacık 12 (Nilüfer)', 'times': ['06:57', '07:22', '07:44', '07:54', '08:04', '08:14', '08:24', '08:34', '08:44', '08:54', '09:09', '09:24', '09:39', '09:54', '10:12', '10:29', '10:49', '11:09', '11:29', '11:59', '12:29', '12:59', '13:29', '13:59', '14:29', '14:59', '15:34', '16:04', '16:34', '16:49', '17:04', '17:19', '17:34', '17:49', '18:04', '18:19', '18:34', '18:49', '19:04', '19:24', '19:44', '20:03', '20:19', '20:36', '20:56', '21:26']}, {'name': 'Yaylacık 3 (Nilüfer)', 'times': ['06:57', '07:22', '07:45', '07:55', '08:05', '08:15', '08:25', '08:35', '08:45', '08:55', '09:10', '09:25', '09:40', '09:55', '10:13', '10:29', '10:49', '11:09', '11:29', '11:59', '12:29', '12:59', '13:29', '13:59', '14:29', '14:59', '15:35', '16:05', '16:35', '16:50', '17:05', '17:20', '17:35', '17:50', '18:05', '18:20', '18:35', '18:50', '19:05', '19:25', '19:45', '20:04', '20:19', '20:37', '20:57', '21:27']}, {'name': 'Yaylacık 16 (Nilüfer)', 'times': ['06:57', '07:23', '07:45', '07:55', '08:05', '08:15', '08:25', '08:35', '08:45', '08:55', '09:10', '09:25', '09:40', '09:55', '10:13', '10:30', '10:50', '11:10', '11:30', '12:00', '12:30', '13:00', '13:30', '14:00', '14:30', '15:00', '15:35', '16:05', '16:35', '16:50', '17:05', '17:20', '17:35', '17:50', '18:05', '18:20', '18:35', '18:50', '19:05', '19:25', '19:45', '20:04', '20:20', '20:37', '20:57', '21:27']}, {'name': 'Yaylacık 15 (Nilüfer)', 'times': ['06:58', '07:23', '07:46', '07:56', '08:06', '08:16', '08:26', '08:36', '08:46', '08:56', '09:11', '09:26', '09:41', '09:56', '10:13', '10:30', '10:50', '11:10', '11:30', '12:00', '12:30', '13:00', '13:30', '14:00', '14:30', '15:00', '15:36', '16:06', '16:36', '16:51', '17:06', '17:21', '17:36', '17:51', '18:06', '18:21', '18:36', '18:51', '19:06', '19:26', '19:46', '20:04', '20:20', '20:37', '20:57', '21:27']}, {'name': 'Yaylacık Yolu Cd. 6', 'times': ['06:58', '07:24', '07:47', '07:57', '08:07', '08:17', '08:27', '08:37', '08:47', '08:57', '09:12', '09:27', '09:42', '09:57', '10:14', '10:31', '10:51', '11:11', '11:31', '12:01', '12:31', '13:01', '13:31', '14:01', '14:31', '15:01', '15:37', '16:07', '16:37', '16:52', '17:07', '17:22', '17:37', '17:52', '18:07', '18:22', '18:37', '18:52', '19:07', '19:27', '19:47', '20:05', '20:21', '20:38', '20:58', '21:28']}, {'name': 'Yaylacık Yolu Cd. 4', 'times': ['06:59', '07:25', '07:48', '07:58', '08:08', '08:18', '08:28', '08:38', '08:48', '08:58', '09:13', '09:28', '09:43', '09:58', '10:15', '10:32', '10:52', '11:12', '11:32', '12:02', '12:32', '13:02', '13:32', '14:02', '14:32', '15:02', '15:38', '16:08', '16:38', '16:53', '17:08', '17:23', '17:38', '17:53', '18:08', '18:23', '18:38', '18:53', '19:08', '19:28', '19:48', '20:06', '20:22', '20:39', '20:59', '21:29']}, {'name': 'Yaylacık Yolu Cd. 2', 'times': ['07:00', '07:26', '07:49', '07:59', '08:09', '08:19', '08:29', '08:39', '08:49', '08:59', '09:14', '09:29', '09:44', '09:59', '10:16', '10:32', '10:52', '11:12', '11:32', '12:02', '12:32', '13:02', '13:32', '14:02', '14:32', '15:03', '15:39', '16:09', '16:39', '16:54', '17:09', '17:24', '17:39', '17:54', '18:09', '18:24', '18:39', '18:54', '19:09', '19:29', '19:49', '20:07', '20:22', '20:40', '21:00', '21:30']}, {'name': 'Koşuyolu Cd. 4', 'times': ['07:01', '07:27', '07:49', '07:59', '08:09', '08:19', '08:29', '08:39', '08:49', '08:59', '09:14', '09:29', '09:44', '09:59', '10:16', '10:33', '10:53', '11:13', '11:33', '12:03', '12:33', '13:03', '13:33', '14:03', '14:33', '15:04', '15:39', '16:09', '16:39', '16:54', '17:09', '17:24', '17:39', '17:54', '18:09', '18:24', '18:39', '18:54', '19:09', '19:29', '19:49', '20:07', '20:23', '20:40', '21:00', '21:30']}, {'name': 'Koşuyolu Cd. 2', 'times': ['07:02', '07:28', '07:51', '08:01', '08:11', '08:21', '08:31', '08:41', '08:51', '09:01', '09:16', '09:31', '09:46', '10:01', '10:17', '10:34', '10:54', '11:14', '11:34', '12:04', '12:34', '13:04', '13:34', '14:04', '14:34', '15:05', '15:41', '16:11', '16:41', '16:56', '17:11', '17:26', '17:41', '17:56', '18:11', '18:26', '18:41', '18:56', '19:11', '19:31', '19:51', '20:08', '20:24', '20:41', '21:01', '21:31']}, {'name': 'Çali Meydani', 'times': ['07:03', '07:29', '07:51', '08:01', '08:11', '08:21', '08:31', '08:41', '08:51', '09:01', '09:16', '09:31', '09:46', '10:01', '10:18', '10:35', '10:55', '11:15', '11:35', '12:05', '12:35', '13:05', '13:35', '14:05', '14:35', '15:05', '15:41', '16:11', '16:41', '16:56', '17:11', '17:26', '17:41', '17:56', '18:11', '18:26', '18:41', '18:56', '19:11', '19:31', '19:51', '20:09', '20:24', '20:42', '21:02', '21:32']}, {'name': 'Çali 4', 'times': ['07:03', '07:29', '07:52', '08:02', '08:12', '08:22', '08:32', '08:42', '08:52', '09:02', '09:17', '09:32', '09:47', '10:02', '10:19', '10:35', '10:55', '11:15', '11:35', '12:05', '12:35', '13:05', '13:35', '14:05', '14:35', '15:06', '15:42', '16:12', '16:42', '16:57', '17:12', '17:27', '17:42', '17:57', '18:12', '18:27', '18:42', '18:57', '19:12', '19:32', '19:52', '20:09', '20:25', '20:42', '21:02', '21:32']}, {'name': 'Çali Mezarliği', 'times': ['07:04', '07:30', '07:53', '08:03', '08:13', '08:23', '08:33', '08:43', '08:53', '09:03', '09:18', '09:33', '09:48', '10:02', '10:19', '10:36', '10:56', '11:16', '11:36', '12:06', '12:36', '13:06', '13:36', '14:06', '14:36', '15:07', '15:43', '16:13', '16:43', '16:58', '17:13', '17:28', '17:43', '17:58', '18:13', '18:28', '18:43', '18:58', '19:13', '19:33', '19:53', '20:10', '20:25', '20:43', '21:03', '21:33']}, {'name': 'Çali 5', 'times': ['07:05', '07:31', '07:54', '08:04', '08:14', '08:24', '08:34', '08:44', '08:54', '09:04', '09:19', '09:34', '09:49', '10:03', '10:20', '10:36', '10:56', '11:16', '11:36', '12:06', '12:36', '13:06', '13:36', '14:06', '14:36', '15:08', '15:44', '16:14', '16:44', '16:59', '17:14', '17:29', '17:44', '17:59', '18:14', '18:29', '18:44', '18:59', '19:14', '19:34', '19:54', '20:10', '20:26', '20:43', '21:03', '21:33']}, {'name': 'Çali Kapali Yüzme Havuzu 1', 'times': ['07:06', '07:32', '07:55', '08:05', '08:15', '08:25', '08:35', '08:45', '08:55', '09:05', '09:20', '09:35', '09:50', '10:04', '10:21', '10:37', '10:57', '11:17', '11:37', '12:07', '12:37', '13:07', '13:37', '14:07', '14:37', '15:09', '15:45', '16:15', '16:45', '17:00', '17:15', '17:30', '17:45', '18:00', '18:15', '18:30', '18:45', '19:00', '19:15', '19:35', '19:55', '20:11', '20:27', '20:44', '21:04', '21:34']}, {'name': 'Çali 6', 'times': ['07:06', '07:32', '07:55', '08:05', '08:15', '08:25', '08:35', '08:45', '08:55', '09:05', '09:20', '09:35', '09:50', '10:04', '10:21', '10:38', '10:58', '11:18', '11:38', '12:08', '12:38', '13:08', '13:38', '14:08', '14:38', '15:09', '15:45', '16:15', '16:45', '17:00', '17:15', '17:30', '17:45', '18:00', '18:15', '18:30', '18:45', '19:00', '19:15', '19:35', '19:55', '20:12', '20:27', '20:45', '21:05', '21:35']}, {'name': 'Ömer Biltekin Caddesi 31', 'times': ['07:07', '07:33', '07:56', '08:06', '08:16', '08:26', '08:36', '08:46', '08:56', '09:06', '09:21', '09:36', '09:51', '10:05', '10:22', '10:38', '10:58', '11:18', '11:38', '12:08', '12:38', '13:08', '13:38', '14:08', '14:38', '15:10', '15:46', '16:16', '16:46', '17:01', '17:16', '17:31', '17:46', '18:01', '18:16', '18:31', '18:46', '19:01', '19:16', '19:36', '19:56', '20:12', '20:28', '20:45', '21:05', '21:35']}, {'name': 'Dere Sk. 6', 'times': ['07:08', '07:34', '07:57', '08:07', '08:17', '08:27', '08:37', '08:47', '08:57', '09:07', '09:22', '09:37', '09:52', '10:06', '10:23', '10:39', '10:59', '11:19', '11:39', '12:09', '12:39', '13:09', '13:39', '14:09', '14:39', '15:11', '15:47', '16:17', '16:47', '17:02', '17:17', '17:32', '17:47', '18:02', '18:17', '18:32', '18:47', '19:02', '19:17', '19:37', '19:57', '20:13', '20:28', '20:46', '21:06', '21:36']}, {'name': 'Dere Sk. 2', 'times': ['07:09', '07:35', '07:58', '08:08', '08:18', '08:28', '08:38', '08:48', '08:58', '09:08', '09:23', '09:38', '09:53', '10:07', '10:24', '10:40', '11:00', '11:20', '11:40', '12:10', '12:40', '13:10', '13:40', '14:10', '14:40', '15:12', '15:48', '16:18', '16:48', '17:03', '17:18', '17:33', '17:48', '18:03', '18:18', '18:33', '18:48', '19:03', '19:18', '19:38', '19:58', '20:14', '20:30', '20:47', '21:07', '21:37']}, {'name': 'Dere Cd.2', 'times': ['07:10', '07:36', '07:59', '08:09', '08:19', '08:29', '08:39', '08:49', '08:59', '09:09', '09:24', '09:39', '09:54', '10:08', '10:24', '10:41', '11:01', '11:21', '11:41', '12:11', '12:41', '13:11', '13:41', '14:11', '14:41', '15:13', '15:49', '16:19', '16:49', '17:04', '17:19', '17:34', '17:49', '18:04', '18:19', '18:34', '18:49', '19:04', '19:19', '19:39', '19:59', '20:15', '20:30', '20:48', '21:08', '21:38']}, {'name': 'Demirci Cd. 19', 'times': ['07:12', '07:38', '08:01', '08:11', '08:21', '08:31', '08:41', '08:51', '09:01', '09:11', '09:26', '09:41', '09:56', '10:09', '10:26', '10:42', '11:02', '11:22', '11:42', '12:12', '12:42', '13:12', '13:42', '14:12', '14:42', '15:15', '15:51', '16:21', '16:51', '17:06', '17:21', '17:36', '17:51', '18:06', '18:21', '18:36', '18:51', '19:06', '19:21', '19:41', '20:01', '20:16', '20:32', '20:49', '21:09', '21:39']}, {'name': 'Demirci Cd. 13', 'times': ['07:13', '07:39', '08:02', '08:12', '08:22', '08:32', '08:42', '08:52', '09:02', '09:12', '09:27', '09:42', '09:57', '10:10', '10:27', '10:43', '11:03', '11:23', '11:43', '12:13', '12:43', '13:13', '13:43', '14:13', '14:43', '15:16', '15:52', '16:22', '16:52', '17:07', '17:22', '17:37', '17:52', '18:07', '18:22', '18:37', '18:52', '19:07', '19:22', '19:42', '20:02', '20:17', '20:32', '20:50', '21:10', '21:40']}, {'name': 'Demirci Cd. 9', 'times': ['07:14', '07:40', '08:03', '08:13', '08:23', '08:33', '08:43', '08:53', '09:03', '09:13', '09:28', '09:43', '09:58', '10:11', '10:28', '10:44', '11:04', '11:24', '11:44', '12:14', '12:44', '13:14', '13:44', '14:14', '14:44', '15:17', '15:53', '16:23', '16:53', '17:08', '17:23', '17:38', '17:53', '18:08', '18:23', '18:38', '18:53', '19:08', '19:23', '19:43', '20:02', '20:18', '20:33', '20:51', '21:11', '21:41']}, {'name': 'Demirci Cd. 11', 'times': ['07:15', '07:41', '08:04', '08:14', '08:24', '08:34', '08:44', '08:54', '09:04', '09:14', '09:29', '09:44', '09:59', '10:12', '10:28', '10:45', '11:05', '11:25', '11:45', '12:15', '12:45', '13:15', '13:45', '14:15', '14:45', '15:18', '15:54', '16:24', '16:54', '17:09', '17:24', '17:39', '17:54', '18:09', '18:24', '18:39', '18:54', '19:09', '19:24', '19:44', '20:03', '20:18', '20:34', '20:51', '21:11', '21:41']}, {'name': 'Demirci Cd. 17', 'times': ['07:16', '07:42', '08:05', '08:15', '08:25', '08:35', '08:45', '08:55', '09:05', '09:15', '09:30', '09:45', '10:00', '10:12', '10:29', '10:46', '11:06', '11:26', '11:46', '12:16', '12:46', '13:16', '13:46', '14:16', '14:46', '15:19', '15:55', '16:25', '16:55', '17:10', '17:25', '17:40', '17:55', '18:10', '18:25', '18:40', '18:55', '19:10', '19:25', '19:45', '20:04', '20:19', '20:34', '20:52', '21:12', '21:42']}, {'name': 'Demirci Cd. 10', 'times': ['07:17', '07:43', '08:05', '08:15', '08:25', '08:35', '08:45', '08:55', '09:05', '09:15', '09:30', '09:45', '10:00', '10:13', '10:30', '10:46', '11:06', '11:26', '11:46', '12:16', '12:46', '13:16', '13:46', '14:16', '14:46', '15:20', '15:55', '16:25', '16:55', '17:10', '17:25', '17:40', '17:55', '18:10', '18:25', '18:40', '18:55', '19:10', '19:25', '19:45', '20:04', '20:20', '20:35', '20:53', '21:13', '21:43']}, {'name': 'Çali Yolu 24', 'times': ['07:17', '07:43', '08:06', '08:16', '08:26', '08:36', '08:46', '08:56', '09:06', '09:16', '09:31', '09:46', '10:01', '10:13', '10:30', '10:47', '11:07', '11:27', '11:47', '12:17', '12:47', '13:17', '13:47', '14:17', '14:47', '15:20', '15:56', '16:26', '16:56', '17:11', '17:26', '17:41', '17:56', '18:11', '18:26', '18:41', '18:56', '19:11', '19:26', '19:46', '20:05', '20:20', '20:35', '20:53', '21:13', '21:43']}, {'name': 'Çali Yolu 25', 'times': ['07:18', '07:44', '08:07', '08:17', '08:27', '08:37', '08:47', '08:57', '09:07', '09:17', '09:32', '09:47', '10:02', '10:14', '10:31', '10:48', '11:08', '11:28', '11:48', '12:18', '12:48', '13:18', '13:48', '14:18', '14:48', '15:21', '15:57', '16:27', '16:57', '17:12', '17:27', '17:42', '17:57', '18:12', '18:27', '18:42', '18:57', '19:12', '19:27', '19:47', '20:06', '20:21', '20:36', '20:54', '21:14', '21:44']}, {'name': 'Çali Yolu 26', 'times': ['07:19', '07:45', '08:08', '08:18', '08:28', '08:38', '08:48', '08:58', '09:08', '09:18', '09:33', '09:48', '10:03', '10:15', '10:32', '10:48', '11:08', '11:28', '11:48', '12:18', '12:48', '13:18', '13:48', '14:18', '14:48', '15:22', '15:58', '16:28', '16:58', '17:13', '17:28', '17:43', '17:58', '18:13', '18:28', '18:43', '18:58', '19:13', '19:28', '19:48', '20:06', '20:22', '20:37', '20:55', '21:15', '21:45']}, {'name': 'Küçük Sanayi 4', 'times': ['07:21', '07:47', '08:10', '08:20', '08:30', '08:40', '08:50', '09:00', '09:10', '09:20', '09:35', '09:50', '10:04', '10:16', '10:33', '10:50', '11:10', '11:30', '11:50', '12:20', '12:50', '13:20', '13:50', '14:20', '14:50', '15:24', '16:00', '16:30', '17:00', '17:15', '17:30', '17:45', '18:00', '18:15', '18:30', '18:45', '19:00', '19:15', '19:30', '19:50', '20:08', '20:23', '20:38', '20:56', '21:16', '21:46']}, {'name': 'Küçük Sanayi 5', 'times': ['07:22', '07:48', '08:10', '08:20', '08:30', '08:40', '08:50', '09:00', '09:10', '09:20', '09:35', '09:50', '10:04', '10:17', '10:34', '10:50', '11:10', '11:30', '11:50', '12:20', '12:50', '13:20', '13:50', '14:20', '14:50', '15:25', '16:00', '16:30', '17:00', '17:15', '17:30', '17:45', '18:00', '18:15', '18:30', '18:45', '19:00', '19:15', '19:30', '19:50', '20:08', '20:23', '20:39', '20:56', '21:16', '21:46']}, {'name': 'Küçük Sanayi Cami 1', 'times': ['07:23', '07:49', '08:12', '08:22', '08:32', '08:42', '08:52', '09:02', '09:12', '09:22', '09:37', '09:52', '10:05', '10:18', '10:35', '10:51', '11:11', '11:31', '11:51', '12:21', '12:51', '13:21', '13:51', '14:21', '14:51', '15:26', '16:02', '16:32', '17:02', '17:17', '17:32', '17:47', '18:02', '18:17', '18:32', '18:47', '19:02', '19:17', '19:32', '19:52', '20:09', '20:24', '20:40', '20:57', '21:17', '21:47']}, {'name': 'Küçük Sanayi 1', 'times': ['07:24', '07:50', '08:13', '08:23', '08:33', '08:43', '08:53', '09:03', '09:13', '09:23', '09:38', '09:53', '10:06', '10:19', '10:36', '10:52', '11:12', '11:32', '11:52', '12:22', '12:52', '13:22', '13:52', '14:22', '14:52', '15:27', '16:03', '16:33', '17:03', '17:18', '17:33', '17:48', '18:03', '18:18', '18:33', '18:48', '19:03', '19:18', '19:33', '19:53', '20:10', '20:25', '20:41', '20:58', '21:18', '21:48']}, {'name': 'Küçük Sanayi Peron 4', 'times': ['07:25', '07:51', '08:14', '08:24', '08:34', '08:44', '08:54', '09:04', '09:14', '09:24', '09:39', '09:54', '10:08', '10:20', '10:37', '10:54', '11:14', '11:34', '11:54', '12:24', '12:54', '13:24', '13:54', '14:24', '14:54', '15:28', '16:04', '16:34', '17:04', '17:19', '17:34', '17:49', '18:04', '18:19', '18:34', '18:49', '19:04', '19:19', '19:34', '19:54', '20:11', '20:26', '20:42', '20:59', '21:19', '21:49']}], 'column_count': 46}}, 7168376: {'stops': [{'id': 46510448, 'name': 'Küçük Sanayi Peron 4'}, {'id': 1425773, 'name': 'Küçük Sanayi 3.Sk 1'}, {'id': 1424506, 'name': 'Küçük Sanayi Cami 2'}, {'id': 1421473, 'name': 'Küçük Sanayi 3'}, {'id': 46512603, 'name': 'Küçük Sanayi 6'}, {'id': 1541641610, 'name': 'Çali Yolu 4'}, {'id': 1541673601, 'name': 'Çali Yolu 6'}, {'id': 46513528, 'name': 'Demirci Cd. 18'}, {'id': 1373980, 'name': 'Demirci Cd. 1'}, {'id': 1370567, 'name': 'Demirci Cd. 6'}, {'id': 1373054, 'name': 'Demirci Cd. 12'}, {'id': 1371826, 'name': 'Demirci Cd. 14'}, {'id': 626432185, 'name': 'Doğan Cd.1'}, {'id': 46514454, 'name': 'Dere Sk. 1'}, {'id': 46511138, 'name': 'Dere Sk. 5'}, {'id': 1541641604, 'name': 'Çali 9'}, {'id': 1541641603, 'name': 'Çali 7'}, {'id': 1541639985, 'name': 'Çali Kapali Yüzme Havuzu 2'}, {'id': 1541639984, 'name': 'Çali 3'}, {'id': 1541639982, 'name': 'Çakmak Halil Cami'}, {'id': 1541639981, 'name': 'Orman İşletme Şefliği'}, {'id': 1541639979, 'name': 'Çali 2'}, {'id': 1541637815, 'name': 'Koşuyolu Cd. 1'}, {'id': 1541637609, 'name': 'Hürriyet Caddesi 1/A'}, {'id': 46511425, 'name': 'Yaylacık Yolu Cd. 1'}, {'id': 46511594, 'name': 'Yaylacık Yolu Cd. 3'}, {'id': 46511631, 'name': 'Yaylacık Yolu Cd. 5'}, {'id': 46511132, 'name': 'Yaylacık 19. Sk. 1'}, {'id': 46510157, 'name': 'Yaylacık 2 (Nilüfer)'}, {'id': 46513333, 'name': 'Yaylacık 17 (Nilüfer)'}, {'id': 46510160, 'name': 'Yaylacık 4 (Nilüfer)'}, {'id': 46512550, 'name': 'Yaylacık 13 (Nilüfer)'}, {'id': 46510161, 'name': 'Yaylacık 5 (Nilüfer)'}, {'id': 46510162, 'name': 'Yaylacık 6 (Nilüfer)'}, {'id': 46510164, 'name': 'Yaylacık 8 (Nilüfer)'}, {'id': 46510165, 'name': 'Tahtalı 7'}, {'id': 46515288, 'name': 'Tahtalı 6'}, {'id': 46515271, 'name': 'Tahtalı 3'}, {'id': 46513632, 'name': 'Tahtalı 14'}, {'id': 46515275, 'name': 'Tahtalı 4'}, {'id': 46510168, 'name': 'Tahtalı 10'}, {'id': 46510171, 'name': 'Tahtalı 12'}, {'id': 1180061220, 'name': 'Tahtalı 16'}, {'id': 46510173, 'name': 'Kayapa 1'}, {'id': 46513847, 'name': 'Kayapa Yolu 1'}, {'id': 46512088, 'name': 'Kayapa 8'}, {'id': 46510174, 'name': 'Kayapa 2'}, {'id': 46513311, 'name': 'Mehmet Akif Ersoy Cd. 2'}, {'id': 46513923, 'name': 'Kayapa 15'}, {'id': 46512094, 'name': 'Kayapa 11'}, {'id': 46513401, 'name': 'Kayapa Toki Yolu 4'}, {'id': 46514383, 'name': 'Atlı Çayır Blv. 4'}, {'id': 593967881, 'name': 'Atlı Çayır Blv. 6'}, {'id': 593963626, 'name': 'Atlı Çayır Blv. 12'}, {'id': 46514381, 'name': 'Atlı Çayır Blv. 2'}, {'id': 46512077, 'name': 'Kayapa Toki 2'}, {'id': 46512078, 'name': 'Kayapa Toki 3'}, {'id': 46510176, 'name': 'Kayapa Toki 1'}, {'id': 46512080, 'name': 'Kayapa Toki 6'}, {'id': 46512083, 'name': 'Kayapa Toki 8'}, {'id': 803959, 'name': 'Atlı Çayır Blv. 13'}, {'id': 768111713, 'name': 'Kayapa Toki Yolu 1'}, {'id': 1541210323, 'name': 'Uludağ Üniversitesi İstasyonu 2'}, {'id': 1541210322, 'name': 'Üniversite Kavşağı Yan Yol 2'}, {'id': 1437174, 'name': 'Uludağ Üniversitesi İstasyonu 4'}], 'table': {'rows': [{'name': 'Küçük Sanayi Peron 4', 'times': ['06:30', '06:40', '06:50', '07:10', '07:20', '07:30', '07:45', '08:00', '08:15', '08:30', '08:50', '09:30', '09:50', '10:10', '10:25', '11:00', '11:30', '12:30', '13:00', '13:30', '14:00', '14:30', '15:00', '15:30', '15:45', '16:00', '16:15', '16:30', '16:45', '17:00', '17:30', '17:50', '18:10', '18:30', '18:50', '19:10', '20:00']}, {'name': 'Küçük Sanayi 3.Sk 1', 'times': ['06:30', '06:40', '06:50', '07:10', '07:20', '07:30', '07:45', '08:00', '08:15', '08:30', '08:50', '09:30', '09:50', '10:10', '10:25', '11:00', '11:30', '12:30', '13:00', '13:30', '14:00', '14:30', '15:00', '15:30', '15:45', '16:00', '16:15', '16:30', '16:45', '17:00', '17:30', '17:50', '18:10', '18:30', '18:50', '19:10', '20:00']}, {'name': 'Küçük Sanayi Cami 2', 'times': ['06:31', '06:41', '06:51', '07:12', '07:22', '07:32', '07:47', '08:02', '08:17', '08:32', '08:52', '09:32', '09:52', '10:11', '10:26', '11:01', '11:31', '12:31', '13:01', '13:31', '14:01', '14:31', '15:02', '15:32', '15:47', '16:02', '16:17', '16:32', '16:47', '17:02', '17:32', '17:52', '18:12', '18:32', '18:52', '19:12', '20:01']}, {'name': 'Küçük Sanayi 3', 'times': ['06:32', '06:42', '06:52', '07:13', '07:23', '07:33', '07:48', '08:03', '08:18', '08:33', '08:53', '09:33', '09:53', '10:12', '10:27', '11:02', '11:32', '12:32', '13:02', '13:32', '14:02', '14:32', '15:03', '15:33', '15:48', '16:03', '16:18', '16:33', '16:48', '17:03', '17:33', '17:53', '18:13', '18:33', '18:53', '19:13', '20:02']}, {'name': 'Küçük Sanayi 6', 'times': ['06:33', '06:43', '06:53', '07:14', '07:24', '07:34', '07:49', '08:04', '08:19', '08:34', '08:54', '09:34', '09:54', '10:13', '10:28', '11:03', '11:33', '12:33', '13:03', '13:33', '14:03', '14:33', '15:04', '15:34', '15:49', '16:04', '16:19', '16:34', '16:49', '17:04', '17:34', '17:54', '18:14', '18:34', '18:54', '19:14', '20:03']}, {'name': 'Çali Yolu 4', 'times': ['06:34', '06:44', '06:54', '07:15', '07:25', '07:35', '07:50', '08:05', '08:20', '08:35', '08:55', '09:35', '09:55', '10:14', '10:29', '11:04', '11:34', '12:34', '13:04', '13:34', '14:04', '14:34', '15:05', '15:35', '15:50', '16:05', '16:20', '16:35', '16:50', '17:05', '17:35', '17:55', '18:15', '18:35', '18:55', '19:15', '20:04']}, {'name': 'Çali Yolu 6', 'times': ['06:34', '06:44', '06:54', '07:16', '07:26', '07:36', '07:51', '08:06', '08:21', '08:36', '08:56', '09:36', '09:56', '10:15', '10:30', '11:05', '11:35', '12:35', '13:05', '13:35', '14:05', '14:35', '15:06', '15:36', '15:51', '16:06', '16:21', '16:36', '16:51', '17:06', '17:36', '17:56', '18:16', '18:36', '18:56', '19:16', '20:04']}, {'name': 'Demirci Cd. 18', 'times': ['06:36', '06:46', '06:56', '07:18', '07:28', '07:38', '07:53', '08:08', '08:23', '08:38', '08:58', '09:38', '09:58', '10:17', '10:32', '11:07', '11:37', '12:37', '13:07', '13:37', '14:07', '14:37', '15:08', '15:38', '15:53', '16:08', '16:23', '16:38', '16:53', '17:08', '17:38', '17:58', '18:18', '18:38', '18:58', '19:18', '20:06']}, {'name': 'Demirci Cd. 1', 'times': ['06:37', '06:47', '06:57', '07:19', '07:29', '07:39', '07:54', '08:09', '08:24', '08:39', '08:59', '09:39', '09:59', '10:18', '10:33', '11:08', '11:38', '12:38', '13:08', '13:38', '14:08', '14:38', '15:09', '15:39', '15:54', '16:09', '16:24', '16:39', '16:54', '17:09', '17:39', '17:59', '18:19', '18:39', '18:59', '19:19', '20:07']}, {'name': 'Demirci Cd. 6', 'times': ['06:38', '06:48', '06:58', '07:20', '07:30', '07:40', '07:55', '08:10', '08:25', '08:40', '09:00', '09:40', '10:00', '10:18', '10:33', '11:08', '11:38', '12:38', '13:08', '13:38', '14:08', '14:38', '15:10', '15:40', '15:55', '16:10', '16:25', '16:40', '16:55', '17:10', '17:40', '18:00', '18:20', '18:40', '19:00', '19:20', '20:08']}, {'name': 'Demirci Cd. 12', 'times': ['06:38', '06:48', '06:58', '07:21', '07:31', '07:41', '07:56', '08:11', '08:26', '08:41', '09:01', '09:41', '10:01', '10:19', '10:34', '11:09', '11:39', '12:39', '13:09', '13:39', '14:09', '14:39', '15:11', '15:41', '15:56', '16:11', '16:26', '16:41', '16:56', '17:11', '17:41', '18:01', '18:21', '18:41', '19:01', '19:21', '20:08']}, {'name': 'Demirci Cd. 14', 'times': ['06:39', '06:49', '06:59', '07:22', '07:32', '07:42', '07:57', '08:12', '08:27', '08:42', '09:02', '09:42', '10:02', '10:20', '10:35', '11:10', '11:40', '12:40', '13:10', '13:40', '14:10', '14:40', '15:12', '15:42', '15:57', '16:12', '16:27', '16:42', '16:57', '17:12', '17:42', '18:02', '18:22', '18:42', '19:02', '19:22', '20:09']}, {'name': 'Doğan Cd.1', 'times': ['06:40', '06:50', '07:00', '07:23', '07:33', '07:43', '07:58', '08:13', '08:28', '08:43', '09:03', '09:43', '10:02', '10:21', '10:36', '11:11', '11:41', '12:41', '13:11', '13:41', '14:11', '14:41', '15:13', '15:43', '15:58', '16:13', '16:28', '16:43', '16:58', '17:13', '17:43', '18:03', '18:23', '18:43', '19:03', '19:23', '20:10']}, {'name': 'Dere Sk. 1', 'times': ['06:41', '06:51', '07:01', '07:25', '07:35', '07:45', '08:00', '08:15', '08:30', '08:45', '09:05', '09:45', '10:04', '10:22', '10:37', '11:12', '11:42', '12:42', '13:12', '13:42', '14:12', '14:42', '15:15', '15:45', '16:00', '16:15', '16:30', '16:45', '17:00', '17:15', '17:45', '18:05', '18:25', '18:45', '19:05', '19:25', '20:11']}, {'name': 'Dere Sk. 5', 'times': ['06:42', '06:52', '07:03', '07:26', '07:36', '07:46', '08:01', '08:16', '08:31', '08:46', '09:06', '09:46', '10:05', '10:23', '10:38', '11:13', '11:43', '12:43', '13:13', '13:43', '14:13', '14:43', '15:16', '15:46', '16:01', '16:16', '16:31', '16:46', '17:01', '17:16', '17:46', '18:06', '18:26', '18:46', '19:06', '19:26', '20:12']}, {'name': 'Çali 9', 'times': ['06:43', '06:53', '07:04', '07:27', '07:37', '07:47', '08:02', '08:17', '08:32', '08:47', '09:07', '09:47', '10:06', '10:24', '10:39', '11:14', '11:44', '12:44', '13:14', '13:44', '14:14', '14:44', '15:17', '15:47', '16:02', '16:17', '16:32', '16:47', '17:02', '17:17', '17:47', '18:07', '18:27', '18:47', '19:07', '19:27', '20:13']}, {'name': 'Çali 7', 'times': ['06:44', '06:54', '07:05', '07:28', '07:38', '07:48', '08:03', '08:18', '08:33', '08:48', '09:08', '09:48', '10:07', '10:25', '10:40', '11:15', '11:45', '12:45', '13:15', '13:45', '14:15', '14:45', '15:18', '15:48', '16:03', '16:18', '16:33', '16:48', '17:03', '17:18', '17:48', '18:08', '18:28', '18:48', '19:08', '19:28', '20:14']}, {'name': 'Çali Kapali Yüzme Havuzu 2', 'times': ['06:44', '06:54', '07:05', '07:29', '07:39', '07:49', '08:04', '08:19', '08:34', '08:49', '09:09', '09:49', '10:07', '10:25', '10:40', '11:15', '11:45', '12:45', '13:15', '13:45', '14:15', '14:45', '15:19', '15:49', '16:04', '16:19', '16:34', '16:49', '17:04', '17:19', '17:49', '18:09', '18:29', '18:49', '19:09', '19:29', '20:14']}, {'name': 'Çali 3', 'times': ['06:45', '06:55', '07:06', '07:29', '07:39', '07:49', '08:04', '08:19', '08:34', '08:49', '09:09', '09:49', '10:08', '10:26', '10:41', '11:16', '11:46', '12:46', '13:16', '13:46', '14:16', '14:46', '15:19', '15:49', '16:04', '16:19', '16:34', '16:49', '17:04', '17:19', '17:49', '18:09', '18:29', '18:49', '19:09', '19:29', '20:15']}, {'name': 'Çakmak Halil Cami', 'times': ['06:45', '06:55', '07:07', '07:30', '07:40', '07:50', '08:05', '08:20', '08:35', '08:50', '09:10', '09:50', '10:08', '10:26', '10:41', '11:16', '11:46', '12:46', '13:16', '13:46', '14:16', '14:46', '15:20', '15:50', '16:05', '16:20', '16:35', '16:50', '17:05', '17:20', '17:50', '18:10', '18:30', '18:50', '19:10', '19:30', '20:15']}, {'name': 'Orman İşletme Şefliği', 'times': ['06:46', '06:56', '07:07', '07:30', '07:40', '07:50', '08:05', '08:20', '08:35', '08:50', '09:10', '09:50', '10:09', '10:27', '10:42', '11:17', '11:47', '12:47', '13:17', '13:47', '14:17', '14:47', '15:20', '15:50', '16:05', '16:20', '16:35', '16:50', '17:05', '17:20', '17:50', '18:10', '18:30', '18:50', '19:10', '19:30', '20:16']}, {'name': 'Çali 2', 'times': ['06:46', '06:56', '07:08', '07:31', '07:41', '07:51', '08:06', '08:21', '08:36', '08:51', '09:11', '09:51', '10:09', '10:27', '10:42', '11:17', '11:47', '12:47', '13:17', '13:47', '14:17', '14:47', '15:21', '15:51', '16:06', '16:21', '16:36', '16:51', '17:06', '17:21', '17:51', '18:11', '18:31', '18:51', '19:11', '19:31', '20:16']}, {'name': 'Koşuyolu Cd. 1', 'times': ['06:47', '06:57', '07:09', '07:32', '07:42', '07:52', '08:07', '08:22', '08:37', '08:52', '09:12', '09:52', '10:10', '10:28', '10:43', '11:18', '11:48', '12:48', '13:18', '13:48', '14:18', '14:48', '15:22', '15:52', '16:07', '16:22', '16:37', '16:52', '17:07', '17:22', '17:52', '18:12', '18:32', '18:52', '19:12', '19:32', '20:17']}, {'name': 'Hürriyet Caddesi 1/A', 'times': ['06:47', '06:57', '07:10', '07:33', '07:43', '07:53', '08:08', '08:23', '08:38', '08:53', '09:13', '09:53', '10:11', '10:29', '10:44', '11:19', '11:49', '12:49', '13:19', '13:49', '14:19', '14:49', '15:23', '15:53', '16:08', '16:23', '16:38', '16:53', '17:08', '17:23', '17:53', '18:13', '18:33', '18:53', '19:13', '19:33', '20:17']}, {'name': 'Yaylacık Yolu Cd. 1', 'times': ['06:48', '06:58', '07:10', '07:34', '07:44', '07:54', '08:09', '08:24', '08:39', '08:54', '09:14', '09:54', '10:11', '10:30', '10:45', '11:20', '11:50', '12:50', '13:20', '13:50', '14:20', '14:50', '15:24', '15:54', '16:09', '16:24', '16:39', '16:54', '17:09', '17:24', '17:54', '18:14', '18:34', '18:54', '19:14', '19:34', '20:18']}, {'name': 'Yaylacık Yolu Cd. 3', 'times': ['06:49', '06:59', '07:11', '07:34', '07:44', '07:54', '08:09', '08:24', '08:39', '08:54', '09:14', '09:54', '10:12', '10:30', '10:45', '11:20', '11:50', '12:50', '13:20', '13:50', '14:20', '14:50', '15:24', '15:54', '16:09', '16:24', '16:39', '16:54', '17:09', '17:24', '17:54', '18:14', '18:34', '18:54', '19:14', '19:34', '20:19']}, {'name': 'Yaylacık Yolu Cd. 5', 'times': ['06:49', '06:59', '07:12', '07:35', '07:45', '07:55', '08:10', '08:25', '08:40', '08:55', '09:15', '09:55', '10:13', '10:31', '10:46', '11:21', '11:51', '12:51', '13:21', '13:51', '14:21', '14:51', '15:25', '15:55', '16:10', '16:25', '16:40', '16:55', '17:10', '17:25', '17:55', '18:15', '18:35', '18:55', '19:15', '19:35', '20:19']}, {'name': 'Yaylacık 19. Sk. 1', 'times': ['06:50', '07:00', '07:13', '07:36', '07:46', '07:56', '08:11', '08:26', '08:41', '08:56', '09:16', '09:56', '10:13', '10:32', '10:47', '11:22', '11:52', '12:52', '13:22', '13:52', '14:22', '14:52', '15:26', '15:56', '16:11', '16:26', '16:41', '16:56', '17:11', '17:26', '17:56', '18:16', '18:36', '18:56', '19:16', '19:36', '20:20']}, {'name': 'Yaylacık 2 (Nilüfer)', 'times': ['06:51', '07:01', '07:14', '07:37', '07:47', '07:57', '08:12', '08:27', '08:42', '08:57', '09:17', '09:57', '10:14', '10:32', '10:47', '11:22', '11:52', '12:52', '13:22', '13:52', '14:22', '14:52', '15:27', '15:57', '16:12', '16:27', '16:42', '16:57', '17:12', '17:27', '17:57', '18:17', '18:37', '18:57', '19:17', '19:37', '20:21']}, {'name': 'Yaylacık 17 (Nilüfer)', 'times': ['06:51', '07:01', '07:14', '07:37', '07:47', '07:57', '08:12', '08:27', '08:42', '08:57', '09:17', '09:57', '10:14', '10:33', '10:48', '11:23', '11:53', '12:53', '13:23', '13:53', '14:23', '14:53', '15:27', '15:57', '16:12', '16:27', '16:42', '16:57', '17:12', '17:27', '17:57', '18:17', '18:37', '18:57', '19:17', '19:37', '20:21']}, {'name': 'Yaylacık 4 (Nilüfer)', 'times': ['06:51', '07:01', '07:14', '07:38', '07:48', '07:58', '08:13', '08:28', '08:43', '08:58', '09:18', '09:58', '10:15', '10:33', '10:48', '11:23', '11:53', '12:53', '13:23', '13:53', '14:23', '14:53', '15:28', '15:58', '16:13', '16:28', '16:43', '16:58', '17:13', '17:28', '17:58', '18:18', '18:38', '18:58', '19:18', '19:38', '20:21']}, {'name': 'Yaylacık 13 (Nilüfer)', 'times': ['06:52', '07:02', '07:15', '07:38', '07:48', '07:58', '08:13', '08:28', '08:43', '08:58', '09:18', '09:58', '10:15', '10:33', '10:48', '11:23', '11:53', '12:53', '13:23', '13:53', '14:23', '14:53', '15:28', '15:58', '16:13', '16:28', '16:43', '16:58', '17:13', '17:28', '17:58', '18:18', '18:38', '18:58', '19:18', '19:38', '20:22']}, {'name': 'Yaylacık 5 (Nilüfer)', 'times': ['06:52', '07:02', '07:16', '07:39', '07:49', '07:59', '08:14', '08:29', '08:44', '08:59', '09:19', '09:59', '10:16', '10:34', '10:49', '11:24', '11:54', '12:54', '13:24', '13:54', '14:24', '14:54', '15:29', '15:59', '16:14', '16:29', '16:44', '16:59', '17:14', '17:29', '17:59', '18:19', '18:39', '18:59', '19:19', '19:39', '20:22']}, {'name': 'Yaylacık 6 (Nilüfer)', 'times': ['06:52', '07:03', '07:16', '07:39', '07:49', '07:59', '08:14', '08:29', '08:44', '08:59', '09:19', '09:59', '10:16', '10:34', '10:49', '11:24', '11:54', '12:54', '13:24', '13:54', '14:24', '14:54', '15:29', '15:59', '16:14', '16:29', '16:44', '16:59', '17:14', '17:29', '17:59', '18:19', '18:39', '18:59', '19:19', '19:39', '20:22']}, {'name': 'Yaylacık 8 (Nilüfer)', 'times': ['06:53', '07:04', '07:17', '07:40', '07:50', '08:00', '08:15', '08:30', '08:45', '09:00', '09:20', '10:00', '10:17', '10:35', '10:50', '11:25', '11:55', '12:55', '13:25', '13:55', '14:25', '14:55', '15:30', '16:00', '16:15', '16:30', '16:45', '17:00', '17:15', '17:30', '18:00', '18:20', '18:40', '19:00', '19:20', '19:40', '20:23']}, {'name': 'Tahtalı 7', 'times': ['06:54', '07:05', '07:18', '07:42', '07:52', '08:02', '08:17', '08:32', '08:47', '09:02', '09:22', '10:01', '10:18', '10:36', '10:51', '11:26', '11:56', '12:56', '13:26', '13:56', '14:26', '14:56', '15:32', '16:02', '16:17', '16:32', '16:47', '17:02', '17:17', '17:32', '18:02', '18:22', '18:42', '19:02', '19:22', '19:42', '20:24']}, {'name': 'Tahtalı 6', 'times': ['06:55', '07:06', '07:19', '07:43', '07:53', '08:03', '08:18', '08:33', '08:48', '09:03', '09:23', '10:02', '10:19', '10:37', '10:52', '11:27', '11:57', '12:57', '13:27', '13:57', '14:27', '14:57', '15:33', '16:03', '16:18', '16:33', '16:48', '17:03', '17:18', '17:33', '18:03', '18:23', '18:43', '19:03', '19:23', '19:43', '20:25']}, {'name': 'Tahtalı 3', 'times': ['06:56', '07:08', '07:21', '07:44', '07:54', '08:04', '08:19', '08:34', '08:49', '09:04', '09:24', '10:03', '10:20', '10:38', '10:53', '11:28', '11:58', '12:58', '13:28', '13:58', '14:28', '14:58', '15:34', '16:04', '16:19', '16:34', '16:49', '17:04', '17:19', '17:34', '18:04', '18:24', '18:44', '19:04', '19:24', '19:44', '20:26']}, {'name': 'Tahtalı 14', 'times': ['06:56', '07:08', '07:21', '07:44', '07:54', '08:04', '08:19', '08:34', '08:49', '09:04', '09:24', '10:04', '10:20', '10:39', '10:54', '11:29', '11:59', '12:59', '13:29', '13:59', '14:29', '14:59', '15:34', '16:04', '16:19', '16:34', '16:49', '17:04', '17:19', '17:34', '18:04', '18:24', '18:44', '19:04', '19:24', '19:44', '20:26']}, {'name': 'Tahtalı 4', 'times': ['06:57', '07:09', '07:22', '07:45', '07:55', '08:05', '08:20', '08:35', '08:50', '09:05', '09:25', '10:04', '10:21', '10:39', '10:54', '11:29', '11:59', '12:59', '13:29', '13:59', '14:29', '14:59', '15:35', '16:05', '16:20', '16:35', '16:50', '17:05', '17:20', '17:35', '18:05', '18:25', '18:45', '19:05', '19:25', '19:45', '20:27']}, {'name': 'Tahtalı 10', 'times': ['06:57', '07:09', '07:22', '07:45', '07:55', '08:05', '08:20', '08:35', '08:50', '09:05', '09:25', '10:05', '10:21', '10:40', '10:55', '11:30', '12:00', '13:00', '13:30', '14:00', '14:30', '15:00', '15:35', '16:05', '16:20', '16:35', '16:50', '17:05', '17:20', '17:35', '18:05', '18:25', '18:45', '19:05', '19:25', '19:45', '20:27']}, {'name': 'Tahtalı 12', 'times': ['06:59', '07:11', '07:24', '07:47', '07:57', '08:07', '08:22', '08:37', '08:52', '09:07', '09:27', '10:06', '10:23', '10:41', '10:56', '11:31', '12:01', '13:01', '13:31', '14:01', '14:31', '15:02', '15:37', '16:07', '16:22', '16:37', '16:52', '17:07', '17:22', '17:37', '18:07', '18:27', '18:47', '19:07', '19:27', '19:47', '20:29']}, {'name': 'Tahtalı 16', 'times': ['06:59', '07:12', '07:25', '07:48', '07:58', '08:08', '08:23', '08:38', '08:53', '09:08', '09:28', '10:07', '10:24', '10:42', '10:57', '11:32', '12:02', '13:02', '13:32', '14:02', '14:32', '15:02', '15:38', '16:08', '16:23', '16:38', '16:53', '17:08', '17:23', '17:38', '18:08', '18:28', '18:48', '19:08', '19:28', '19:48', '20:29']}, {'name': 'Kayapa 1', 'times': ['07:00', '07:13', '07:26', '07:49', '07:59', '08:09', '08:24', '08:39', '08:54', '09:09', '09:29', '10:08', '10:25', '10:43', '10:58', '11:33', '12:03', '13:03', '13:33', '14:03', '14:33', '15:03', '15:39', '16:09', '16:24', '16:39', '16:54', '17:09', '17:24', '17:39', '18:09', '18:29', '18:49', '19:09', '19:29', '19:49', '20:30']}, {'name': 'Kayapa Yolu 1', 'times': ['07:01', '07:14', '07:27', '07:50', '08:00', '08:10', '08:25', '08:40', '08:55', '09:10', '09:30', '10:09', '10:25', '10:44', '10:59', '11:34', '12:04', '13:04', '13:34', '14:04', '14:34', '15:04', '15:40', '16:10', '16:25', '16:40', '16:55', '17:10', '17:25', '17:40', '18:10', '18:30', '18:50', '19:10', '19:30', '19:50', '20:31']}, {'name': 'Kayapa 8', 'times': ['07:02', '07:15', '07:28', '07:52', '08:02', '08:12', '08:27', '08:42', '08:57', '09:12', '09:32', '10:10', '10:26', '10:45', '11:00', '11:35', '12:05', '13:05', '13:35', '14:05', '14:35', '15:06', '15:42', '16:12', '16:27', '16:42', '16:57', '17:12', '17:27', '17:42', '18:12', '18:32', '18:52', '19:12', '19:32', '19:52', '20:32']}, {'name': 'Kayapa 2', 'times': ['07:04', '07:17', '07:30', '07:53', '08:03', '08:13', '08:28', '08:43', '08:58', '09:13', '09:33', '10:11', '10:28', '10:46', '11:01', '11:36', '12:06', '13:06', '13:36', '14:06', '14:36', '15:07', '15:43', '16:13', '16:28', '16:43', '16:58', '17:13', '17:28', '17:43', '18:13', '18:33', '18:53', '19:13', '19:33', '19:53', '20:33']}, {'name': 'Mehmet Akif Ersoy Cd. 2', 'times': ['07:05', '07:18', '07:31', '07:54', '08:04', '08:14', '08:29', '08:44', '08:59', '09:14', '09:34', '10:12', '10:28', '10:47', '11:02', '11:37', '12:07', '13:07', '13:37', '14:07', '14:37', '15:08', '15:44', '16:14', '16:29', '16:44', '16:59', '17:14', '17:29', '17:44', '18:14', '18:34', '18:54', '19:14', '19:34', '19:54', '20:34']}, {'name': 'Kayapa 15', 'times': ['07:06', '07:19', '07:32', '07:55', '08:05', '08:15', '08:30', '08:45', '09:00', '09:15', '09:35', '10:13', '10:29', '10:48', '11:03', '11:38', '12:08', '13:08', '13:38', '14:08', '14:38', '15:09', '15:45', '16:15', '16:30', '16:45', '17:00', '17:15', '17:30', '17:45', '18:15', '18:35', '18:55', '19:15', '19:35', '19:55', '20:34']}, {'name': 'Kayapa 11', 'times': ['07:06', '07:19', '07:32', '07:56', '08:06', '08:16', '08:31', '08:46', '09:01', '09:16', '09:36', '10:13', '10:30', '10:48', '11:03', '11:38', '12:08', '13:08', '13:38', '14:08', '14:38', '15:10', '15:46', '16:16', '16:31', '16:46', '17:01', '17:16', '17:31', '17:46', '18:16', '18:36', '18:56', '19:16', '19:36', '19:56', '20:35']}, {'name': 'Kayapa Toki Yolu 4', 'times': ['07:07', '07:20', '07:33', '07:56', '08:06', '08:16', '08:31', '08:46', '09:01', '09:16', '09:36', '10:14', '10:31', '10:49', '11:04', '11:39', '12:09', '13:09', '13:39', '14:09', '14:39', '15:11', '15:46', '16:16', '16:31', '16:46', '17:01', '17:16', '17:31', '17:46', '18:16', '18:36', '18:56', '19:16', '19:36', '19:56', '20:36']}, {'name': 'Atlı Çayır Blv. 4', 'times': ['07:09', '07:22', '07:36', '07:59', '08:09', '08:19', '08:34', '08:49', '09:04', '09:19', '09:39', '10:16', '10:32', '10:51', '11:06', '11:41', '12:11', '13:11', '13:41', '14:11', '14:41', '15:13', '15:49', '16:19', '16:34', '16:49', '17:04', '17:19', '17:34', '17:49', '18:19', '18:39', '18:59', '19:19', '19:39', '19:59', '20:37']}, {'name': 'Atlı Çayır Blv. 6', 'times': ['07:10', '07:23', '07:37', '08:00', '08:10', '08:20', '08:35', '08:50', '09:05', '09:20', '09:40', '10:16', '10:33', '10:51', '11:06', '11:41', '12:11', '13:11', '13:41', '14:11', '14:41', '15:14', '15:50', '16:20', '16:35', '16:50', '17:05', '17:20', '17:35', '17:50', '18:20', '18:40', '19:00', '19:20', '19:40', '20:00', '20:38']}, {'name': 'Atlı Çayır Blv. 12', 'times': ['07:11', '07:24', '07:38', '08:01', '08:11', '08:21', '08:36', '08:51', '09:06', '09:21', '09:41', '10:17', '10:34', '10:52', '11:07', '11:42', '12:12', '13:12', '13:42', '14:12', '14:42', '15:15', '15:51', '16:21', '16:36', '16:51', '17:06', '17:21', '17:36', '17:51', '18:21', '18:41', '19:01', '19:21', '19:41', '20:00', '20:39']}, {'name': 'Atlı Çayır Blv. 2', 'times': ['07:12', '07:25', '07:39', '08:02', '08:12', '08:22', '08:37', '08:52', '09:07', '09:22', '09:42', '10:18', '10:35', '10:53', '11:08', '11:43', '12:13', '13:13', '13:43', '14:13', '14:43', '15:16', '15:52', '16:22', '16:37', '16:52', '17:07', '17:22', '17:37', '17:52', '18:22', '18:42', '19:02', '19:22', '19:42', '20:01', '20:40']}, {'name': 'Kayapa Toki 2', 'times': ['07:14', '07:27', '07:40', '08:03', '08:13', '08:23', '08:38', '08:53', '09:08', '09:23', '09:43', '10:19', '10:36', '10:54', '11:09', '11:44', '12:14', '13:14', '13:44', '14:14', '14:44', '15:17', '15:53', '16:23', '16:38', '16:53', '17:08', '17:23', '17:38', '17:53', '18:23', '18:43', '19:03', '19:23', '19:43', '20:02', '20:41']}, {'name': 'Kayapa Toki 3', 'times': ['07:15', '07:28', '07:41', '08:04', '08:14', '08:24', '08:39', '08:54', '09:09', '09:24', '09:44', '10:20', '10:37', '10:55', '11:10', '11:45', '12:15', '13:15', '13:45', '14:15', '14:45', '15:18', '15:54', '16:24', '16:39', '16:54', '17:09', '17:24', '17:39', '17:54', '18:24', '18:44', '19:04', '19:24', '19:44', '20:03', '20:41']}, {'name': 'Kayapa Toki 1', 'times': ['07:15', '07:28', '07:41', '08:04', '08:14', '08:24', '08:39', '08:54', '09:09', '09:24', '09:44', '10:20', '10:37', '10:55', '11:10', '11:45', '12:15', '13:15', '13:45', '14:15', '14:45', '15:19', '15:54', '16:24', '16:39', '16:54', '17:09', '17:24', '17:39', '17:54', '18:24', '18:44', '19:04', '19:24', '19:44', '20:03', '20:42']}, {'name': 'Kayapa Toki 6', 'times': ['07:16', '07:29', '07:42', '08:05', '08:15', '08:25', '08:40', '08:55', '09:10', '09:25', '09:45', '10:21', '10:38', '10:56', '11:11', '11:46', '12:16', '13:16', '13:46', '14:16', '14:46', '15:19', '15:55', '16:25', '16:40', '16:55', '17:10', '17:25', '17:40', '17:55', '18:25', '18:45', '19:05', '19:25', '19:45', '20:04', '20:42']}, {'name': 'Kayapa Toki 8', 'times': ['07:16', '07:29', '07:43', '08:06', '08:16', '08:26', '08:41', '08:56', '09:11', '09:26', '09:46', '10:21', '10:38', '10:56', '11:11', '11:46', '12:16', '13:16', '13:46', '14:16', '14:46', '15:20', '15:56', '16:26', '16:41', '16:56', '17:11', '17:26', '17:41', '17:56', '18:26', '18:46', '19:06', '19:26', '19:46', '20:04', '20:43']}, {'name': 'Atlı Çayır Blv. 13', 'times': ['07:18', '07:31', '07:44', '08:07', '08:17', '08:27', '08:42', '08:57', '09:12', '09:27', '09:47', '10:23', '10:39', '10:58', '11:13', '11:48', '12:18', '13:18', '13:48', '14:18', '14:48', '15:21', '15:57', '16:27', '16:42', '16:57', '17:12', '17:27', '17:42', '17:57', '18:27', '18:47', '19:07', '19:27', '19:47', '20:05', '20:44']}, {'name': 'Kayapa Toki Yolu 1', 'times': ['07:21', '07:34', '07:47', '08:10', '08:20', '08:30', '08:45', '09:00', '09:15', '09:30', '09:50', '10:25', '10:42', '11:00', '11:15', '11:50', '12:20', '13:20', '13:50', '14:20', '14:50', '15:24', '16:00', '16:30', '16:45', '17:00', '17:15', '17:30', '17:45', '18:00', '18:30', '18:50', '19:10', '19:30', '19:50', '20:08', '20:46']}, {'name': 'Uludağ Üniversitesi İstasyonu 2', 'times': ['07:23', '07:36', '07:49', '08:13', '08:23', '08:33', '08:48', '09:03', '09:18', '09:33', '09:53', '10:27', '10:44', '11:02', '11:17', '11:52', '12:22', '13:22', '13:52', '14:22', '14:52', '15:27', '16:03', '16:33', '16:48', '17:03', '17:18', '17:33', '17:48', '18:03', '18:33', '18:53', '19:13', '19:33', '19:53', '20:10', '20:48']}, {'name': 'Üniversite Kavşağı Yan Yol 2', 'times': ['07:26', '07:39', '07:52', '08:15', '08:25', '08:35', '08:50', '09:05', '09:20', '09:35', '09:55', '10:29', '10:46', '11:04', '11:19', '11:54', '12:24', '13:24', '13:54', '14:24', '14:54', '15:29', '16:05', '16:35', '16:50', '17:05', '17:20', '17:35', '17:50', '18:05', '18:35', '18:55', '19:15', '19:35', '19:55', '20:12', '20:50']}, {'name': 'Uludağ Üniversitesi İstasyonu 4', 'times': ['07:29', '07:42', '07:55', '08:18', '08:28', '08:38', '08:53', '09:08', '09:23', '09:38', '09:58', '10:32', '10:48', '11:07', '11:22', '11:57', '12:27', '13:27', '13:57', '14:27', '14:57', '15:32', '16:08', '16:38', '16:53', '17:08', '17:23', '17:38', '17:53', '18:08', '18:38', '18:58', '19:18', '19:38', '19:58', '20:14', '20:52']}], 'column_count': 37}}}


def moovit_name_key(value):
    return re.sub(r"[^A-Z0-9]", "", fold(str(value or "")))


def moovit_day_kind(day):
    return "weekday" if day.weekday() < 5 else "saturday" if day.weekday() == 5 else "sunday"


def moovit_clock_minutes(value):
    m = re.fullmatch(r"\s*(\d{1,2}):([0-5]\d)\s*", str(value or ""))
    if not m or not 0 <= int(m.group(1)) <= 47:
        return None
    return int(m.group(1))*60 + int(m.group(2))


def moovit_html_parse(html, line_id):
    """Standart HTML tablolarını gün başlıklarına göre ayırır; belirsiz tabloyu reddeder."""
    from html.parser import HTMLParser
    if line_id not in MOOVIT_PUBLIC_URLS["B33"]:
        raise ApiError("Tanımsız açık tarife yönü.")

    class Tables(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.heading = None
            self.heading_text = []
            self.headings = []
            self.section = None
            self.table = None
            self.tables = []
            self.row = None
            self.cell = None
            self.cell_span = False
            self.texts = []
            self.skip = 0

        def handle_starttag(self, tag, attrs):
            if tag in ("script", "style"):
                self.skip += 1
            if self.skip:
                return
            if tag in ("h1","h2","h3","h4") and self.table is None:
                self.heading = tag
                self.heading_text = []
            elif tag == "table" and self.table is None:
                self.table = {"day": self.section, "rows": [], "span": False}
            elif tag == "tr" and self.table is not None:
                self.row = []
            elif tag in ("td","th") and self.row is not None:
                self.cell = []
                attributes = dict(attrs)
                if any(str(attributes.get(x,"1")) != "1" for x in ("colspan","rowspan")):
                    self.table["span"] = True
            elif tag == "br" and self.cell is not None:
                self.cell.append(" ")

        def handle_data(self, data):
            if self.skip:
                return
            if self.heading is not None:
                self.heading_text.append(data)
            if self.cell is not None:
                self.cell.append(data)
            if data.strip():
                self.texts.append(data.strip())

        def handle_endtag(self, tag):
            if tag in ("script","style"):
                self.skip = max(0,self.skip-1)
                return
            if self.skip:
                return
            if tag == self.heading:
                h = " ".join("".join(self.heading_text).split())
                if tag == "h1":
                    self.headings.append(h)
                else:
                    k = fold(h)
                    if "HAFTA ICI" in k:
                        self.section = "weekday"
                    elif "CUMARTESI" in k:
                        self.section = "saturday"
                    elif "PAZAR" in k and "PAZARTESI" not in k:
                        self.section = "sunday"
                    else:
                        self.section = None
                self.heading = None
                self.heading_text = []
            elif tag in ("td","th") and self.cell is not None and self.row is not None:
                self.row.append(" ".join("".join(self.cell).split()))
                self.cell = None
            elif tag == "tr" and self.row is not None and self.table is not None:
                if self.row:
                    self.table["rows"].append(self.row)
                self.row = None
                self.cell = None
            elif tag == "table" and self.table is not None:
                self.tables.append(self.table)
                self.table = None
                self.row = None

    p = Tables()
    p.feed(html)
    p.close()
    expected = ("KUCUKSANAYI","UNIVERSITE") if line_id==7168376 else ("UNIVERSITE","KUCUKSANAYI")
    headings = [moovit_name_key(x) for x in p.headings]
    if not any("B33" in h and expected[0] in h and expected[1] in h and
               h.index(expected[0]) < h.index(expected[1]) for h in headings):
        raise ApiError("Açık sayfanın B33 hat/yön başlığı doğrulanamadı.")
    found = {}
    for table in p.tables:
        day = table["day"]
        if day not in MOOVIT_DAYS or table["span"] or not table["rows"]:
            continue
        header, *body = table["rows"]
        if len(header)<2 or moovit_name_key(header[0]) not in ("ISTASYON","DURAK"):
            continue
        if not all("KALKIS" in moovit_name_key(x) for x in header[1:]):
            continue
        rows = []
        for row in body:
            if not row or not row[0]:
                continue
            if len(row) != len(header):
                raise ApiError("Açık tarifenin sefer sütunları hizalanamadı.")
            times = [x if moovit_clock_minutes(x) is not None else None for x in row[1:]]
            if not any(x is not None for x in times):
                continue
            if any(v.strip() not in ("", "-", "—", "–") and
                   moovit_clock_minutes(v) is None for v in row[1:]):
                raise ApiError("Açık tarife saati tanınamadı.")
            rows.append({"name": row[0], "times": times})
        if len(rows) < 2 or not any(rows[0]["times"]):
            continue
        item = {"rows": rows, "column_count": len(header)-1}
        if day in found and found[day]!=item:
            raise ApiError("Aynı gün için farklı tarife tabloları döndü.")
        found[day]=item
    if not found:
        raise ApiError("Açık sayfada doğrulanabilir gün ve sefer tablosu bulunamadı.")
    content = " ".join(p.texts)
    updated = re.search(r"En son\s+(.{5,45}?)\s+tarihinde güncellendi",content,re.I)
    return {"days": found, "updated": updated.group(1) if updated else None}


@st.cache_resource
def moovit_public_state():
    return {"lock": threading.RLock(), "cache": {}, "failures": {},
            "site_until": 0.0, "site_error": ""}


def moovit_public_get(line_id):
    """Açık HTML: 6 saatte bir; HTTP ret durumunda tekrar döngüsüne girmez."""
    url = MOOVIT_PUBLIC_URLS["B33"][line_id][1]
    state = moovit_public_state()
    with state["lock"]:
        now = time.monotonic()
        old = state["cache"].get(line_id)
        if old and old[0] > now:
            return old[1]
        if state["site_until"] > now:
            raise ApiError(state["site_error"])
        failure = state["failures"].get(line_id)
        if failure and failure[0] > now:
            raise ApiError(failure[1])
        try:
            # Normal sunucu isteği; çerez, tarayıcı tokenı veya taklit kimlik yok.
            r = requests.get(url, headers={"Accept":"text/html"}, timeout=(4,8),
                             allow_redirects=False)
            if r.status_code != 200:
                message = f"Açık tarife HTTP {r.status_code}."
                if r.status_code in (401,403,429,503):
                    delay = 3600
                    try:
                        delay = max(delay,int(r.headers.get("Retry-After","0")))
                    except (TypeError,ValueError):
                        try:
                            from email.utils import parsedate_to_datetime
                            delay = max(delay,(parsedate_to_datetime(r.headers["Retry-After"])-datetime.now(timezone.utc)).total_seconds())
                        except (KeyError,TypeError,ValueError,OverflowError):
                            pass
                    state["site_until"] = time.monotonic()+delay
                    state["site_error"] = message+" Açık siteye otomatik istekler bekletiliyor."
                    raise ApiError(state["site_error"])
                raise ApiError(message)
            data = moovit_html_parse(r.text,line_id)
            data["retrieved"] = datetime.now(timezone.utc).isoformat()
            state["cache"][line_id]=(time.monotonic()+MOOVIT_PUBLIC_TTL,data)
            state["failures"].pop(line_id,None)
            return data
        except (ApiError, requests.exceptions.RequestException, ValueError) as exc:
            msg = str(exc) if isinstance(exc,ApiError) else "Açık tarife bağlantısı kurulamadı."
            state["failures"][line_id]=(time.monotonic()+3600,msg)
            raise ApiError(msg) from exc


@st.cache_data
def moovit_archive():
    return MOOVIT_ARCHIVE


def moovit_stop_ids():
    return {str(s["id"]) for v in moovit_archive().values() for s in v["stops"]}


def moovit_context(parsed, raw, result):
    codes = parsed["value"] if parsed["kind"]=="compare" else [parsed["value"]] if parsed["kind"]=="route" else []
    codes = list(codes)+[r.get("hatkodu") for r in result.get("rows",[])]
    stop = result.get("stop",{})
    if isinstance(stop,dict):
        codes += [x.get("displayRouteCode") for x in arrival_records(stop)+stop.get("_listed_lines",[])
                  if isinstance(x,dict)]
    if (any(route_key(c)=="B33" for c in codes) or result.get("moovit_target") or
        re.search(r"(?<![A-Z0-9])B\s*/?\s*33(?![A-Z0-9])",fold(raw))):
        return "B33"
    return None


def moovit_direction_match(tariff_rows, route_data):
    """Moovit yön numarasını diğer sağlayıcıya kopyalamaz; sıralı isimleri eşler."""
    from difflib import SequenceMatcher
    names = [moovit_name_key(r["name"]) for r in tariff_rows]
    if len(names) < 5:
        return None
    scores = []
    for direction, data in route_data.items():
        stops = ordered_stops(data)
        keys = [moovit_name_key(s.get("stopName")) for s in stops]
        if len(keys)<5:
            continue
        score = SequenceMatcher(None,names,keys,autojunk=False).ratio()
        common = len(set(names).intersection(keys)-{""})
        if common>=5:
            scores.append((score,direction))
    scores.sort(reverse=True)
    if not scores or scores[0][0]<0.35 or (len(scores)>1 and scores[0][0]-scores[1][0]<0.10):
        return None
    # İki yön verisi de alınmışsa eşleştirme daha güvenilir. Tek yön için
    # daha yüksek eşleşme gerekir.
    if len(route_data)<2 and scores[0][0]<0.70:
        return None
    return scores[0][1]


def moovit_match_stop(name, data):
    key = moovit_name_key(name)
    matches = [x for x in ordered_stops(data) if key and moovit_name_key(x.get("stopName"))==key]
    return matches[0] if len(matches)==1 else None


def moovit_trip_timestamps(table, row_index, service_date):
    """Sefer sütunundaki ilk saatten hareketle gece yarısını da dikkate al."""
    from zoneinfo import ZoneInfo
    from datetime import timedelta
    base = datetime.combine(service_date,datetime.min.time(),tzinfo=ZoneInfo("Europe/Istanbul"))
    result = []
    for start,value in zip(table["rows"][0]["times"],table["rows"][row_index]["times"]):
        start_min,end_min = moovit_clock_minutes(start),moovit_clock_minutes(value)
        if start_min is None or end_min is None:
            continue
        if end_min < start_min:
            end_min += 1440
        if end_min-start_min > 360:
            continue
        result.append(base+timedelta(minutes=end_min))
    return sorted(result)


def moovit_nearest_plan(planned, eta):
    """En yakın planı gösterir; bu eşleştirme gerçek sefer kimliği değildir."""
    if not planned or eta is None:
        return None
    ranked=sorted(((abs((eta-p).total_seconds()),p) for p in planned),key=lambda x:x[0])
    if ranked[0][0]>3600 or (len(ranked)>1 and ranked[0][0]==ranked[1][0]):
        return None
    p=ranked[0][1]
    return {"time":p,"diff":(eta-p).total_seconds()/60}


def moovit_live_table(table, row_index, direction, selected_stop, store, current_date, result, compare_allowed):
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    now=datetime.now(ZoneInfo("Europe/Istanbul"))
    planned=moovit_trip_timestamps(table,row_index,current_date) if compare_allowed else []
    try:
        data=stop_arrivals(str(selected_stop["stopId"]),store)
    except ApiError as e:
        st.caption("Canlı varış karşılaştırması yapılamadı: "+str(e))
        return
    live=[]
    current_plates={plate_key(x.get("plaka")) for x in result.get("rows",[])
                    if route_key(x.get("hatkodu"))=="B33" and str(x.get("direction"))==str(direction)}
    for rec in arrival_records(data):
        plate=rec.get("plateNumber") or rec.get("busId")
        if route_key(rec.get("displayRouteCode"))!="B33":
            continue
        d=rec.get("direction")
        if str(d)!=str(direction) and not (d in (None,"") and plate_key(plate) in current_plates):
            continue
        minutes=nonnegative(rec.get("minutesUntil"))
        if minutes is None or minutes>360:
            continue
        eta=now+timedelta(minutes=minutes)
        matched=moovit_nearest_plan(planned,eta)
        live.append({"Plaka":plate or "—", "Kalan durak":nonnegative(rec.get("remainingStops")),
                     "Canlı tahmin (dk)":round(minutes,1), "Tahmini varış":eta.strftime("%H:%M"),
                     "En yakın plan":matched["time"].strftime("%H:%M") if matched else "—",
                     "Tahmini fark (dk)":round(matched["diff"],1) if matched else None})
    if not live:
        st.caption("Bu hedefe doğrulanmış B33 canlı varışı dönmedi; araç olmadığı anlamına gelmez.")
        return
    st.markdown("**Canlı varış · Otobüs Nerede**")
    st.dataframe(pd.DataFrame(live),hide_index=True,use_container_width=True)
    st.caption("Tahmini fark: canlı ETA eksi en yakın planlı geçiş saati. Eksi değer erken, artı değer geç tahmini; gerçek sefer eşleşmesi ve gerçekleşen kalkış doğrulanmış değildir.")
    wanted=result["query"] if result["kind"]=="plate_pair" else []
    if len(wanted)==2:
        pairs=[[r for r in live if plate_key(r["Plaka"])==plate_key(p)] for p in wanted]
        if all(len(p)==1 for p in pairs):
            a,b=pairs[0][0],pairs[1][0]
            c1,c2=st.columns(2)
            c1.metric("Ortak durağa tahmini varış farkı",f'{abs(a["Canlı tahmin (dk)"]-b["Canlı tahmin (dk)"]):.1f} dk')
            x,y=a["Kalan durak"],b["Kalan durak"]
            c2.metric("Kalan durak farkı",abs(x-y) if x is not None and y is not None else "—")


def moovit_panel(parsed,raw,result,store):
    from zoneinfo import ZoneInfo
    if not moovit_context(parsed,raw,result):
        return
    st.subheader("B/33 · Açık tarife ve canlı sefer analizi")
    st.caption("Moovit açık web tarifesi + Otobüs Nerede canlı tahmini. Korumalı Moovit API kullanılmaz. Tarife istekleri 6 saat önbelleklenir.")
    today=datetime.now(ZoneInfo("Europe/Istanbul")).date()
    today_key=moovit_day_kind(today)
    day_labels={"Bugün ("+MOOVIT_DAYS[today_key]+")":today_key,
                "Hafta içi":"weekday","Cumartesi":"saturday","Pazar":"sunday"}
    selected_day=remember_select("Tarife günü",list(day_labels),key="moovit_day_B33")
    day=day_labels[selected_day]
    compare_today=selected_day.startswith("Bugün")
    tables={}
    # Yerel tarife dosyası, halka açık sayfadan kullanıcı tarafından
    # kaydedilmiş HTML'yi ağ isteği yapmadan okur; HTML çalıştırılmaz.
    uploads={}
    with st.expander("Açık sayfa erişilemezse · HTML tarife dosyası yükle"):
        st.caption("Moovit'te açık tarife sayfasını normal şekilde açıp Ctrl+S ile HTML olarak kaydedin. Dosya yalnızca tablo verisi olarak okunur.")
        for lid,(direction_name,url) in MOOVIT_PUBLIC_URLS["B33"].items():
            uploads[lid]=st.file_uploader(direction_name+" · HTML",type=["html","htm"],
                                         key="moovit_html_"+str(lid))
    for lid,(direction_name,url) in MOOVIT_PUBLIC_URLS["B33"].items():
        try:
            uploaded=uploads[lid]
            manual=uploaded is not None
            if manual:
                payload=uploaded.getvalue()
                if len(payload)>5*1024*1024:
                    raise ApiError("Yüklenen HTML 5 MB sınırını aşıyor.")
                try:
                    html=payload.decode("utf-8-sig")
                except UnicodeDecodeError:
                    html=payload.decode("cp1254",errors="replace")
                data=moovit_html_parse(html,lid)
                data["retrieved"]=None
            else:
                data=moovit_public_get(lid)
            if day not in data["days"]:
                raise ApiError("Seçilen gün tarifesi bulunamadı.")
            tables[lid]={"table":data["days"][day],"archive":False,"manual":manual,"updated":data["updated"],
                         "retrieved":data["retrieved"]}
        except ApiError as e:
            # Arşiv cuma günü çekildi; farklı gün grubuna uydurulmaz.
            st.caption(direction_name+": "+str(e))
            if day=="weekday" and lid in moovit_archive():
                tables[lid]={"table":moovit_archive()[lid]["table"],"archive":True,
                             "updated":MOOVIT_ARCHIVE_DATE,"retrieved":None}
        if lid in tables:
            meta=tables[lid];t=meta["table"]
            c1,c2=st.columns([3,1])
            c1.markdown("**"+direction_name+"**")
            c1.link_button("Açık tarife sayfası",url)
            c2.metric("Planlı kalkış",sum(x is not None for x in t["rows"][0]["times"]))
            if meta["archive"]:
                st.caption("25.12.2026 HAR arşivi · güncelliği doğrulanmadı.")
            elif meta.get("manual"):
                st.caption("Kullanıcının yüklediği HTML · sayfada belirtilen güncelleme: "+(meta["updated"] or "Belirtilmemiş")+" · güncellik bağımsız doğrulanmadı.")
            else:
                st.caption("Sayfa güncellemesi: "+(meta["updated"] or "Belirtilmemiş")+
                           " · kontrol: "+fmt_time(meta["retrieved"]))
            with st.expander("Başlangıç sefer saatleri · "+direction_name):
                st.write(" · ".join(x for x in t["rows"][0]["times"] if x))
    if not tables:
        st.info("Seçilen güne ait doğrulanabilir tarife yok. Otobüs Nerede sonuçları devam eder.")
        return
    options={}
    direct_target=result.get("moovit_target")
    archived_target_names={moovit_name_key(s["name"]) for v in moovit_archive().values()
                          for s in v["stops"] if str(s["id"])==str(direct_target)}
    primary_target=result.get("stop",{}).get("stopName") if isinstance(result.get("stop"),dict) else None
    for lid,meta in tables.items():
        for i,row in enumerate(meta["table"]["rows"]):
            label=f'{MOOVIT_PUBLIC_URLS["B33"][lid][0]} · {i+1}. {row["name"]}'
            options[label]=(lid,i)
    labels=list(options)
    default=0
    expected_names=archived_target_names or ({moovit_name_key(primary_target)} if primary_target else set())
    if expected_names:
        default=next((i+1 for i,label in enumerate(labels)
                     if moovit_name_key(tables[options[label][0]]["table"]["rows"][options[label][1]]["name"]) in expected_names),0)
    elif parsed["kind"]=="route":
        default=next((i+1 for i,label in enumerate(labels)
                     if options[label][0]==7168376 and moovit_name_key(tables[7168376]["table"]["rows"][options[label][1]]["name"])=="CALI2"),0)
    choice=remember_select("Tarife / canlı tahmin için hedef durak",["Durak seçiniz"]+labels,
                          key="moovit_stop_B33",index=default)
    if choice not in options:
        return
    lid,idx=options[choice]; meta=tables[lid]; table=meta["table"]
    row=table["rows"][idx]
    st.markdown("**"+row["name"]+" · planlı geçişler**")
    st.write(" · ".join(x for x in row["times"] if x) or "—")
    route_data={}
    for direction in (0,1):
        try:
            route_data[direction]=route_stops("B33",direction,store)
        except ApiError:
            pass
    d=moovit_direction_match(table["rows"],route_data)
    if d is None:
        st.caption("İki sağlayıcının hat yönleri güvenilir biçimde eşleşmedi; yanlış duraktan canlı analiz yapılmadı.")
        return
    same_name=[r for r in table["rows"] if moovit_name_key(r["name"])==moovit_name_key(row["name"])]
    stop=moovit_match_stop(row["name"],route_data[d]) if len(same_name)==1 else None
    if stop is None:
        st.caption("Durak adı Otobüs Nerede güzergahında tekil eşleşmedi; canlı tahmin karşılaştırılmadı.")
        return
    st.caption(f'Otobüs Nerede eşleşmesi: {stop.get("stopName")} · durak {stop["stopId"]}.')
    # Canlı varışlar her gün görüntülenebilir, ancak yalnız bugünün
    # güncel açık tarifesi veya aynı güne ait arşiviyle kıyas yapılır.
    compare_allowed=compare_today and (not meta["archive"] or today.isoformat()==MOOVIT_ARCHIVE_DATE)
    if not compare_allowed:
        st.caption("Tarife bugünün doğrulanmış planı değil; canlı saat farkı hesaplanmaz.")
    elif meta["archive"]:
        st.caption("Bugünün saatli HAR arşivi karşılaştırma referansı; sonradan revize edilmiş olabilir.")
    elif meta.get("manual"):
        st.caption("Yüklenen HTML karşılaştırma referansı; bugün geçerli olup olmadığı bağımsız doğrulanmadı.")
    moovit_live_table(table,idx,d,stop,store,today,result,compare_allowed)


def alternative_ui():
    st.title("🚌 CNTOOTURK | Ulaşım Kontrol Merkezi")
    st.caption("Otobüs Nerede • Moovit açık B33 tarifesi • Canlı filo ve durak analizi • Tek arama")
    st.caption("Ücretsiz kural tabanlı doğal dil sorgulaması; üretken yapay zekâ değildir. Hız ve yolcu verileri yayınlanmıyor.")
    with st.form('unified_search'):
        query=st.text_input('Hat, plaka veya ulaşım sorusu',placeholder='B/33 | 16M10171 ve 16M10172 | durak 46510448')
        go=st.form_submit_button('SORGULA',type='primary')
    if go:
        parsed=parse_query(query)
        if parsed['kind']=='unknown':
            st.warning('Örnek: B/12, 16M10171 nerede, B/12 ile B/38 karşılaştır, durak 3058.')
            return
        for key in ('unified_result','unified_selected','remember_unified_selected','pair_target','remember_pair_target','moovit_stop_B33','remember_moovit_stop_B33','moovit_day_B33','remember_moovit_day_B33'):
            st.session_state.pop(key,None)
        st.session_state.active_query=(parsed,query)
    if 'active_query' not in st.session_state:
        return
    auto=st.toggle('15 saniyede bir otomatik güncelle',value=True,key='auto_refresh')
    # Interval is configured on a full rerun (toggle/form); only the result
    # fragment reruns on the timer, not the search form.
    st.fragment(run_every=REFRESH_SECONDS if auto else None)(live_results)()


def live_results():
    store=shared_state()
    parsed,query=st.session_state.active_query
    previous=st.session_state.get('unified_result')
    st.caption('🟢 Otomatik yenileme: 15 sn' if st.session_state.get('auto_refresh',True) else 'Otomatik yenileme kapalı')
    st.button('Şimdi kontrol et',key='refresh_now')
    progress=st.progress(0.0)
    status=st.empty()
    def update(n,total,code):
        progress.progress(min(1.0,n/max(1,total)))
        status.caption(f'{n}/{total} yön sorgusu tamamlandı • {code}')
    # A fragment rerun from a widget can reuse the same 15-second cache.
    result=execute_search(parsed,query,store,previous,update)
    progress.empty(); status.empty()
    st.session_state.unified_result=result
    st.caption(f"Son kontrol: {fmt_time(result['checked_at'])} • Sağlayıcının gerçek GPS güncelleme sıklığı farklı olabilir.")
    if result.get('recovering'):
        st.info('Plaka son bilinen hatta bulunamadı veya sorgu eksik. Diğer hatlar sınırlı gruplar halinde yeniden kontrol ediliyor.')
    rows=result['rows']; kind=result['kind']; code=result['query']
    if result['halt']:
        st.warning(result['halt'])
    if result['errors']:
        with st.expander(f"Başarısız sorgular ({len(result['errors'])})",expanded=not rows):
            st.text('\n'.join(result['errors']))
    try:
        moovit_panel(parsed,query,result,store)
    except Exception as exc:
        # İkinci veri kaynağının arayüzü dahi birincil sistemi bozmasın.
        st.warning(f"Moovit paneli geçici olarak kullanılamıyor ({type(exc).__name__}). Otobüs Nerede sonuçları devam ediyor.")
    if kind=='stop':
        if 'stop' in result:
            show_arrivals(result['stop'])
        return
    if kind=='plate_pair':
        if len(rows)==2:
            pair_detail(rows,store,result['target_id'])
        else:
            st.warning('İki araç birlikte bulunamadı; karşılaştırma yapılamıyor.')
            if rows:
                vehicle_detail(rows[0],store,result['target_id'],result['raw'])
        return
    if kind=='plate':
        if rows:
            vehicle_detail(rows[0],store,result['target_id'],result['raw'])
        else:
            st.warning('Plaka başarılı sorgularda bulunamadı.' + (' Eksik sorgular nedeniyle sonuç kesin değil.' if result['errors'] or result['halt'] else ' Araç konumu yayınlanmıyor olabilir.'))
        return
    groups=result['groups']
    codes=code if kind=='compare' else [code]
    stats=[]
    for c in codes:
        ds={d:groups[(c,d)] for d in (0,1) if (c,d) in groups}
        stats.append({'Hat':c,'Gidiş':len(ds[0]) if 0 in ds else '—','Dönüş':len(ds[1]) if 1 in ds else '—','Tekil listelenen araç':len(unique([v for rr in ds.values() for v in rr])) if ds else '—','Kapsam':'Tam' if len(ds)==2 else 'Eksik'})
    st.markdown('**Akıllı asistan — hat sonuçları**')
    st.dataframe(pd.DataFrame(stats),hide_index=True,use_container_width=True)
    if kind=='route' and stats[0]['Kapsam']=='Tam':
        st.info(f"{code} hattında iki yönde toplam {stats[0]['Tekil listelenen araç']} tekil araç listeleniyor.")
    details={}
    if kind=='route':
        for d in (0,1):
            try:
                details[(code,d)]=route_stops(code,d,store)
            except ApiError as e:
                st.caption(f"{code} yön {d}: durak listesi alınamadı ({e})")
        navigation_panel(code, details, scope='route', show_map=not rows)
        options={f"{'Gidiş' if d==0 else 'Dönüş'} · {x['seq']} · {x.get('stopName')} ({x['stopId']})":str(x['stopId']) for (c,d),data in details.items() for x in ordered_stops(data)}
        target=result['target_id']
        if not target and options:
            selection=remember_select('Durak seç — tüm yaklaşan hatlar', ['Durak seçiniz']+list(options),key='route_stop_'+code)
            target=options.get(selection)
        if target:
            try:
                show_arrivals(stop_arrivals(target,store),route=code)
            except ApiError as e:
                st.warning(str(e))
    elif result['target_id']:
        try:
            show_arrivals(stop_arrivals(result['target_id'],store))
        except ApiError as e:
            st.warning(str(e))
    if not rows:
        st.warning('Araç bulunamadı.' if not result['errors'] and not result['halt'] else 'Tam araç listesi alınamadı.')
        return
    for c,d in groups:
        if (c,d) not in details and groups[(c,d)]:
            try:
                details[(c,d)]=route_stops(c,d,store)
            except ApiError:
                pass
    table=[]
    for v in rows:
        current,nxt,_=associated_stops(v,details.get((v['hatkodu'],v['direction']),{}))
        table.append({'Plaka':v['plaka'],'Hat':v['hatkodu'],'Yön':v['yon'],'İlişkili durak':current.get('stopName') if current else '—','Sıradaki listelenen durak':nxt.get('stopName') if nxt else '—'})
    st.dataframe(pd.DataFrame(table),hide_index=True,use_container_width=True)
    st.caption('Durak sırası API verisidir; aracın durağı geçip geçmediği kesin değildir.')
    selected=remember_select('Detay ve harita için araç',[v['plaka'] for v in rows],key='unified_selected')
    vehicle_detail(next(v for v in rows if v['plaka']==selected),store,result['target_id'],result['raw'],
                   show_navigation=(kind!='route'))

# Birincil kaynak: Otobüs Nerede; Moovit açık B33 tarifesi ayrı bağlantı ve önbellek kullanır.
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
