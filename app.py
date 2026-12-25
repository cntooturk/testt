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


# --- MOOVIT — bağımsız kaynak, B33 ile doğrulanmış pilot ---
# Tarayıcı oturumuna ait anahtarlar/WAF belirteçleri kopyalanmaz.
# İstekler yalnızca sabit, HAR'da görülen adreslere gönderilir.
MOOVIT_BASE = "https://moovitapp.com/api/lines/"
MOOVIT_GROUPS = {"B33": 155946262}
MOOVIT_CONFIG_DEFAULT = True
MOOVIT_DAY_TTL = 3600
MOOVIT_MAX_GPS_AGE = 120
MOOVIT_ARCHIVE_DATE = "2026-12-25"

# HAR kaydından yalnızca kamuya açık tarife ve durak bilgileri;
# GPS örneği, kullanıcı anahtarı, çerez veya güvenlik belirteci yok.
MOOVIT_ARCHIVE = {'syncedLineGroup': {'groupId': 155946262, 'lineSummaries': [{'lineId': 7168376, 'destination': 'Küçüksanayi İst. - Üniversite İst.', 'routeLongName': 'Üniversite İst. - Küçüksanayi İst.', 'onTimeAccuracyScore': 43}, {'lineId': 7168368, 'destination': 'Üniversite İst. - Küçüksanayi İst.', 'routeLongName': 'Üniversite İst. - Küçüksanayi İst.', 'onTimeAccuracyScore': 46}]}, 'syncedStops': [{'stopId': 46510448, 'stopName': 'Küçük Sanayi Peron 4', 'stopCode': 'D3529'}, {'stopId': 1425773, 'stopName': 'Küçük Sanayi 3.Sk 1', 'stopCode': 'D2463'}, {'stopId': 1424506, 'stopName': 'Küçük Sanayi Cami 2', 'stopCode': 'D0370'}, {'stopId': 1421473, 'stopName': 'Küçük Sanayi 3', 'stopCode': 'D0466'}, {'stopId': 46512603, 'stopName': 'Küçük Sanayi 6', 'stopCode': 'D2840'}, {'stopId': 1541641610, 'stopName': 'Çali Yolu 4'}, {'stopId': 1541673601, 'stopName': 'Çali Yolu 6'}, {'stopId': 46513528, 'stopName': 'Demirci Cd. 18', 'stopCode': 'D3717'}, {'stopId': 1373980, 'stopName': 'Demirci Cd. 1', 'stopCode': 'D0440'}, {'stopId': 1370567, 'stopName': 'Demirci Cd. 6', 'stopCode': 'D0451'}, {'stopId': 1373054, 'stopName': 'Demirci Cd. 12', 'stopCode': 'D2844'}, {'stopId': 1371826, 'stopName': 'Demirci Cd. 14', 'stopCode': 'D2845'}, {'stopId': 626432185, 'stopName': 'Doğan Cd.1', 'stopCode': 'D6127'}, {'stopId': 46514454, 'stopName': 'Dere Sk. 1', 'stopCode': 'D0446'}, {'stopId': 46511138, 'stopName': 'Dere Sk. 5', 'stopCode': 'D5565'}, {'stopId': 1541641604, 'stopName': 'Çali 9'}, {'stopId': 1541641603, 'stopName': 'Çali 7'}, {'stopId': 1541639985, 'stopName': 'Çali Kapali Yüzme Havuzu 2'}, {'stopId': 1541639984, 'stopName': 'Çali 3'}, {'stopId': 1541639982, 'stopName': 'Çakmak Halil Cami'}, {'stopId': 1541639981, 'stopName': 'Orman İşletme Şefliği'}, {'stopId': 1541639979, 'stopName': 'Çali 2'}, {'stopId': 1541637815, 'stopName': 'Koşuyolu Cd. 1'}, {'stopId': 1541637609, 'stopName': 'Hürriyet Caddesi 1/A'}, {'stopId': 46511425, 'stopName': 'Yaylacık Yolu Cd. 1', 'stopCode': 'D1757'}, {'stopId': 46511594, 'stopName': 'Yaylacık Yolu Cd. 3', 'stopCode': 'D1903'}, {'stopId': 46511631, 'stopName': 'Yaylacık Yolu Cd. 5', 'stopCode': 'D1931'}, {'stopId': 46511132, 'stopName': 'Yaylacık 19. Sk. 1', 'stopCode': 'D5563'}, {'stopId': 46510157, 'stopName': 'Yaylacık 2 (Nilüfer)', 'stopCode': 'D1248'}, {'stopId': 46513333, 'stopName': 'Yaylacık 17 (Nilüfer)', 'stopCode': 'D3549-S'}, {'stopId': 46510160, 'stopName': 'Yaylacık 4 (Nilüfer)', 'stopCode': 'D1249-S'}, {'stopId': 46512550, 'stopName': 'Yaylacık 13 (Nilüfer)', 'stopCode': 'D2777-S'}, {'stopId': 46510161, 'stopName': 'Yaylacık 5 (Nilüfer)', 'stopCode': 'D1250'}, {'stopId': 46510162, 'stopName': 'Yaylacık 6 (Nilüfer)', 'stopCode': 'D1251'}, {'stopId': 46510164, 'stopName': 'Yaylacık 8 (Nilüfer)', 'stopCode': 'D1252'}, {'stopId': 46510165, 'stopName': 'Tahtalı 7', 'stopCode': 'D1253'}, {'stopId': 46515288, 'stopName': 'Tahtalı 6', 'stopCode': 'D0546'}, {'stopId': 46515271, 'stopName': 'Tahtalı 3', 'stopCode': 'D0544-S'}, {'stopId': 46513632, 'stopName': 'Tahtalı 14', 'stopCode': 'D3812'}, {'stopId': 46515275, 'stopName': 'Tahtalı 4', 'stopCode': 'D0545'}, {'stopId': 46510168, 'stopName': 'Tahtalı 10', 'stopCode': 'D1255'}, {'stopId': 46510171, 'stopName': 'Tahtalı 12', 'stopCode': 'D1256'}, {'stopId': 1180061220, 'stopName': 'Tahtalı 16', 'stopCode': 'D6223'}, {'stopId': 46510173, 'stopName': 'Kayapa 1', 'stopCode': 'D1257'}, {'stopId': 46513847, 'stopName': 'Kayapa Yolu 1', 'stopCode': 'D4074'}, {'stopId': 46512088, 'stopName': 'Kayapa 8', 'stopCode': 'D2329-S'}, {'stopId': 46510174, 'stopName': 'Kayapa 2', 'stopCode': 'D1258'}, {'stopId': 46513311, 'stopName': 'Mehmet Akif Ersoy Cd. 2', 'stopCode': 'D3527'}, {'stopId': 46513923, 'stopName': 'Kayapa 15', 'stopCode': 'D4163'}, {'stopId': 46512094, 'stopName': 'Kayapa 11', 'stopCode': 'D2334'}, {'stopId': 46513401, 'stopName': 'Kayapa Toki Yolu 4', 'stopCode': 'D3605'}, {'stopId': 46514383, 'stopName': 'Atlı Çayır Blv. 4', 'stopCode': 'D3859'}, {'stopId': 593967881, 'stopName': 'Atlı Çayır Blv. 6', 'stopCode': 'D4635'}, {'stopId': 593963626, 'stopName': 'Atlı Çayır Blv. 12', 'stopCode': 'D5586'}, {'stopId': 46514381, 'stopName': 'Atlı Çayır Blv. 2', 'stopCode': 'D6443'}, {'stopId': 46512077, 'stopName': 'Kayapa Toki 2', 'stopCode': 'D2321'}, {'stopId': 46512078, 'stopName': 'Kayapa Toki 3', 'stopCode': 'D2322'}, {'stopId': 46510176, 'stopName': 'Kayapa Toki 1', 'stopCode': 'D1260'}, {'stopId': 46512080, 'stopName': 'Kayapa Toki 6', 'stopCode': 'D2325'}, {'stopId': 46512083, 'stopName': 'Kayapa Toki 8', 'stopCode': 'D2326'}, {'stopId': 803959, 'stopName': 'Atlı Çayır Blv. 13', 'stopCode': 'D6465'}, {'stopId': 768111713, 'stopName': 'Kayapa Toki Yolu 1', 'stopCode': 'D2284'}, {'stopId': 1541210323, 'stopName': 'Uludağ Üniversitesi İstasyonu 2'}, {'stopId': 1541210322, 'stopName': 'Üniversite Kavşağı Yan Yol 2', 'stopCode': 'D1227'}, {'stopId': 1437174, 'stopName': 'Uludağ Üniversitesi İstasyonu 4', 'stopCode': 'D3718'}, {'stopId': 1375191, 'stopName': 'Uludağ Üniversitesi Peron 5', 'stopCode': 'D4281'}, {'stopId': 1541210326, 'stopName': 'Atatürk Cd. (B33 Duraği)'}, {'stopId': 803960, 'stopName': 'Atlı Çayır Blv. 14', 'stopCode': 'D3335'}, {'stopId': 46512084, 'stopName': 'Kayapa Toki 9', 'stopCode': 'D2326-S'}, {'stopId': 46512082, 'stopName': 'Kayapa Toki 7', 'stopCode': 'D2325-S'}, {'stopId': 46512079, 'stopName': 'Kayapa Toki 5', 'stopCode': 'D2324'}, {'stopId': 46512085, 'stopName': 'Kayapa Toki 10', 'stopCode': 'D2327'}, {'stopId': 46512089, 'stopName': 'Kayapa Toki 11', 'stopCode': 'D2330'}, {'stopId': 46514379, 'stopName': 'Atlı Çayır Blv. 1', 'stopCode': 'D3606'}, {'stopId': 46510706, 'stopName': 'Atlı Çayır Blv. 7', 'stopCode': 'D5242'}, {'stopId': 46515369, 'stopName': 'Atlı Çayır Blv. 5', 'stopCode': 'D4634'}, {'stopId': 46514382, 'stopName': 'Atlı Çayır Blv. 3', 'stopCode': 'D3858'}, {'stopId': 46511056, 'stopName': 'Kayapa Toki Yolu 6', 'stopCode': 'D5398'}, {'stopId': 46512551, 'stopName': 'Kayapa 14', 'stopCode': 'D2778'}, {'stopId': 46512093, 'stopName': 'Kayapa 10', 'stopCode': 'D2333'}, {'stopId': 46512091, 'stopName': 'Mehmet Akif Ersoy Cd. 1', 'stopCode': 'D2332'}, {'stopId': 46512090, 'stopName': 'Kayapa 9', 'stopCode': 'D2331'}, {'stopId': 46512087, 'stopName': 'Kayapa 7', 'stopCode': 'D2329'}, {'stopId': 46513848, 'stopName': 'Kayapa Yolu 2', 'stopCode': 'D4075'}, {'stopId': 46512086, 'stopName': 'Kayapa 6', 'stopCode': 'D2328'}, {'stopId': 1180061219, 'stopName': 'Tahtalı 15', 'stopCode': 'D6222'}, {'stopId': 46510172, 'stopName': 'Tahtalı 13', 'stopCode': 'D1256-S'}, {'stopId': 46510170, 'stopName': 'Tahtalı 11', 'stopCode': 'D6442'}, {'stopId': 46515280, 'stopName': 'Tahtalı 5', 'stopCode': 'D0545-S'}, {'stopId': 46510167, 'stopName': 'Tahtalı 9', 'stopCode': 'D1254'}, {'stopId': 46515265, 'stopName': 'Tahtalı 2', 'stopCode': 'D0544'}, {'stopId': 46515259, 'stopName': 'Tahtalı 1', 'stopCode': 'D0543'}, {'stopId': 46510166, 'stopName': 'Tahtalı 8', 'stopCode': 'D1253-S'}, {'stopId': 46514504, 'stopName': 'Yaylacık 18 (Nilüfer)', 'stopCode': 'D4268'}, {'stopId': 46510163, 'stopName': 'Yaylacık 7 (Nilüfer)', 'stopCode': 'D1251-S'}, {'stopId': 46510175, 'stopName': 'Yaylacık 9 (Nilüfer)', 'stopCode': 'D1259'}, {'stopId': 46512549, 'stopName': 'Yaylacık 12 (Nilüfer)', 'stopCode': 'D2777'}, {'stopId': 46510158, 'stopName': 'Yaylacık 3 (Nilüfer)', 'stopCode': 'D1249'}, {'stopId': 46513332, 'stopName': 'Yaylacık 16 (Nilüfer)', 'stopCode': 'D3549'}, {'stopId': 46513331, 'stopName': 'Yaylacık 15 (Nilüfer)', 'stopCode': 'D3548'}, {'stopId': 46511632, 'stopName': 'Yaylacık Yolu Cd. 6', 'stopCode': 'D1932'}, {'stopId': 46511613, 'stopName': 'Yaylacık Yolu Cd. 4', 'stopCode': 'D1915'}, {'stopId': 46511449, 'stopName': 'Yaylacık Yolu Cd. 2', 'stopCode': 'D1782'}, {'stopId': 46511364, 'stopName': 'Koşuyolu Cd. 4', 'stopCode': 'D1700'}, {'stopId': 1541637814, 'stopName': 'Koşuyolu Cd. 2'}, {'stopId': 1541639978, 'stopName': 'Çali Meydani'}, {'stopId': 1541639983, 'stopName': 'Çali 4'}, {'stopId': 1541639980, 'stopName': 'Çali Mezarliği'}, {'stopId': 1541639987, 'stopName': 'Çali 5'}, {'stopId': 1541639986, 'stopName': 'Çali Kapali Yüzme Havuzu 1'}, {'stopId': 1541641613, 'stopName': 'Çali 6'}, {'stopId': 1541641614, 'stopName': 'Ömer Biltekin Caddesi 31'}, {'stopId': 534512798, 'stopName': 'Dere Sk. 6', 'stopCode': 'D5566'}, {'stopId': 46514457, 'stopName': 'Dere Sk. 2', 'stopCode': 'D6325'}, {'stopId': 626432186, 'stopName': 'Dere Cd.2', 'stopCode': 'D6128'}, {'stopId': 1371824, 'stopName': 'Demirci Cd. 19', 'stopCode': 'D4007'}, {'stopId': 1373052, 'stopName': 'Demirci Cd. 13', 'stopCode': 'D2845'}, {'stopId': 1370571, 'stopName': 'Demirci Cd. 9', 'stopCode': 'D0453'}, {'stopId': 1373988, 'stopName': 'Demirci Cd. 11', 'stopCode': 'D2843'}, {'stopId': 46513385, 'stopName': 'Demirci Cd. 17', 'stopCode': 'D3591'}, {'stopId': 46514475, 'stopName': 'Demirci Cd. 10', 'stopCode': 'D0454'}, {'stopId': 1541673599, 'stopName': 'Çali Yolu 24'}, {'stopId': 1541673602, 'stopName': 'Çali Yolu 25'}, {'stopId': 1541673603, 'stopName': 'Çali Yolu 26'}, {'stopId': 1421433, 'stopName': 'Küçük Sanayi 4', 'stopCode': 'D2461'}, {'stopId': 1422085, 'stopName': 'Küçük Sanayi 5', 'stopCode': 'D2462'}, {'stopId': 1541673611, 'stopName': 'Küçük Sanayi Cami 1', 'stopCode': 'D0364'}, {'stopId': 1541673612, 'stopName': 'Küçük Sanayi 1'}], 'syncedPatterns': [{'tripPatternId': 16104388, 'stopIds': [46510448, 1425773, 1424506, 1421473, 46512603, 1541641610, 1541673601, 46513528, 1373980, 1370567, 1373054, 1371826, 626432185, 46514454, 46511138, 1541641604, 1541641603, 1541639985, 1541639984, 1541639982, 1541639981, 1541639979, 1541637815, 1541637609, 46511425, 46511594, 46511631, 46511132, 46510157, 46513333, 46510160, 46512550, 46510161, 46510162, 46510164, 46510165, 46515288, 46515271, 46513632, 46515275, 46510168, 46510171, 1180061220, 46510173, 46513847, 46512088, 46510174, 46513311, 46513923, 46512094, 46513401, 46514383, 593967881, 593963626, 46514381, 46512077, 46512078, 46510176, 46512080, 46512083, 803959, 768111713, 1541210323, 1541210322, 1437174], 'stopNames': ['Küçük Sanayi Peron 4', 'Küçük Sanayi 3.Sk 1', 'Küçük Sanayi Cami 2', 'Küçük Sanayi 3', 'Küçük Sanayi 6', 'Çali Yolu 4', 'Çali Yolu 6', 'Demirci Cd. 18', 'Demirci Cd. 1', 'Demirci Cd. 6', 'Demirci Cd. 12', 'Demirci Cd. 14', 'Doğan Cd.1', 'Dere Sk. 1', 'Dere Sk. 5', 'Çali 9', 'Çali 7', 'Çali Kapali Yüzme Havuzu 2', 'Çali 3', 'Çakmak Halil Cami', 'Orman İşletme Şefliği', 'Çali 2', 'Koşuyolu Cd. 1', 'Hürriyet Caddesi 1/A', 'Yaylacık Yolu Cd. 1', 'Yaylacık Yolu Cd. 3', 'Yaylacık Yolu Cd. 5', 'Yaylacık 19. Sk. 1', 'Yaylacık 2 (Nilüfer)', 'Yaylacık 17 (Nilüfer)', 'Yaylacık 4 (Nilüfer)', 'Yaylacık 13 (Nilüfer)', 'Yaylacık 5 (Nilüfer)', 'Yaylacık 6 (Nilüfer)', 'Yaylacık 8 (Nilüfer)', 'Tahtalı 7', 'Tahtalı 6', 'Tahtalı 3', 'Tahtalı 14', 'Tahtalı 4', 'Tahtalı 10', 'Tahtalı 12', 'Tahtalı 16', 'Kayapa 1', 'Kayapa Yolu 1', 'Kayapa 8', 'Kayapa 2', 'Mehmet Akif Ersoy Cd. 2', 'Kayapa 15', 'Kayapa 11', 'Kayapa Toki Yolu 4', 'Atlı Çayır Blv. 4', 'Atlı Çayır Blv. 6', 'Atlı Çayır Blv. 12', 'Atlı Çayır Blv. 2', 'Kayapa Toki 2', 'Kayapa Toki 3', 'Kayapa Toki 1', 'Kayapa Toki 6', 'Kayapa Toki 8', 'Atlı Çayır Blv. 13', 'Kayapa Toki Yolu 1', 'Uludağ Üniversitesi İstasyonu 2', 'Üniversite Kavşağı Yan Yol 2', 'Uludağ Üniversitesi İstasyonu 4']}, {'tripPatternId': 16114600, 'stopIds': [1375191, 1541210326, 803960, 46512084, 46512082, 46512079, 46512085, 46512089, 46514379, 46510706, 46515369, 46514382, 46511056, 46512551, 46512093, 46512091, 46512090, 46512087, 46513848, 46512086, 1180061219, 46510172, 46510170, 46515280, 46510167, 46515265, 46515259, 46510166, 46514504, 46510163, 46510175, 46512549, 46510158, 46513332, 46513331, 46511632, 46511613, 46511449, 46511364, 1541637814, 1541639978, 1541639983, 1541639980, 1541639987, 1541639986, 1541641613, 1541641614, 534512798, 46514457, 626432186, 1371824, 1373052, 1370571, 1373988, 46513385, 46514475, 1541673599, 1541673602, 1541673603, 1421433, 1422085, 1541673611, 1541673612, 46510448], 'stopNames': ['Uludağ Üniversitesi Peron 5', 'Atatürk Cd. (B33 Duraği)', 'Atlı Çayır Blv. 14', 'Kayapa Toki 9', 'Kayapa Toki 7', 'Kayapa Toki 5', 'Kayapa Toki 10', 'Kayapa Toki 11', 'Atlı Çayır Blv. 1', 'Atlı Çayır Blv. 7', 'Atlı Çayır Blv. 5', 'Atlı Çayır Blv. 3', 'Kayapa Toki Yolu 6', 'Kayapa 14', 'Kayapa 10', 'Mehmet Akif Ersoy Cd. 1', 'Kayapa 9', 'Kayapa 7', 'Kayapa Yolu 2', 'Kayapa 6', 'Tahtalı 15', 'Tahtalı 13', 'Tahtalı 11', 'Tahtalı 5', 'Tahtalı 9', 'Tahtalı 2', 'Tahtalı 1', 'Tahtalı 8', 'Yaylacık 18 (Nilüfer)', 'Yaylacık 7 (Nilüfer)', 'Yaylacık 9 (Nilüfer)', 'Yaylacık 12 (Nilüfer)', 'Yaylacık 3 (Nilüfer)', 'Yaylacık 16 (Nilüfer)', 'Yaylacık 15 (Nilüfer)', 'Yaylacık Yolu Cd. 6', 'Yaylacık Yolu Cd. 4', 'Yaylacık Yolu Cd. 2', 'Koşuyolu Cd. 4', 'Koşuyolu Cd. 2', 'Çali Meydani', 'Çali 4', 'Çali Mezarliği', 'Çali 5', 'Çali Kapali Yüzme Havuzu 1', 'Çali 6', 'Ömer Biltekin Caddesi 31', 'Dere Sk. 6', 'Dere Sk. 2', 'Dere Cd.2', 'Demirci Cd. 19', 'Demirci Cd. 13', 'Demirci Cd. 9', 'Demirci Cd. 11', 'Demirci Cd. 17', 'Demirci Cd. 10', 'Çali Yolu 24', 'Çali Yolu 25', 'Çali Yolu 26', 'Küçük Sanayi 4', 'Küçük Sanayi 5', 'Küçük Sanayi Cami 1', 'Küçük Sanayi 1', 'Küçük Sanayi Peron 4']}], 'lineTrips': {'linesTrips': [{'lineId': 7168368, 'tripGroups': [{'tripIntervalsId': 158092536, 'departuresUtc': [1798182000000, 1798183200000, 1798184400000, 1798185600000, 1798187400000, 1798189200000, 1798191000000, 1798192800000, 1798194600000, 1798196400000]}, {'tripIntervalsId': 158092648, 'departuresUtc': [1798169400000]}, {'tripIntervalsId': 158093800, 'departuresUtc': [1798216200000]}, {'tripIntervalsId': 158093209, 'departuresUtc': [1798218600000, 1798219800000, 1798221600000]}, {'tripIntervalsId': 158092426, 'departuresUtc': [1798180800000]}, {'tripIntervalsId': 158092874, 'departuresUtc': [1798170600000]}, {'tripIntervalsId': 158092267, 'departuresUtc': [1798171800000, 1798172400000, 1798173000000, 1798173600000, 1798174200000, 1798174800000, 1798175400000, 1798176000000, 1798176900000, 1798177800000, 1798200000000, 1798201800000, 1798203600000, 1798204500000, 1798205400000, 1798206300000, 1798207200000, 1798208100000, 1798209000000, 1798209900000, 1798210800000, 1798211700000, 1798212600000, 1798213800000]}, {'tripIntervalsId': 158092572, 'departuresUtc': [1798198200000]}, {'tripIntervalsId': 158093164, 'departuresUtc': [1798178700000]}, {'tripIntervalsId': 158092525, 'departuresUtc': [1798217400000]}, {'tripIntervalsId': 158092832, 'departuresUtc': [1798215000000]}, {'tripIntervalsId': 158092230, 'departuresUtc': [1798179600000]}], 'tripIntervals': [{'tripIntervalsId': 158093164, 'tripPatternId': 16114600, 'intervals': [209, 334, 424, 457, 497, 537, 591, 670, 725, 786, 847, 979, 1039, 1078, 1151, 1191, 1283, 1352, 1416, 1478, 1531, 1629, 1685, 1726, 1751, 1836, 1892, 1972, 2031, 2069, 2098, 2130, 2158, 2175, 2236, 2307, 2345, 2394, 2462, 2511, 2551, 2583, 2640, 2704, 2735, 2773, 2842, 2924, 2981, 3080, 3132, 3200, 3261, 3310, 3346, 3375, 3432, 3482, 3558, 3597, 3656, 3717, 3787]}, {'tripIntervalsId': 158092572, 'tripPatternId': 16114600, 'intervals': [174, 286, 361, 389, 422, 455, 500, 566, 612, 663, 714, 824, 874, 906, 967, 1001, 1077, 1135, 1189, 1241, 1285, 1366, 1413, 1447, 1468, 1539, 1585, 1652, 1701, 1732, 1756, 1783, 1806, 1823, 1884, 1955, 1993, 2042, 2110, 2159, 2199, 2231, 2288, 2352, 2383, 2421, 2490, 2572, 2629, 2728, 2780, 2848, 2909, 2958, 3001, 3036, 3105, 3165, 3256, 3303, 3374, 3448, 3532]}, {'tripIntervalsId': 158092525, 'tripPatternId': 16114600, 'intervals': [209, 334, 424, 457, 497, 537, 591, 670, 712, 759, 806, 908, 954, 984, 1040, 1071, 1141, 1194, 1243, 1291, 1332, 1407, 1450, 1481, 1500, 1565, 1608, 1670, 1715, 1744, 1766, 1791, 1813, 1826, 1873, 1927, 1956, 1993, 2045, 2083, 2114, 2138, 2182, 2231, 2255, 2284, 2337, 2400, 2444, 2520, 2560, 2613, 2660, 2698, 2731, 2758, 2811, 2857, 2927, 2963, 3017, 3074, 3139]}, {'tripIntervalsId': 158093800, 'tripPatternId': 16114600, 'intervals': [209, 334, 424, 457, 497, 537, 591, 670, 725, 786, 847, 979, 1039, 1078, 1151, 1191, 1283, 1352, 1416, 1478, 1531, 1629, 1685, 1726, 1751, 1836, 1879, 1941, 1986, 2015, 2037, 2062, 2084, 2097, 2144, 2198, 2227, 2264, 2316, 2354, 2385, 2409, 2453, 2502, 2526, 2555, 2608, 2671, 2715, 2791, 2831, 2884, 2931, 2969, 3002, 3029, 3082, 3128, 3198, 3234, 3288, 3345, 3410]}, {'tripIntervalsId': 158092648, 'tripPatternId': 16114600, 'intervals': [161, 273, 342, 368, 398, 428, 470, 531, 573, 620, 667, 769, 815, 845, 901, 932, 1002, 1055, 1104, 1152, 1193, 1268, 1311, 1342, 1361, 1426, 1469, 1531, 1576, 1605, 1627, 1652, 1674, 1687, 1734, 1788, 1817, 1866, 1934, 1983, 2023, 2055, 2112, 2176, 2207, 2245, 2314, 2396, 2453, 2552, 2604, 2672, 2733, 2782, 2825, 2860, 2929, 2989, 3080, 3127, 3198, 3272, 3356]}, {'tripIntervalsId': 158092536, 'tripPatternId': 16114600, 'intervals': [174, 286, 361, 389, 422, 455, 500, 566, 612, 663, 714, 824, 874, 906, 967, 1001, 1077, 1135, 1189, 1241, 1285, 1366, 1413, 1447, 1468, 1539, 1585, 1652, 1701, 1732, 1756, 1783, 1806, 1820, 1871, 1930, 1962, 2003, 2059, 2100, 2134, 2161, 2209, 2263, 2289, 2320, 2377, 2445, 2493, 2575, 2618, 2675, 2726, 2767, 2803, 2832, 2889, 2939, 3015, 3054, 3113, 3174, 3244]}, {'tripIntervalsId': 158093209, 'tripPatternId': 16114600, 'intervals': [161, 263, 332, 358, 388, 418, 460, 521, 563, 610, 657, 759, 805, 835, 891, 922, 992, 1045, 1094, 1142, 1183, 1258, 1301, 1332, 1351, 1416, 1459, 1521, 1566, 1595, 1617, 1642, 1664, 1677, 1724, 1778, 1807, 1844, 1896, 1934, 1965, 1989, 2033, 2082, 2106, 2135, 2188, 2251, 2295, 2371, 2411, 2464, 2511, 2549, 2582, 2609, 2662, 2708, 2778, 2814, 2868, 2925, 2990]}, {'tripIntervalsId': 158092874, 'tripPatternId': 16114600, 'intervals': [161, 273, 342, 368, 398, 428, 470, 531, 573, 620, 681, 813, 873, 912, 985, 1025, 1117, 1186, 1250, 1312, 1365, 1463, 1519, 1560, 1585, 1670, 1726, 1806, 1865, 1903, 1932, 1964, 1992, 2009, 2070, 2141, 2179, 2228, 2296, 2345, 2385, 2417, 2474, 2538, 2569, 2607, 2676, 2758, 2815, 2914, 2966, 3034, 3095, 3144, 3187, 3222, 3291, 3351, 3442, 3489, 3560, 3634, 3718]}, {'tripIntervalsId': 158092426, 'tripPatternId': 16114600, 'intervals': [209, 334, 424, 457, 497, 537, 591, 670, 725, 786, 847, 979, 1039, 1078, 1151, 1191, 1283, 1341, 1395, 1447, 1491, 1572, 1619, 1653, 1674, 1745, 1791, 1858, 1907, 1938, 1962, 1989, 2012, 2026, 2077, 2136, 2168, 2209, 2265, 2306, 2340, 2367, 2415, 2469, 2495, 2526, 2583, 2651, 2699, 2781, 2824, 2881, 2932, 2973, 3009, 3038, 3095, 3145, 3221, 3260, 3319, 3380, 3450]}, {'tripIntervalsId': 158092267, 'tripPatternId': 16114600, 'intervals': [209, 334, 424, 457, 497, 537, 591, 670, 725, 786, 847, 979, 1039, 1078, 1151, 1191, 1283, 1352, 1416, 1478, 1531, 1629, 1685, 1726, 1751, 1836, 1892, 1972, 2031, 2069, 2098, 2130, 2158, 2175, 2236, 2307, 2345, 2394, 2462, 2511, 2551, 2583, 2640, 2704, 2735, 2773, 2842, 2924, 2981, 3080, 3132, 3200, 3261, 3310, 3353, 3388, 3457, 3517, 3608, 3655, 3726, 3800, 3884]}, {'tripIntervalsId': 158092230, 'tripPatternId': 16114600, 'intervals': [209, 334, 424, 457, 497, 537, 591, 670, 725, 786, 847, 979, 1039, 1078, 1151, 1191, 1283, 1352, 1416, 1478, 1531, 1629, 1685, 1726, 1751, 1836, 1892, 1972, 2031, 2069, 2098, 2130, 2158, 2175, 2236, 2307, 2345, 2394, 2462, 2503, 2537, 2564, 2612, 2666, 2692, 2723, 2780, 2848, 2896, 2978, 3021, 3078, 3129, 3170, 3206, 3235, 3292, 3342, 3418, 3457, 3516, 3577, 3647]}, {'tripIntervalsId': 158092832, 'tripPatternId': 16114600, 'intervals': [209, 334, 424, 457, 497, 537, 591, 670, 725, 786, 847, 979, 1039, 1078, 1151, 1191, 1283, 1352, 1416, 1478, 1531, 1629, 1685, 1726, 1751, 1836, 1892, 1972, 2031, 2069, 2098, 2130, 2158, 2175, 2236, 2307, 2345, 2394, 2462, 2511, 2551, 2583, 2640, 2704, 2735, 2773, 2842, 2924, 2981, 3080, 3120, 3173, 3220, 3258, 3291, 3318, 3371, 3417, 3487, 3523, 3577, 3634, 3699]}]}, {'lineId': 7168376, 'tripGroups': [{'tripIntervalsId': 159737825, 'departuresUtc': [1798215000000]}, {'tripIntervalsId': 159737774, 'departuresUtc': [1798182600000, 1798183500000, 1798185600000, 1798187400000, 1798191000000, 1798192800000, 1798194600000, 1798196400000]}, {'tripIntervalsId': 159737934, 'departuresUtc': [1798218000000]}, {'tripIntervalsId': 159737748, 'departuresUtc': [1798171800000, 1798172400000, 1798173000000, 1798173900000, 1798174800000, 1798175700000, 1798176600000, 1798177800000, 1798200000000, 1798201800000, 1798202700000, 1798203600000, 1798204500000, 1798205400000, 1798206300000, 1798207200000, 1798209000000, 1798210200000, 1798211400000, 1798212600000, 1798213800000]}, {'tripIntervalsId': 159737972, 'departuresUtc': [1798170000000]}, {'tripIntervalsId': 159737765, 'departuresUtc': [1798180200000]}, {'tripIntervalsId': 159737845, 'departuresUtc': [1798170600000]}, {'tripIntervalsId': 159738311, 'departuresUtc': [1798198200000]}, {'tripIntervalsId': 159737901, 'departuresUtc': [1798169400000]}, {'tripIntervalsId': 159737931, 'departuresUtc': [1798181400000]}], 'tripIntervals': [{'tripIntervalsId': 159737845, 'tripPatternId': 16104388, 'intervals': [39, 102, 158, 187, 253, 295, 391, 444, 486, 538, 577, 619, 718, 806, 883, 913, 956, 998, 1032, 1065, 1106, 1145, 1202, 1259, 1303, 1371, 1413, 1455, 1471, 1499, 1532, 1563, 1601, 1647, 1739, 1795, 1881, 1905, 1943, 1973, 2089, 2131, 2206, 2267, 2338, 2430, 2472, 2545, 2577, 2633, 2764, 2820, 2883, 2941, 3022, 3072, 3112, 3150, 3184, 3274, 3439, 3598, 3755, 3923]}, {'tripIntervalsId': 159737765, 'tripPatternId': 16104388, 'intervals': [51, 133, 206, 243, 329, 383, 508, 577, 631, 698, 749, 804, 903, 991, 1068, 1098, 1141, 1183, 1217, 1250, 1291, 1330, 1387, 1444, 1488, 1556, 1598, 1640, 1656, 1684, 1717, 1748, 1786, 1832, 1909, 1956, 2028, 2048, 2080, 2105, 2202, 2237, 2300, 2351, 2410, 2487, 2522, 2583, 2610, 2657, 2766, 2813, 2866, 2914, 2982, 3024, 3057, 3089, 3117, 3192, 3330, 3463, 3594, 3734]}, {'tripIntervalsId': 159737972, 'tripPatternId': 16104388, 'intervals': [39, 102, 158, 187, 253, 295, 391, 444, 486, 538, 577, 619, 695, 763, 822, 845, 878, 910, 936, 961, 992, 1022, 1066, 1110, 1144, 1196, 1228, 1270, 1286, 1314, 1347, 1378, 1416, 1462, 1554, 1610, 1696, 1720, 1758, 1788, 1904, 1946, 2021, 2082, 2153, 2245, 2287, 2360, 2392, 2448, 2579, 2635, 2698, 2756, 2837, 2887, 2927, 2965, 2999, 3089, 3254, 3413, 3570, 3738]}, {'tripIntervalsId': 159737748, 'tripPatternId': 16104388, 'intervals': [51, 133, 206, 243, 329, 383, 508, 577, 631, 698, 749, 804, 903, 991, 1068, 1098, 1141, 1183, 1217, 1250, 1291, 1330, 1387, 1444, 1488, 1556, 1598, 1640, 1656, 1684, 1717, 1748, 1786, 1832, 1924, 1980, 2066, 2090, 2128, 2158, 2274, 2316, 2391, 2452, 2523, 2615, 2657, 2730, 2762, 2818, 2949, 3005, 3068, 3126, 3207, 3257, 3297, 3335, 3369, 3459, 3624, 3783, 3940, 4108]}, {'tripIntervalsId': 159738311, 'tripPatternId': 16104388, 'intervals': [43, 112, 173, 204, 276, 321, 425, 483, 528, 584, 627, 673, 756, 829, 893, 918, 954, 989, 1017, 1045, 1079, 1112, 1159, 1207, 1244, 1301, 1336, 1371, 1385, 1409, 1436, 1462, 1494, 1532, 1609, 1656, 1728, 1748, 1780, 1805, 1921, 1963, 2038, 2099, 2170, 2262, 2304, 2377, 2409, 2465, 2596, 2652, 2715, 2773, 2854, 2904, 2944, 2982, 3016, 3106, 3271, 3430, 3587, 3755]}, {'tripIntervalsId': 159737825, 'tripPatternId': 16104388, 'intervals': [51, 133, 206, 243, 329, 383, 508, 577, 631, 698, 749, 804, 903, 991, 1068, 1098, 1141, 1183, 1217, 1250, 1291, 1330, 1387, 1444, 1488, 1556, 1598, 1640, 1656, 1684, 1717, 1748, 1786, 1832, 1924, 1980, 2066, 2090, 2128, 2158, 2274, 2316, 2391, 2452, 2523, 2615, 2657, 2730, 2762, 2818, 2949, 3005, 3054, 3098, 3160, 3199, 3230, 3260, 3286, 3355, 3482, 3605, 3726, 3855]}, {'tripIntervalsId': 159737901, 'tripPatternId': 16104388, 'intervals': [39, 102, 158, 187, 253, 295, 391, 444, 486, 538, 577, 619, 695, 763, 822, 845, 878, 910, 936, 961, 992, 1022, 1066, 1110, 1144, 1196, 1228, 1261, 1273, 1295, 1320, 1344, 1373, 1408, 1479, 1522, 1588, 1606, 1635, 1658, 1747, 1779, 1837, 1898, 1969, 2061, 2103, 2176, 2208, 2264, 2395, 2451, 2514, 2572, 2653, 2703, 2743, 2781, 2815, 2905, 3070, 3229, 3386, 3554]}, {'tripIntervalsId': 159737934, 'tripPatternId': 16104388, 'intervals': [39, 102, 158, 187, 253, 295, 391, 444, 486, 538, 577, 619, 695, 763, 822, 845, 878, 910, 936, 961, 992, 1022, 1066, 1110, 1144, 1196, 1228, 1261, 1273, 1295, 1320, 1344, 1373, 1408, 1479, 1522, 1588, 1606, 1635, 1658, 1747, 1779, 1837, 1884, 1938, 2009, 2041, 2097, 2122, 2165, 2266, 2309, 2358, 2402, 2464, 2503, 2534, 2564, 2590, 2659, 2786, 2909, 3030, 3159]}, {'tripIntervalsId': 159737774, 'tripPatternId': 16104388, 'intervals': [43, 112, 173, 204, 276, 321, 425, 483, 528, 584, 627, 673, 756, 829, 893, 918, 954, 989, 1017, 1045, 1079, 1112, 1159, 1207, 1244, 1301, 1336, 1371, 1385, 1409, 1436, 1462, 1494, 1532, 1609, 1656, 1728, 1748, 1780, 1805, 1902, 1937, 2000, 2051, 2110, 2187, 2222, 2283, 2310, 2357, 2466, 2513, 2566, 2614, 2682, 2724, 2757, 2789, 2817, 2892, 3030, 3163, 3294, 3434]}, {'tripIntervalsId': 159737931, 'tripPatternId': 16104388, 'intervals': [51, 133, 206, 243, 329, 383, 508, 577, 631, 687, 730, 776, 859, 932, 996, 1021, 1057, 1092, 1120, 1148, 1182, 1215, 1262, 1310, 1347, 1404, 1439, 1474, 1488, 1512, 1539, 1565, 1597, 1635, 1712, 1759, 1831, 1851, 1883, 1908, 2005, 2040, 2103, 2154, 2213, 2290, 2325, 2386, 2413, 2460, 2569, 2616, 2669, 2717, 2785, 2827, 2860, 2892, 2920, 2995, 3133, 3266, 3397, 3537]}]}]}}


def moovit_option(name, default=None):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


@st.cache_resource
def moovit_state():
    return {"lock": threading.RLock(), "cache": {}, "blocked_until": 0,
            "error": "", "next": 0.0}


def moovit_request(endpoint, payload, ttl):
    """Tek kaynak önbelleği; aynı istek dönüşü bitmeden yeniden atılmaz."""
    if endpoint not in ("group-trips", "lines-arrivals"):
        raise ApiError("Moovit: tanımsız servis.")
    if moovit_option("MOOVIT_ENABLED", MOOVIT_CONFIG_DEFAULT) is not True:
        raise ApiError("Moovit bağlantısı ayarlardan kapatılmış.")
    import json
    from email.utils import parsedate_to_datetime
    key = (endpoint, json.dumps(payload, sort_keys=True, separators=(",", ":")))
    state = moovit_state()
    with state["lock"]:
        now = time.monotonic()
        item = state["cache"].get(key)
        if item and now < item[0]:
            return item[1]
        if now < state["blocked_until"]:
            raise ApiError(state["error"] or "Moovit geçici olarak bekletiliyor.")
        delay = state["next"] - now
        if delay > 0:
            time.sleep(delay)
        state["next"] = time.monotonic() + 1.0
        headers = {"Accept": "application/json", "Content-Type": "application/json",
                   "moovit_metro_id": "3663", "moovit_customer_id": "4908"}
        # Yalnız sağlayıcının uygulamaya tahsis ettiği, sunucu kullanımına
        # izinli Bearer kimlik bilgisi varsa kullanılır. Tarayıcı tokenı değil.
        token = moovit_option("MOOVIT_SERVICE_BEARER", "")
        if isinstance(token, str) and token.strip():
            headers["Authorization"] = "Bearer " + token.strip()
        try:
            response = requests.post(MOOVIT_BASE + endpoint, json=payload,
                                     headers=headers, timeout=(4, 8), allow_redirects=False)
            if response.status_code != 200:
                code = response.status_code
                # Yetki reddinde otomatik yenileme isteği yağdırmaz.
                pause = 3600 if code in (401, 403) else 120 if code in (429, 503) else 60
                try:
                    pause = max(pause, int(response.headers.get("Retry-After", "0")))
                except (ValueError, TypeError):
                    try:
                        pause = max(pause, (parsedate_to_datetime(response.headers["Retry-After"]) -
                                            datetime.now(timezone.utc)).total_seconds())
                    except (KeyError, ValueError, TypeError, OverflowError):
                        pass
                state["blocked_until"] = time.monotonic() + pause
                state["error"] = (f"Moovit HTTP {code}. " +
                                  ("Sunucu erişim yetkisi gerekiyor; Otobüs Nerede çalışmaya devam eder."
                                   if code in (401, 403) else "Sağlayıcı geçici olarak bekletiliyor."))
                raise ApiError(state["error"], code)
            value = response.json()
            if endpoint == "lines-arrivals" and not isinstance(value, list):
                raise ValueError("Varış yanıtı liste değil")
            if endpoint == "group-trips" and not isinstance(value, dict):
                raise ValueError("Tarife yanıtı nesne değil")
            if endpoint == "lines-arrivals":
                polls = [x.get("nextPollingIntervalSecs") for x in value if isinstance(x, dict)]
                polls = [x for x in polls if isinstance(x, (int, float)) and 0 < x <= 3600]
                ttl = max(ttl, max(polls, default=20))
            if len(state["cache"]) >= 256:
                state["cache"] = {k:v for k,v in state["cache"].items() if v[0] > time.monotonic()}
                if len(state["cache"]) >= 256:
                    state["cache"].pop(next(iter(state["cache"])))
            state["cache"][key] = (time.monotonic() + ttl, value)
            return value
        except (requests.exceptions.RequestException, ValueError) as exc:
            state["blocked_until"] = time.monotonic() + 60
            state["error"] = f"Moovit bağlantı/yanıt hatası ({type(exc).__name__}). Otobüs Nerede etkilenmez."
            raise ApiError(state["error"]) from exc


def moovit_date():
    from datetime import date
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    return today.isoformat(), (today - date(1970, 1, 1)).days


def moovit_hhmm(ms, seconds=False):
    from zoneinfo import ZoneInfo
    try:
        return datetime.fromtimestamp(float(ms)/1000, timezone.utc).astimezone(
            ZoneInfo("Europe/Istanbul")).strftime("%H:%M:%S" if seconds else "%H:%M")
    except (ValueError, OverflowError, TypeError, OSError):
        return "—"


def moovit_schedule(raw, group_id):
    """HAR'da doğrulanan tarifeyi ayrı yön/pattern/stop dizilerine dönüştürür."""
    if not isinstance(raw, dict):
        raise ApiError("Moovit: geçersiz tarife.")
    group = raw.get("syncedLineGroup")
    if not isinstance(group, dict) or group.get("groupId") != group_id:
        raise ApiError("Moovit: hat grubu doğrulanamadı.")
    stops = {int(x["stopId"]): {"id": int(x["stopId"]), "name": str(x.get("stopName") or ""),
                               "code": str(x.get("stopCode") or "")}
             for x in raw.get("syncedStops", []) if isinstance(x, dict) and isinstance(x.get("stopId"), int)}
    patterns = {}
    for x in raw.get("syncedPatterns", []):
        if not isinstance(x, dict) or not isinstance(x.get("tripPatternId"), int):
            continue
        ids, names = x.get("stopIds", []), x.get("stopNames", [])
        if not isinstance(ids, list) or not ids or not all(isinstance(i,int) for i in ids):
            continue
        if not isinstance(names, list):
            names = []
        patterns[x["tripPatternId"]] = [
            stops.get(i, {"id": i, "name": str(names[n]) if n < len(names) else str(i), "code": ""})
            for n,i in enumerate(ids)]
    lines = {}
    for line in raw.get("lineTrips", {}).get("linesTrips", []):
        if not isinstance(line, dict) or not isinstance(line.get("lineId"), int):
            continue
        intervals = {x["tripIntervalsId"]:x for x in line.get("tripIntervals", [])
                     if isinstance(x, dict) and "tripIntervalsId" in x}
        trips = []
        pids = set()
        for g in line.get("tripGroups", []):
            if not isinstance(g, dict):
                continue
            iv = intervals.get(g.get("tripIntervalsId"), {})
            pid = iv.get("tripPatternId")
            if pid not in patterns:
                continue
            pids.add(pid)
            offsets = iv.get("intervals", [])
            # Her interval başlangıçtan itibaren saniyedir, ilk durak 0.
            if isinstance(offsets, list) and len(offsets) == len(patterns[pid])-1:
                offsets = [0] + offsets
            if (not isinstance(offsets, list) or len(offsets) != len(patterns[pid])
                or not all(isinstance(i,(int,float)) and 0 <= i <= 86400 for i in offsets)
                or offsets != sorted(offsets)):
                offsets = []
            for ms in g.get("departuresUtc", []):
                if isinstance(ms,(int,float)) and 0 < ms < 10**14:
                    trips.append({"ms": int(ms), "pattern": pid, "offsets": offsets})
        lines[line["lineId"]] = {"pattern_ids": sorted(pids), "trips": sorted(trips,key=lambda x:x["ms"])}
    for x in group.get("lineSummaries", []):
        if isinstance(x,dict) and x.get("lineId") in lines:
            lines[x["lineId"]]["name"] = str(x.get("destination") or x["lineId"])
    if not lines or not patterns:
        raise ApiError("Moovit: yön veya durak dizisi eksik.")
    return {"lines":lines, "patterns":patterns}


def moovit_arrivals(raw, schedule, line_id, stop_id, now_ms=None):
    """SCHEDULED araçlar GPS aracı sayılmaz; hat/durak eşleşmesi zorunlu."""
    now_ms = time.time()*1000 if now_ms is None else now_ms
    rows = []
    matching = [x for x in raw if isinstance(x,dict) and x.get("stopId") == stop_id
                and isinstance(x.get("lineArrivals"),dict)
                and x["lineArrivals"].get("lineId") == line_id]
    if len(matching) != 1 or not isinstance(matching[0]["lineArrivals"].get("arrivals"),list):
        raise ApiError("Moovit: istenen hat/durak yanıtla eşleşmedi.")
    for a in matching[0]["lineArrivals"]["arrivals"]:
        if not isinstance(a,dict):
            continue
        v = a.get("vehicleLocation")
        v = v if isinstance(v,dict) else {}
        plate = str(v.get("vehicleId") or "")
        rt, plan = a.get("rtEtdUTC"), a.get("staticEtdUTC")
        realtime = isinstance(rt,(int,float)) and 0 < rt < 10**14
        planned = isinstance(plan,(int,float)) and 0 < plan < 10**14
        if not realtime and not planned:
            continue
        sample = v.get("vehicleSampleTimeUtc")
        age = (now_ms-sample)/1000 if isinstance(sample,(int,float)) else None
        source = v.get("locationSource")
        live = bool(realtime and is_plate(plate) and source == 1 and not plate.startswith("SCHEDULED:"))
        fresh = live and age is not None and -10 <= age <= MOOVIT_MAX_GPS_AGE
        loc = v.get("latlon") if isinstance(v.get("latlon"),dict) else {}
        try:
            xy = coords(float(loc["latitude"])/1e6,float(loc["longitude"])/1e6) if fresh else None
        except (KeyError, TypeError, ValueError):
            xy = None
        pid = a.get("patternId")
        seq = schedule["patterns"].get(pid, [])
        pr = v.get("progress") if isinstance(v.get("progress"),dict) else {}
        idx, target = pr.get("nextStopIndex"), a.get("stopIndex")
        target_ok = (isinstance(target,int) and 0 <= target < len(seq) and seq[target]["id"] == stop_id)
        idx_ok = isinstance(idx,int) and 0 <= idx < len(seq)
        remaining = target-idx if fresh and target_ok and idx_ok and target >= idx else None
        rows.append({"plate":plate if live else None, "kind":"Canlı GPS" if fresh else
                     "GPS eski/belirsiz" if live else "Tarifeli" if not realtime else "Tahmin (GPS doğrulanmadı)",
                     "live":fresh,"rt":rt if realtime else None,"planned":plan if planned else None,
                     "eta":(rt-now_ms)/60000 if fresh and rt >= now_ms else None,
                     "delay":(rt-plan)/60000 if fresh and planned else None,
                     "remaining":remaining,"next":seq[idx]["name"] if fresh and idx_ok else None,
                     "idx":idx if fresh and idx_ok and target_ok else None,"pattern":pid,"xy":xy,
                     "line":line_id,"stop":stop_id,"sample":sample if live else None})
    return rows


def moovit_pair(rows, plates):
    """Yalnız aynı hat, pattern ve hedef durağındaki iki taze GPS kaydı."""
    found = [[r for r in rows if r["live"] and r["plate"] and
              plate_key(r["plate"]) == plate_key(p)] for p in plates]
    if len(found) != 2 or any(len(f)!=1 for f in found):
        return None
    a,b = found[0][0],found[1][0]
    if a["eta"] is None or b["eta"] is None or (a["line"],a["stop"],a["pattern"]) != (b["line"],b["stop"],b["pattern"]):
        return None
    gap = abs(a["idx"]-b["idx"]) if a["idx"] is not None and b["idx"] is not None else None
    return {"gap":gap,"minutes":abs(a["rt"]-b["rt"])/60000,
            "leader":a["plate"] if a["rt"]<b["rt"] else b["plate"] if b["rt"]<a["rt"] else "—"}


@st.cache_data
def moovit_archive():
    return moovit_schedule(MOOVIT_ARCHIVE, MOOVIT_GROUPS["B33"])


def moovit_stop_ids():
    # Arşivdeki gerçek, Moovit'e özgü ID'ler; Otobüs Nerede ile aynı kabul edilmez.
    return {str(s["id"]) for seq in moovit_archive()["patterns"].values() for s in seq}


def moovit_context(parsed, raw, result):
    codes = parsed["value"] if parsed["kind"]=="compare" else [parsed["value"]] if parsed["kind"]=="route" else []
    codes = list(codes) + [r["hatkodu"] for r in result.get("rows",[])]
    if (any(route_key(c)=="B33" for c in codes)
        or re.search(r"(?<![A-Z0-9])B\s*/?\s*33(?![A-Z0-9])", fold(raw))
        or result.get("moovit_target")):
        return "B33"
    return None


def moovit_panel(parsed, raw, result):
    code = moovit_context(parsed,raw,result)
    if not code:
        return
    st.subheader("Moovit · B/33 sefer ve varış analizi")
    st.caption("Pilot hat B33. Moovit durağı ve hat yönü kendi kimlikleriyle sorgulanır; bu servis tüm filo listesini vermez.")
    date, day = moovit_date()
    archive = False
    try:
        data = moovit_request("group-trips", {"lineGroupId": MOOVIT_GROUPS[code],
                                             "dayOffset": day, "isExtended": 1, "revision": 0}, MOOVIT_DAY_TTL)
        schedule = moovit_schedule(data,MOOVIT_GROUPS[code])
        from zoneinfo import ZoneInfo
        from datetime import date as calendar_date, timedelta
        expected = calendar_date.fromisoformat(date)
        dates = {datetime.fromtimestamp(t["ms"]/1000,timezone.utc).astimezone(ZoneInfo("Europe/Istanbul")).date()
                 for line in schedule["lines"].values() for t in line["trips"]}
        if dates and (expected not in dates or dates - {expected, expected+timedelta(days=1)}):
            raise ApiError("Moovit: tarife tarihi istenen günle eşleşmiyor.")
        st.caption("Moovit tarife tarihi: "+date+" · Planlı seferler")
    except (ApiError,TypeError,ValueError,KeyError,AttributeError) as e:
        schedule = moovit_archive()
        archive = True
        st.warning(f"Moovit güncel tarifesi alınamadı. {str(e) if isinstance(e,ApiError) else 'Yanıt doğrulanamadı.'}")
        st.caption("Tarife ve durak listesi 25.12.2026 HAR arşivinden; güncel/gerçekleşmiş sefer olarak gösterilmez.")
    wanted = parsed["value"] if parsed["kind"]=="plate_pair" else [parsed["value"]] if parsed["kind"]=="plate" else []
    for lid,line in sorted(schedule["lines"].items()):
        departures = sorted({t["ms"] for t in line["trips"]})
        name = line.get("name") or str(lid)
        c1,c2 = st.columns([3,1])
        c1.markdown("**"+name+"**")
        c2.metric("Tarifeli sefer",len(departures))
        if departures:
            with st.expander(f"Sefer saatleri · {name}"):
                st.write(" · ".join(moovit_hhmm(x) for x in departures))
    options = {}
    target = result.get("moovit_target")
    for lid,line in schedule["lines"].items():
        for pid in line["pattern_ids"]:
            for s in schedule["patterns"].get(pid,[]):
                label = f'{line.get("name",lid)} · {s["name"]} ({s["id"]})'
                options[label] = (lid,s["id"],pid)
    if not options:
        st.caption("Moovit'te seçilebilir durak yok.")
        return
    # Bilinen Moovit ID girildiyse otomatik olarak o durağı seçer.
    labels = list(options)
    if target:
        matches = [label for label in labels if str(options[label][1])==str(target)]
        if matches:
            labels=matches
    # B33 hat sorgusunda ilk canlı kontrol, doğrulanmış ara durak Çalı 2.
    # Kullanıcı başka durağı seçebilir; plaka aramasında hedef uydurulmaz.
    default_index = 1 if target and labels else 0
    if parsed["kind"]=="route" and not target:
        default_index = next((i+1 for i,label in enumerate(labels)
                              if options[label][1]==1541639979 and options[label][0]==7168376),0)
    choice = remember_select("Moovit hedef durağı",["Durak seçiniz"]+labels,
                             key="moovit_stop_"+code,index=default_index)
    if choice not in options:
        return
    lid,sid,pid = options[choice]
    line = schedule["lines"][lid]
    planned_at_stop = []
    for trip in line["trips"]:
        seq = schedule["patterns"].get(trip["pattern"],[])
        indices = [i for i,s in enumerate(seq) if s["id"]==sid]
        if len(indices)==1 and len(trip["offsets"])==len(seq):
            planned_at_stop.append(trip["ms"]+trip["offsets"][indices[0]]*1000)
    with st.expander("Seçilen durakta tarifeli saatler" + (" · arşiv" if archive else "")):
        if planned_at_stop:
            st.write(" · ".join(moovit_hhmm(ms) for ms in sorted(set(planned_at_stop))))
        else:
            st.caption("Durak tarifesi hesaplanamadı.")
    try:
        raw = moovit_request("lines-arrivals", {"params":{"lineStopPairs":[{"stopId":sid,"lineId":lid}]}}, 10)
        rows = moovit_arrivals(raw,schedule,lid,sid)
    except (ApiError,TypeError,ValueError,KeyError,AttributeError) as e:
        st.warning(str(e) if isinstance(e,ApiError) else "Moovit varış yanıtı doğrulanamadı.")
        return
    live = [r for r in rows if r["live"]]
    st.caption("Canlı kayıtlar yalnız seçilen hat/durağın tahmini varışlarıdır. GPS örneği 120 saniyeden eskiyse canlı haritaya eklenmez.")
    st.dataframe(pd.DataFrame([{"Plaka":r["plate"] or "—","Durum":r["kind"],
        "Sonraki durak":r["next"] or "—","Kalan durak aralığı":r["remaining"],
        "Tahmini dk":round(r["eta"],1) if r["eta"] is not None else None,
        "Tarifeli saat":moovit_hhmm(r["planned"],True),
        "Canlı tahmin":moovit_hhmm(r["rt"],True) if r["live"] else "—",
        "Tarife farkı (dk)":round(r["delay"],1) if r["delay"] is not None else None,
        "GPS saati":moovit_hhmm(r["sample"],True)} for r in rows]),hide_index=True,use_container_width=True)
    if not rows:
        st.info("Seçilen durağa yaklaşan kayıt dönmedi; hattın boş olduğu anlamına gelmez.")
    if wanted:
        selected = [r for r in live if plate_key(r["plate"]) in set(wanted)]
        for r in selected:
            st.info(f'{r["plate"]} · sonraki durak: {r["next"] or "—"} · '+
                    (f'{r["eta"]:.1f} dk tahmini varış' if r["eta"] is not None else "ETA yok"))
        if not selected:
            st.caption("Aranan plaka bu hedefteki Moovit canlı varışlarında yok; bu tüm araçları kapsamaz.")
        if len(wanted)==2:
            comparison=moovit_pair(rows,wanted)
            if comparison:
                a,b,c=st.columns(3)
                a.metric("Durak sırası farkı",comparison["gap"] if comparison["gap"] is not None else "—")
                b.metric("Canlı ETA farkı",f'{comparison["minutes"]:.1f} dk')
                c.metric("Önce varması beklenen",comparison["leader"])
            else:
                st.caption("İki plakanın aynı hedefte doğrulanmış canlı tahmini yok; Moovit fark hesaplanmadı.")
    points=[r for r in live if r["xy"]]
    if points:
        m=folium.Map(location=points[0]["xy"],zoom_start=13)
        for r in points:
            folium.Marker(r["xy"],tooltip=escape(r["plate"]),icon=folium.Icon(color="blue",icon="bus",prefix="fa")).add_to(m)
        if len(points)>1:m.fit_bounds([r["xy"] for r in points])
        st_folium(m,height=350,use_container_width=True,key="moovit_map_"+str(lid)+"_"+str(sid),returned_objects=[])


def alternative_ui():
    st.title("🚌 CNTOOTURK | Ulaşım Kontrol Merkezi")
    st.caption("Otobüs Nerede • Moovit B33 pilotu • Canlı filo ve durak analizi • Tek arama")
    st.caption("Ücretsiz kural tabanlı doğal dil sorgulaması; üretken yapay zekâ değildir. Hız ve yolcu verileri yayınlanmıyor.")
    with st.form('unified_search'):
        query=st.text_input('Hat, plaka veya ulaşım sorusu',placeholder='B/33 | 16M10171 ve 16M10172 | durak 46510448')
        go=st.form_submit_button('SORGULA',type='primary')
    if go:
        parsed=parse_query(query)
        if parsed['kind']=='unknown':
            st.warning('Örnek: B/12, 16M10171 nerede, B/12 ile B/38 karşılaştır, durak 3058.')
            return
        for key in ('unified_result','unified_selected','remember_unified_selected','pair_target','remember_pair_target','moovit_stop_B33','remember_moovit_stop_B33'):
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
        moovit_panel(parsed,query,result)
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

# Birincil kaynak: Otobüs Nerede; Moovit B33 pilotu ayrı bağlantı ve önbellek kullanır.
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
