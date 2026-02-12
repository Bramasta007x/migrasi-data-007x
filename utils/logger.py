import pandas as pd
from datetime import datetime
import os

LOG_DIR = "data"

def log_results(success, failed, skipped=None):
    """
    Simpan hasil migrasi ke file CSV.
    - success: list of dict hasil sukses
    - failed: list of dict hasil gagal
    - skipped: list of dict data yang dilewati (opsional)
    """
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(LOG_DIR, exist_ok=True)

    success_file = os.path.join(LOG_DIR, f"success_log_{ts}.csv")
    failed_file = os.path.join(LOG_DIR, f"failed_log_{ts}.csv")
    skipped_file = os.path.join(LOG_DIR, f"skipped_log_{ts}.csv")

    # pastikan list tidak kosong sebelum disimpan
    if success:
        pd.DataFrame(success).to_csv(success_file, index=False)
    else:
        pd.DataFrame([{"info": "tidak ada data sukses"}]).to_csv(success_file, index=False)

    if failed:
        pd.DataFrame(failed).to_csv(failed_file, index=False)
    else:
        pd.DataFrame([{"info": "tidak ada data gagal"}]).to_csv(failed_file, index=False)

    if skipped is not None:
        if skipped:
            pd.DataFrame(skipped).to_csv(skipped_file, index=False)
        else:
            pd.DataFrame([{"info": "tidak ada data skipped"}]).to_csv(skipped_file, index=False)
        print(f"[LOG] Disimpan ke {success_file}, {failed_file}, dan {skipped_file}")
    else:
        print(f"[LOG] Disimpan ke {success_file} dan {failed_file}")
