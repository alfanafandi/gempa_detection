import socket
import time
import requests
import json

SERVER_IP = "172.18.13.136"
SERVER_PORT = 5005

AUTO_URL = "https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json"
TERKINI_URL = "https://data.bmkg.go.id/DataMKG/TEWS/gempaterkini.json"

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def get_auto_gempa():
    """Ambil 1 gempa terbaru (autogempa.json)"""
    try:
        res = requests.get(AUTO_URL, timeout=10)
        data = res.json()
        info = data.get("Infogempa", {}).get("gempa", {})
        hasil = {
            "tipe": "auto",
            "waktu": info.get("Tanggal"),
            "jam": info.get("Jam"),
            "lintang": info.get("Lintang"),
            "bujur": info.get("Bujur"),
            "magnitude": info.get("Magnitude"),
            "kedalaman": info.get("Kedalaman"),
            "wilayah": info.get("Wilayah"),
            "dirasakan": info.get("Dirasakan"),
        }
        return hasil
    except Exception as e:
        print("Gagal ambil data autogempa:", e)
        return None


def get_terkini_gempa():
    """Ambil beberapa gempa terakhir (gempaterkini.json)"""
    try:
        res = requests.get(TERKINI_URL, timeout=10)
        data = res.json()
        gempa_list = data.get("Infogempa", {}).get("gempa", [])
        hasil = []
        for g in gempa_list[:3]:  # ambil 3 gempa terbaru saja
            hasil.append({
                "tipe": "terkini",
                "waktu": g.get("Tanggal"),
                "jam": g.get("Jam"),
                "lintang": g.get("Lintang"),
                "bujur": g.get("Bujur"),
                "magnitude": g.get("Magnitude"),
                "kedalaman": g.get("Kedalaman"),
                "wilayah": g.get("Wilayah"),
                "dirasakan": g.get("Dirasakan"),
            })
        return hasil
    except Exception as e:
        print("Gagal ambil data gempaterkini:", e)
        return []


if __name__ == "__main__":
    print("[Client] Mulai kirim data BMKG ke server UDP...")
    while True:
        # --- ambil dan kirim autogempa ---
        auto = get_auto_gempa()
        if auto:
            sock.sendto(json.dumps(auto).encode("utf-8"), (SERVER_IP, SERVER_PORT))
            print("[Client] AUTO dikirim:", auto)

        # --- ambil dan kirim beberapa gempa terkini ---
        terkini = get_terkini_gempa()
        for g in terkini:
            sock.sendto(json.dumps(g).encode("utf-8"), (SERVER_IP, SERVER_PORT))
            print("[Client] TERKINI dikirim:", g)

        print("Tunggu 15 detik untuk update berikutnya...\n")
        time.sleep(15)
