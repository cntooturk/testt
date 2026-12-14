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
    stop_match = re.search(r"\b(?:DURAK(?:\s*(?:ID|NO|NUMARASI))?\s*[:#]?\s*)([0-9]{1,8})\b", text)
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


def vehicle_detail(bus, store, target_id=None, raw=""):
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


def alternative_ui():
    st.title("🚌 CNTOOTURK | Ulaşım Kontrol Merkezi")
    st.caption("Otobüs Nerede • Canlı filo ve durak analizi • Tek arama")
    st.caption("Ücretsiz kural tabanlı doğal dil sorgulaması; üretken yapay zekâ değildir. Hız ve yolcu verileri yayınlanmıyor.")
    with st.form('unified_search'):
        query=st.text_input('Hat, plaka veya ulaşım sorusu',placeholder='B/12 | 16M10171 ve 16M10172 | durak 3058')
        go=st.form_submit_button('SORGULA',type='primary')
    if go:
        parsed=parse_query(query)
        if parsed['kind']=='unknown':
            st.warning('Örnek: B/12, 16M10171 nerede, B/12 ile B/38 karşılaştır, durak 3058.')
            return
        for key in ('unified_result','unified_selected','remember_unified_selected','pair_target','remember_pair_target'):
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
    vehicle_detail(next(v for v in rows if v['plaka']==selected),store,result['target_id'],result['raw'])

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
