import os
import numpy as np
import pandas as pd
from flask import Flask, render_template, request, redirect
from werkzeug.utils import secure_filename
import tensorflow as tf
from tensorflow.keras.preprocessing import image

app = Flask(__name__)

# --- CONFIGURATION ---
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# --- LANGKAH 1: Load Model AI ---
MODEL_PATH = "model_tomat.h5"

FILE_ID = "1dr6vAl07HfC-0kJ6r2o3-sBPcwShoH8S"

if not os.path.exists(MODEL_PATH):
    print("Mengunduh model AI...")
    gdown.download(
        f"https://drive.google.com/uc?id={FILE_ID}",
        MODEL_PATH,
        quiet=False
    )

model = tf.keras.models.load_model(MODEL_PATH, compile=False)
print("Model AI berhasil dimuat.")

# --- LANGKAH 2: Baca Excel ---
EXCEL_PATH = "dataset_obat_penyakit_tomat.xlsx"
if os.path.exists(EXCEL_PATH):
    obat_df = pd.read_excel(EXCEL_PATH)
    # Menghapus spasi berlebih pada nama kolom agar pencarian presisi
    obat_df.columns = obat_df.columns.str.strip()
else:
    obat_df = None
    print(f"⚠️ PERINGATAN: File {EXCEL_PATH} tidak ditemukan!")

# --- LANGKAH 3: Nama Kelas ---
class_names = [
    'Bacterial_spot',
    'Early_blight',
    'healthy',
    'Late_blight',
    'Leaf_Mold',
    'powdery_mildew',
    'Septoria_leaf_spot',
    'Spider_mites Two-spotted_spider_mite',
    'Target_Spot',
    'Tomato_mosaic_virus',
    'Tomato_Yellow_Leaf_Curl_Virus'
]

# --- LANGKAH 4: Mapping Bahasa Indonesia ---
mapping = {
    "Bacterial_spot": "Bercak Bakteri",
    "Early_blight": "Busuk Daun Awal",
    "healthy": "Daun Tomat Sehat",
    "Late_blight": "Busuk Daun Akhir",
    "Leaf_Mold": "Jamur Daun",
    "powdery_mildew": "Embun Tepung",
    "Septoria_leaf_spot": "Bercak Daun Septoria",
    "Spider_mites Two-spotted_spider_mite": "Tungau Laba-laba",
    "Target_Spot": "Bercak Target",
    "Tomato_mosaic_virus": "Virus Mosaik Tomat",
    "Tomato_Yellow_Leaf_Curl_Virus": "Virus Keriting Daun Kuning Tomat"
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- LANGKAH 5: Route Utama & Proses POST ---
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if 'file' not in request.files:
            return redirect(request.url)
        
        file = request.files["file"]
        if file.filename == '':
            return redirect(request.url)
            
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(path)

            if model is None:
                return "Model AI tidak ditemukan di server.", 500

            # --- LANGKAH 6: AI Prediksi ---
            img = image.load_img(path, target_size=(224, 224))
            img_array = image.img_to_array(img)
            img_array = np.expand_dims(img_array, axis=0)
            img_array = img_array / 255.0
            pred = model.predict(img_array)

            # --- LANGKAH 7: Confidence ---
            confidence = np.max(pred) * 100

            # --- LANGKAH 8: Nama Penyakit ---
            prediksi = np.argmax(pred)
            hasil_dataset = class_names[prediksi]
            hasil = mapping[hasil_dataset]

            # --- LANGKAH 9 & 10: Cari Obat di Excel (Disesuaikan dengan kolom tunggal) ---
            rekomendasi = "-"
            cara = "-"
            
            if obat_df is not None:
                try:
                    # Pencarian baris yang cocok berdasarkan nama penyakit hasil mapping
                    hasil_obat = obat_df[obat_df["Penyakit"].astype(str).str.strip().str.lower() == hasil.strip().lower()]
                    
                    if not hasil_obat.empty:
                        # Mengambil data dari satu kolom tunggal "Obat / Penanganan"
                        data_excel = hasil_obat.iloc[0]["Obat / Penanganan"]
                        rekomendasi = data_excel
                        cara = data_excel
                    else:
                        rekomendasi = "Data obat tidak ditemukan di Excel."
                        cara = "Data penanganan tidak ditemukan."
                except Exception as e:
                    print("ERROR EXCEL :", e)
                    rekomendasi = "Gagal membaca file Excel database."
                    cara = "-"
            
            # Kondisi khusus jika daun sehat
            if hasil_dataset == "healthy":
                rekomendasi = "Tidak membutuhkan obat kimia."
                cara = "Pertahankan kelembapan tanah dan lakukan perawatan rutin."

            # --- LANGKAH 11: Kirim ke HTML ---
            return render_template(
                "result.html",
                gambar=filename,
                penyakit=hasil,
                confidence=round(confidence, 2),
                obat=rekomendasi,
                cara=cara
            )
            
    return render_template("index.html")

import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)