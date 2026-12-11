from dotenv import load_dotenv
import os

load_dotenv()

# ==========================================
# 설정
# ==========================================

JSON_PATH = "buy_car_project/data/newcar-models.json"

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT", 3306)),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME"),
    "charset": "utf8mb4",
}

# specs JSON에 존재하는 키 전체
SPEC_COLUMNS = [
    "lengthMm",
    "widthMm",
    "heightMm",
    "wheelbaseMm",
    "weightKg",
    "engineCc",
    "fuelEff",
    "seats",
    "basis",
    "modelYear",
    "marketName",
]