import cv2
from ultralytics import YOLO
import pytesseract
import json
import os

# Tentukan path Tesseract (Windows)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Load YOLO model
model = YOLO(r"D:\Web Invoice\backend\best.pt")

# Load gambar
def run_yolo_ocr(image_path):
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # CLAHE processing
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    image = clahe.apply(gray)

    # YOLO detect
    results = model(image_path)

    raw_output = {}

    for result in results:
        boxes = result.boxes.xyxy.cpu().numpy()
        class_ids = result.boxes.cls.cpu().numpy()
        class_names = [model.names[int(cls)] for cls in class_ids]
        
        for i, box in enumerate(boxes):
            x1, y1, x2, y2 = map(int, box)
            cropped = image[y1:y2, x1:x2]
            
            # OCR
            text = pytesseract.image_to_string(cropped, lang='eng').strip()

            lines = [line.strip() for line in text.split('\n') if line.strip() != ""]
            words_per_line = [line.split() for line in lines]

            raw_output[class_names[i]] = words_per_line


    # ==========================
    # 🔥 CLEAN & CONVERT TO JSON
    # ==========================

    final_output = {}
    REMOVE_PREFIX = {
        "SHIP TO": ["Ship", "To", "To:", "SHIP TO"],
        "NO. BATCH": ["NO", "NO.", "BATCH", "NO. BATCH"],
        "NAMA BARANG": ["NAMA", "BARANG", "NAMA BARANG"],
        "TOTAL": ["TOTAL"],
        "HARGA": ["HARGA"],
        "CARA BAYAR": ["CARA BAYAR", "C", "C.", "C. BAYAR"],
        "KEPADA": ["KEPADA"],
        "NPWP 2": ["NPWP"],
        "IJIN PBF": ["IJIN PBF NO", "JIN", "No", "PBF", "IJIN"],
    }
    for key, value in raw_output.items():
        if not value:
            continue

        joined = [' '.join(v) for v in value]
        cleaned = ' | '.join(joined)

        cleaned = (
            cleaned.replace('$', '')
                .replace('*', '')
                .replace('“', '')
                .replace('i00', '100')
                .replace('SRP', 'SEP')
                .strip()
        )
        # ===== Remove prefix field names from OCR result =====
        if key in REMOVE_PREFIX:
            for bad_word in REMOVE_PREFIX[key]:
                # Hapus hanya di awal (prefix)
                cleaned = cleaned.lstrip()
                if cleaned.upper().startswith(bad_word.upper()):
                    cleaned = cleaned[len(bad_word):].lstrip(" :-")

        # Convert fields yang butuh list
        if key in ["NAMA BARANG", "NO. BATCH", "TOTAL", "K. PROD", "UNIT", "HARGA"]:
            items = [item.strip() for item in cleaned.split('|') if item.strip()]
            final_output[key] = items  
        else:
            final_output[key] = cleaned


    # ============
    # PRINT JSON
    # ============

    return(final_output)
