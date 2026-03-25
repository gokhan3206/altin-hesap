from flask import Flask, jsonify
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import os
import re

app = Flask(__name__, static_folder="static", static_url_path="/static")

URL = "https://www.altinkaynak.com/canli-kurlar/altin"

def tr_to_float(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))

def get_prices():
    chrome_options = webdriver.ChromeOptions()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1400,1200")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options
    )

    try:
        driver.get(URL)
        wait = WebDriverWait(driver, 30)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        wait.until(lambda d: "22 Ayar Gram" in d.find_element(By.TAG_NAME, "body").text)

        body_text = driver.find_element(By.TAG_NAME, "body").text

        gram_match = re.search(r"22 Ayar Gram\s+([\d\.,]+)\s+([\d\.,]+)", body_text)
        hurda_match = re.search(r"22 Ayar Hurda\s+([\d\.,]+)\s+([\d\.,]+)", body_text)

        if not gram_match:
            raise ValueError("22 Ayar Gram için fiyat bulunamadı.")
        if not hurda_match:
            raise ValueError("22 Ayar Hurda için fiyat bulunamadı.")

        gram_alis, gram_satis = gram_match.groups()
        hurda_alis, hurda_satis = hurda_match.groups()

        x = tr_to_float(gram_satis)   # 22 Ayar Gram satış
        y = tr_to_float(hurda_alis)   # 22 Ayar Hurda alış

        return {
            "x": x,
            "y": y,
            "kaynak": URL
        }
    finally:
        driver.quit()

@app.route("/api/fiyat")
def api_fiyat():
    try:
        data = get_prices()
        sonuc = ((data["x"] * 1.085) - data["y"]) * 100 / data["y"]

        return jsonify({
            "ok": True,
            "x": data["x"],
            "y": data["y"],
            "sonuc": round(sonuc, 2),
            "kaynak": data["kaynak"]
        })
    except Exception as e:
        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500

@app.route("/")
def home():
    return app.send_static_file("index.html")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)