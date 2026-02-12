from utils.api_client import api_get

def check_m_item_structure():
    """
    Cek struktur dan sample data tabel m_item
    """
    print("="*70)
    print("CHECKING m_item TABLE STRUCTURE")
    print("="*70)
    
    print("\n[TEST 1] Fetch dengan minimal fields...")
    try:
        items = api_get("m_item", params={
            "paginate": 5,
            "simplest": True,
            "selectfield": "this.id, this.code, this.old_code, this.name"
        })
        
        if len(items) > 0:
            print(f"✅ SUCCESS - Got {len(items)} items")
            
            sample = items[0]
            print(f"\n📋 Sample item (first record):")
            print(f"   Keys available: {list(sample.keys())}")
            print(f"\n   Data:")
            for key, value in sample.items():
                print(f"      {key}: {value}")
        else:
            print("⚠️  No items returned")
            
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
    
    print("\n" + "="*70)
    print("\n[TEST 2] Check old_code population...")
    try:
        items = api_get("m_item", params={
            "paginate": 100,
            "simplest": True,
            "where": "this.old_code IS NOT NULL",
            "selectfield": "this.id, this.code, this.old_code"
        })
        
        print(f"✅ Items with old_code: {len(items)}")
        
        if len(items) > 0:
            print(f"\n📋 Sample items with old_code:")
            for item in items[:5]:
                print(f"   • id={item.get('id')}, old_code='{item.get('old_code')}', code='{item.get('code')[:30]}...'")
        else:
            print("⚠️  WARNING: No items have old_code!")
            
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
    
    print("\n" + "="*70)
    print("\n[TEST 3] Search specific old_code...")
    test_codes = ['561.B000001', '561.B000002', '561.P000007']
    
    for test_code in test_codes:
        try:
            items = api_get("m_item", params={
                "simplest": True,
                "where": f"this.old_code = '{test_code}'",
                "selectfield": "this.id, this.code, this.old_code, this.name"
            })
            
            if len(items) > 0:
                item = items[0]
                print(f"✅ Found '{test_code}':")
                print(f"   → id: {item.get('id')}")
                print(f"   → code: {item.get('code')}")
                print(f"   → name: {item.get('name')}")
            else:
                print(f"❌ NOT FOUND: '{test_code}'")
                
        except Exception as e:
            print(f"❌ ERROR searching '{test_code}': {str(e)}")
    
    print("\n" + "="*70)


def check_erplama_het():
    """
    Cek apakah ada table erplama_het di API
    """
    print("\n")
    print("="*70)
    print("CHECKING erplama_het TABLE")
    print("="*70)
    
    print("\n[TEST] Fetch erplama_het...")
    try:
        data = api_get("erplama_het", params={
            "paginate": 5,
            "simplest": True
        })
        
        if len(data) > 0:
            print(f"✅ SUCCESS - Got {len(data)} records")
            
            sample = data[0]
            print(f"\n📋 Sample record:")
            print(f"   Keys available: {list(sample.keys())}")
            print(f"\n   Data:")
            for key, value in sample.items():
                print(f"      {key}: {value}")
        else:
            print("⚠️  No data returned")
            
    except Exception as e:
        print(f"❌ ERROR: Table might not be accessible via API")
        print(f"   Error: {str(e)}")
    
    print("\n" + "="*70)


def check_join_query():
    """
    Test apakah bisa join m_item dengan filter old_code
    """
    print("\n")
    print("="*70)
    print("CHECKING JOIN CAPABILITY")
    print("="*70)
    
    print("\n[TEST] Join m_item dengan m_item_pricelist...")
    try:
        data = api_get("m_item_pricelist", params={
            "paginate": 5,
            "simplest": False,
            "join": True,
            "transform": True
        })
        
        if len(data) > 0:
            print(f"✅ SUCCESS - Got {len(data)} records with join")
            
            sample = data[0]
            print(f"\n📋 Sample joined record:")
            print(f"   Keys available: {list(sample.keys())}")
            
            # Check for joined fields
            joined_fields = [k for k in sample.keys() if '.' in k]
            if joined_fields:
                print(f"\n   Joined fields detected:")
                for field in joined_fields[:10]:
                    print(f"      {field}: {sample.get(field)}")
        else:
            print("⚠️  No data returned")
            
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
    
    print("\n" + "="*70)


def full_diagnostic():
    """
    Run all diagnostic checks
    """
    print("\n")
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║            DATABASE STRUCTURE DIAGNOSTIC TOOL                    ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print("\n")
    
    check_m_item_structure()
    check_erplama_het()
    check_join_query()
    
    print("\n")
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║                    DIAGNOSTIC COMPLETED                          ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print("\n")
    
    print("📝 NEXT STEPS:")
    print("   1. Jika old_code terisi → Script siap digunakan")
    print("   2. Jika old_code NULL → Perlu update dari erplama_het dulu")
    print("   3. Jika item tidak ditemukan → Perlu import item dari ERP lama")
    print("\n")


if __name__ == "__main__":
    full_diagnostic()