import pandas as pd
from utils.api_client import api_get, api_post
from utils.logger import log_results
from time import sleep
from datetime import datetime

def migrasi_pricelist_marketing_zona5(
    filepath,
    m_comp_id=4,
    m_subcomp_id=5,
    start_date="13/11/2025",
    end_date=None,
    start_row=None,
    end_row=None
):
    """
    Migrasi data Pricelist Marketing dari Excel ke database.
    SIMPLE VERSION - Fetch item per-request untuk akurasi 100%
    """
    print("="*70)
    print("=== MIGRASI PRICELIST MARKETING ===")
    print("="*70)
    
    # === STEP 1: Load Referensi Data ===
    print("\n[STEP 1] Mengambil referensi data...")
    
    print("  → Loading WILAYAH (ZONA)...")
    existing_zona = api_get("m_gen", params={
        "paginate": 200,
        "simplest": True,
        "scopes": "filterByGroup",
        "group": "WILAYAH",
        "where": "this.is_active=true"
    })
    print(f"     ✓ Wilayah: {len(existing_zona)} data")
    
    # Build zona lookup dengan normalisasi case-insensitive
    # Support format: "1", "2", "5a", "5A", "5 A", "5 a"
    zona_lookup = {}
    zona_name_lookup = {}  # Untuk debug: code → name
    
    for zona in existing_zona:
        value1 = zona.get('value1', '')  # "ZONA 1", "ZONA 5 A", etc
        zona_id = zona.get('id')
        
        if value1.startswith('ZONA '):
            # Extract code setelah "ZONA "
            code_part = value1.replace('ZONA ', '').strip()  # "1", "5 A", "5 B"
            
            # Normalisasi: remove space, lowercase
            normalized_code = code_part.replace(' ', '').lower()  # "1", "5a", "5b"
            
            # Store dengan berbagai variasi
            zona_lookup[code_part] = zona_id              # "5 A" → 9489
            zona_lookup[code_part.lower()] = zona_id      # "5 a" → 9489
            zona_lookup[normalized_code] = zona_id        # "5a" → 9489
            zona_lookup[normalized_code.upper()] = zona_id # "5A" → 9489
            
            # Store untuk debug
            zona_name_lookup[normalized_code] = value1
    
    print(f"     📋 Zona mapping (normalized): {dict(list(zona_lookup.items())[:10])}")
    if len(zona_lookup) > 10:
        print(f"        ... dan {len(zona_lookup) - 10} mapping lainnya")
    
    print("  → Loading EXISTING PRICELIST (untuk deteksi duplikasi)...")
    try:
        existing_pricelist = api_get("m_item_pricelist", params={
            "paginate": 50000,
            "simplest": True,
            "where": f"this.m_comp_id={m_comp_id} AND this.m_subcomp_id={m_subcomp_id} AND this.type='JUAL'"
        })
        print(f"     ✓ Existing Pricelist: {len(existing_pricelist)} data")
    except Exception as e:
        print(f"     ⚠️  Warning: Gagal load existing pricelist ({str(e)})")
        print(f"     → Duplicate detection disabled")
        existing_pricelist = []
    
    # Create lookup dict: {(m_item_id, wilayah_id): record}
    existing_lookup = {}
    for pl in existing_pricelist:
        key = (pl.get('m_item_id'), pl.get('wilayah_id'))
        existing_lookup[key] = pl
    
    print("\n" + "-"*70)
    
    # === STEP 2: Load Excel ===
    print("\n[STEP 2] Membaca file Excel...")
    df = pd.read_excel(filepath)
    
    if start_row and end_row:
        df = df.iloc[start_row - 1:end_row]
        print(f"  → Memproses baris {start_row} s/d {end_row}")
    
    print(f"  → Total baris: {len(df)}")
    print(f"  → Kolom: {list(df.columns)}")
    
    if len(df) > 0:
        sample_row = df.iloc[0]
        print(f"  → Sample Excel row:")
        print(f"     KODE_BARANG: {sample_row.get('KODE_BARANG')}")
        print(f"     ZONA: {sample_row.get('ZONA')}")
        print(f"     HET: {sample_row.get('HET')}")
    
    print("\n" + "-"*70)
    
    # === STEP 3: Proses Data ===
    print("\n[STEP 3] Memproses data untuk bulk insert...")
    
    items_to_insert = []
    success_log = []
    failed_log = []
    skipped_log = []
    missing_items = set()
    
    for idx, row in df.iterrows():
        row_num = idx + 2
        
        # Ambil data dari Excel
        kode_barang = str(row.get("KODE_BARANG") or "").strip()
        zona_code = str(row.get("ZONA") or "").strip()
        het_price = row.get("HET")
        
        # Validasi data
        if not kode_barang:
            failed_log.append({
                "row": row_num,
                "kode_barang": kode_barang,
                "zona": zona_code,
                "error": "KODE_BARANG kosong"
            })
            continue
        
        if not zona_code or pd.isna(zona_code):
            failed_log.append({
                "row": row_num,
                "kode_barang": kode_barang,
                "zona": zona_code,
                "error": "ZONA kosong"
            })
            continue
        
        if pd.isna(het_price):
            failed_log.append({
                "row": row_num,
                "kode_barang": kode_barang,
                "zona": zona_code,
                "error": "HET kosong"
            })
            continue
        
        # Convert price
        try:
            price = float(het_price)
        except (ValueError, TypeError):
            failed_log.append({
                "row": row_num,
                "kode_barang": kode_barang,
                "zona": zona_code,
                "error": f"HET tidak valid: {het_price}"
            })
            continue
        
        # === FETCH ITEM BY old_code (PER REQUEST) ===
        # Ini adalah kunci: fetch langsung by old_code, bukan dari list yang sudah di-load
        print(f"  [ROW {row_num}] Fetching item '{kode_barang}'...")
        
        try:
            items = api_get("m_item", params={
                "simplest": True,
                "where": f"this.old_code = '{kode_barang}'",
                "selectfield": "this.id, this.code, this.old_code, this.name"
            })
            
            if not items or len(items) == 0:
                missing_items.add(kode_barang)
                failed_log.append({
                    "row": row_num,
                    "kode_barang": kode_barang,
                    "zona": zona_code,
                    "error": f"Item '{kode_barang}' tidak ditemukan di m_item.old_code"
                })
                print(f"     ❌ FAIL - Item '{kode_barang}' tidak ditemukan")
                continue
            
            item = items[0]
            item_id = item.get('id')
            print(f"     ✓ Found: id={item_id}, code={item.get('code')}")
            
        except Exception as e:
            failed_log.append({
                "row": row_num,
                "kode_barang": kode_barang,
                "zona": zona_code,
                "error": f"Error fetching item: {str(e)}"
            })
            print(f"     ❌ ERROR - {str(e)}")
            continue
        
        # === MATCH ZONA ===
        # Normalisasi zona_code dari Excel: "5a" → match dengan "ZONA 5 A"
        zona_code_normalized = zona_code.replace(' ', '').lower()  # "5a", "5b", "1"
        zona_id = zona_lookup.get(zona_code_normalized)
        
        # Jika tidak ditemukan, coba dengan uppercase
        if not zona_id:
            zona_id = zona_lookup.get(zona_code_normalized.upper())
        
        # Jika tidak ditemukan, coba dengan original (untuk backward compatibility)
        if not zona_id:
            zona_id = zona_lookup.get(zona_code)
        
        if not zona_id:
            # Debug: tampilkan zona yang tersedia
            available_zones = list(set([k for k in zona_lookup.keys() if len(k) <= 5]))[:10]
            failed_log.append({
                "row": row_num,
                "kode_barang": kode_barang,
                "zona": zona_code,
                "error": f"Zona '{zona_code}' tidak ditemukan. Available: {available_zones}"
            })
            print(f"     ❌ FAIL - Zona '{zona_code}' tidak ditemukan")
            print(f"        (Available zones: {available_zones})")
            continue
        
        # Get zona label untuk display
        zona_label = zona_name_lookup.get(zona_code_normalized, f"ZONA {zona_code}")
        
        # === CHECK DUPLIKASI ===
        lookup_key = (item_id, zona_id)
        if lookup_key in existing_lookup:
            existing_record = existing_lookup[lookup_key]
            skipped_log.append({
                "row": row_num,
                "kode_barang": kode_barang,
                "zona": zona_label,
                "reason": "Sudah ada di database",
                "existing_id": existing_record.get('id'),
                "existing_price": existing_record.get('price')
            })
            print(f"     ⚠️  SKIP - {kode_barang} + {zona_label} sudah ada")
            continue
        
        # === BUILD ITEM OBJECT ===
        item_obj = {
            "m_item_id": item_id,
            "wilayah_id": zona_id,
            "price": price,
            "start_date": start_date,
            "end_date": end_date,
            "type": "JUAL",
            "is_active": 1,
            "m_comp_id": m_comp_id,
            "m_subcomp_id": m_subcomp_id
        }
        
        items_to_insert.append(item_obj)
        
        success_log.append({
            "row": row_num,
            "kode_barang": kode_barang,
            "zona": zona_label,
            "item_id": item_id,
            "zona_id": zona_id,
            "price": price
        })
        
        print(f"     ✓ OK - {kode_barang} → {zona_label} @ Rp {price:,.0f}")
        
        # Rate limiting
        sleep(0.1)
    
    print("\n" + "-"*70)
    
    # === SUMMARY MISSING ITEMS ===
    if missing_items:
        print(f"\n⚠️  PERHATIAN: {len(missing_items)} item TIDAK DITEMUKAN:")
        for i, item_code in enumerate(sorted(missing_items), 1):
            print(f"   {i}. {item_code}")
            if i >= 10:
                print(f"   ... dan {len(missing_items) - 10} item lainnya")
                break
        print()
    
    # === STEP 4: Bulk Insert ===
    print(f"\n[STEP 4] Bulk Insert ke Database...")
    print(f"  → Total items untuk diinsert: {len(items_to_insert)}")
    
    if len(items_to_insert) == 0:
        print("  ⚠️  Tidak ada data untuk diinsert!")
        print("\n" + "="*70)
        print("[SUMMARY]")
        print(f"  ✓ Sukses   : {len(success_log)}")
        print(f"  ❌ Gagal   : {len(failed_log)}")
        print(f"  ⚠️  Skipped : {len(skipped_log)}")
        print("="*70)
        log_results(success_log, failed_log, skipped_log)
        return
    
    # Prepare payload
    payload = {
        "m_comp_id": m_comp_id,
        "m_subcomp_id": m_subcomp_id,
        "is_active": 1,
        "items": items_to_insert
    }
    
    print(f"\n  → Mengirim request ke /operation/m_item_pricelist/bulk_insert...")
    print(f"     Payload summary:")
    print(f"     - m_comp_id: {m_comp_id}")
    print(f"     - m_subcomp_id: {m_subcomp_id}")
    print(f"     - items count: {len(items_to_insert)}")
    
    try:
        endpoint = "m_item_pricelist/bulk_insert"
        resp = api_post(endpoint, payload)
        
        code = getattr(resp, "status_code", 0)
        
        if 200 <= code < 300:
            resp_json = resp.json()
            print(f"\n  ✅ SUKSES!")
            print(f"     Response: {resp_json.get('message', 'OK')}")
            print(f"     Total inserted: {len(items_to_insert)} records")
            
            for log in success_log:
                log["status"] = "INSERTED"
                log["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        else:
            err_text = getattr(resp, "text", "")
            print(f"\n  ❌ GAGAL!")
            print(f"     HTTP {code}")
            print(f"     Error: {err_text}")
            
            for log in success_log:
                log["error"] = f"Bulk insert failed: HTTP {code}"
                failed_log.append(log)
            success_log.clear()
    
    except Exception as e:
        print(f"\n  ❌ EXCEPTION!")
        print(f"     Error: {str(e)}")
        
        for log in success_log:
            log["error"] = f"Exception: {str(e)}"
            failed_log.append(log)
        success_log.clear()
    
    print("\n" + "="*70)
    
    # === STEP 5: Summary ===
    print("\n[SUMMARY]")
    print(f"  ✓ Sukses (Inserted) : {len(success_log)}")
    print(f"  ❌ Gagal            : {len(failed_log)}")
    print(f"  ⚠️  Skipped         : {len(skipped_log)}")
    print("="*70)
    
    log_results(success_log, failed_log, skipped_log)
    
    print("\n✅ MIGRASI PRICELIST MARKETING SELESAI!")
    print("="*70)