## Instruksi instalasi menuju streamlit (Harus melewati pengunduhan terlebih dahulu sesuai langkah langkah di data/README.md)
1. > git clone https://github.com/fatimatus101/tugas2-abd-2026.git
   > cd tugas2-abd-2026
2. > python -m venv .venv
   > .\.venv\Scripts\Activate.ps1
   > Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass # jika terjadi masalah
3. > python -m pip install --upgrade pip
   > pip install -r requirements.txt
4. > Pengunduhan hingga pembersihan dataset terlebih dahulu sesuai langkah langkah di data/README.md
5. > $env:DATA_SOURCE="huggingface"		
   > $env:HF_PARQUET_PATH="hf://datasets/FarrelElian/trips_2025q1/trips_2025q1.parquet"
6. > streamlit run app.py
