import pandas as pd
from utils.api_client import api_get, api_put
from utils.match_helper import find_id_by_name
from utils.logger import log_results
from time import sleep

def migrasi_wilayah(filepath, start_row=246, end_row=247, fuzzy_threshold=0.9):

    print("=== MULAI MIGRASI RELASI CITY → WILAYAH ===")
    
    # === Load referensi existing data ===
    print("[LOAD] Mengambil referensi CITY...")
    existing_city = api_get("m_gen", params={
        "paginate": 5000,
        "simplest": True,
        "scopes": "filterByGroup",
        "group": "CITY",
        "where": "this.is_active=true"
    })
    print(f"   → CITY: {len(existing_city)} data")
    
    print("[LOAD] Mengambil referensi WILAYAH (ZONA)...")
    existing_zona = api_get("m_gen", params={
        "paginate": 200,
        "simplest": True,
        "scopes": "filterByGroup",
        "group": "WILAYAH",
        "where": "this.is_active=true"
    })
    print(f"   → WILAYAH: {len(existing_zona)} data")
    
    print("------------------------------------------------------------")
    
    df = pd.read_excel(filepath)
    
    if start_row and end_row:
        df = df.iloc[start_row - 1:end_row]
        print(f"[INFO] Menjalankan migrasi baris {start_row}–{end_row}")
    
    success, failed = [], []
    
    for idx, row in df.iterrows():
        city_name = str(row.get("DISTRICT") or "").strip()
        zone_code = str(row.get("ZONE_CODE") or "").strip()
        
        if not city_name or not zone_code:
            print(f"[SKIP] Data tidak lengkap di baris {idx + 1}")
            continue
        
        # Match ZONA berdasarkan code (misal: "4" → "ZONA 4")
        zona_label = f"ZONA {zone_code}"
        zona_id = find_id_by_name(existing_zona, zona_label, fuzzy_threshold, 
                                  match_fields=("value1",))
        
        if not zona_id:
            print(f"[WARN] Zona '{zona_label}' tidak ditemukan untuk CITY '{city_name}'")
            failed.append({
                "city": city_name, 
                "zone": zona_label, 
                "error": "Zona tidak ditemukan"
            })
            continue
        
        # Match CITY
        city_id = find_id_by_name(existing_city, city_name, fuzzy_threshold, 
                                 match_fields=("value1",))
        
        if not city_id:
            print(f"[WARN] CITY '{city_name}' tidak ditemukan di database")
            failed.append({
                "city": city_name, 
                "zone": zona_label, 
                "error": "CITY tidak ditemukan"
            })
            continue
        
        # Ambil data lengkap CITY untuk update
        print(f"[FETCH] Mengambil data lengkap CITY '{city_name}' (id={city_id})...")
        city_detail = api_get(f"m_gen/{city_id}", params={
            "join": True,
            "transform": True
        })
        
        if not city_detail:
            print(f"[ERROR] Gagal fetch detail CITY '{city_name}'")
            failed.append({
                "city": city_name,
                "zone": zona_label,
                "error": "Gagal fetch detail CITY"
            })
            continue
        
        # Memastikan city_detail adalah dict, bukan list
        if isinstance(city_detail, list) and len(city_detail) > 0:
            city_detail = city_detail[0]
        
        # Update key3 dengan zona_id
        city_detail["key3"] = str(zona_id)
        
        # FIX: Menambahkan field 'group' yang required oleh backend
        city_detail["group"] = "CITY"
        
        # Konversi is_active ke integer
        city_detail["is_active"] = 1 if city_detail.get("is_active") else 0
        
        # Hapus field yang tidak diperlukan untuk update
        fields_to_remove = ["created_at", "updated_at", "created_by", "updated_by"]
        for field in fields_to_remove:
            city_detail.pop(field, None)
        
        # Update menggunakan PUT
        endpoint_update = f"m_gen/{city_id}"
        print(f"[UPDATE] Set key3={zona_id} untuk CITY '{city_name}' (id={city_id})...")
        
        resp = api_put(endpoint_update, city_detail)
        code = getattr(resp, "status_code", 0)
        
        if 200 <= code < 300:
            print(f"[OK] CITY '{city_name}' berhasil direlasikan ke {zona_label}")
            success.append({
                "city": city_name, 
                "zone": zona_label, 
                "zona_id": zona_id,
                "status": "OK"
            })
        else:
            err_text = getattr(resp, "text", "")
            print(f"[FAIL] Gagal update {city_name}: HTTP {code} | {err_text}")
            failed.append({
                "city": city_name, 
                "zone": zona_label, 
                "error": err_text
            })
        
        sleep(0.3)  # Rate limiting
    
    print("------------------------------------------------------------")
    print(f"[SUMMARY] Total sukses: {len(success)} | Gagal: {len(failed)}")
    log_results(success, failed)
    print("=== MIGRASI RELASI CITY → WILAYAH SELESAI ===")