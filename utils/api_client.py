import requests
from config.settings import BASE_URL, API_TOKEN

HEADERS = {
    "Authorization": API_TOKEN,  # should be "Bearer <token>" in settings
    "Content-Type": "application/json"
}

def api_get(endpoint, params=None):
    """
    GET wrapper that returns 'data' list or empty list and prints debug info.
    params: dict for query parameters (used for m_gen group filtering, etc.)
    """
    url = f"{BASE_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    try:
        resp = requests.get(url, headers=HEADERS, params=params, timeout=30)
    except Exception as e:
        print(f"[WARN] GET {endpoint} exception: {e}")
        return []
    if resp.status_code != 200:
        print(f"[WARN] Gagal GET {endpoint}: {resp.status_code} | {resp.text[:200]}")
        return []
    js = resp.json()    
    data = js.get("data") if isinstance(js, dict) else None
    if data is None:
        # maybe API response wraps differently, try to return whole json
        print(f"[INFO] GET {endpoint} returned non-standard json, returning raw json list if possible")
        if isinstance(js, list):
            return js
        return []
    return data

def api_put(endpoint, data):
    """
    PUT wrapper untuk update data (sesuai format endpoint API `operation/m_gen/...`)
    """
    url = f"{BASE_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    try:
        resp = requests.put(url, headers=HEADERS, json=data, timeout=60)
    except Exception as e:
        class _E:
            status_code = 0
            text = str(e)
        return _E()
    return resp

def api_post(endpoint, data):
    url = f"{BASE_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    try:
        resp = requests.post(url, headers=HEADERS, json=data, timeout=60)
    except Exception as e:
        # emulate Response-like object minimal fields
        class _E:
            status_code = 0
            text = str(e)
        return _E()
    return resp