from services.migrasi_pricelist_markting_zona5 import migrasi_pricelist_marketing_zona5

# File Excel
EXCEL_FILE = "data/query_HET-2.xlsx"

# Business Unit & SBU
M_COMP_ID = 4        # TRADING
M_SUBCOMP_ID = 5     # DIM

# Tanggal Berlaku
START_DATE = "13/11/2025"  # Format: DD/MM/YYYY
END_DATE = None            # None = tidak ada end date

# Range Baris 
START_ROW = 3000  # None 
END_ROW = 3140   # None 

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("\n")
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║         MIGRASI PRICELIST MARKETING - TEMPRINA ERP              ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print("\n")
    
    print("📋 KONFIGURASI:")
    print(f"   → File           : {EXCEL_FILE}")
    print(f"   → Business Unit  : {M_COMP_ID}")
    print(f"   → SBU            : {M_SUBCOMP_ID}")
    print(f"   → Start Date     : {START_DATE}")
    print(f"   → End Date       : {END_DATE or 'Tidak ada'}")
    
    if START_ROW and END_ROW:
        print(f"   → Row Range      : {START_ROW} - {END_ROW}")
    else:
        print(f"   → Row Range      : Semua baris (PRODUCTION MODE)")
    
    print("\n")
    
    # Confirmation
    confirm = input("⚠️  Lanjutkan migrasi? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("\n❌ Migrasi dibatalkan.")
        exit(0)
    
    print("\n🚀 Memulai migrasi...\n")
    
    # Run migration
    try:
        migrasi_pricelist_marketing_zona5(
            filepath=EXCEL_FILE,
            m_comp_id=M_COMP_ID,
            m_subcomp_id=M_SUBCOMP_ID,
            start_date=START_DATE,
            end_date=END_DATE,
            start_row=START_ROW,
            end_row=END_ROW
        )
        
        print("\n")
        print("╔══════════════════════════════════════════════════════════════════╗")
        print("║                    ✅ MIGRASI SELESAI!                           ║")
        print("╚══════════════════════════════════════════════════════════════════╝")
        print("\n")
        
    except Exception as e:
        print("\n")
        print("╔══════════════════════════════════════════════════════════════════╗")
        print("║                    ❌ MIGRASI GAGAL!                             ║")
        print("╚══════════════════════════════════════════════════════════════════╝")
        print(f"\n❌ Error: {str(e)}")
        print("\n")
        import traceback
        traceback.print_exc()