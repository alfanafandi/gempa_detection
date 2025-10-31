import threading
import socket
import json
from datetime import datetime
from flask import Flask, jsonify, render_template_string
import folium

# Konfigurasi
HOST = "0.0.0.0"
PORT = 5005

# Data global
latest_auto = None
latest_data = []

app = Flask(__name__)

def now_str():
    return datetime.now().strftime("%d %b %Y %H:%M:%S WIB")


# ===============================
# ROUTE UTAMA (HTML DASHBOARD)
# ===============================
@app.route("/")
def index():
    # --- buat peta ---
    m = folium.Map(
        location=[-2.5, 118],
        zoom_start=5,
        tiles="OpenStreetMap",
        attr='Map data © OpenStreetMap contributors'
    )

    # Tambahkan marker auto
    if latest_auto:
        quake = json.loads(latest_auto["data"])
        lat_str = quake.get("lintang", "0").replace(" LS", "").replace(" LU", "")
        lon_str = quake.get("bujur", "0").replace(" BT", "").replace(" BB", "")
        lat = float(lat_str)
        if "LS" in quake.get("lintang", ""):
            lat = -lat
        lon = float(lon_str)
        if "BB" in quake.get("bujur", ""):
            lon = -lon
        folium.Marker(
            [lat, lon],
            popup=f"<b>AUTO GEMPA</b><br>{quake.get('wilayah')}<br>{quake.get('magnitude')} M",
            icon=folium.Icon(color="red")
        ).add_to(m)

    # Tambahkan marker histori terkini
    for item in latest_data[-10:]:
        quake = json.loads(item["data"])
        lat_str = quake.get("lintang", "0").replace(" LS", "").replace(" LU", "")
        lon_str = quake.get("bujur", "0").replace(" BT", "").replace(" BB", "")
        lat = float(lat_str)
        if "LS" in quake.get("lintang", ""):
            lat = -lat
        lon = float(lon_str)
        if "BB" in quake.get("bujur", ""):
            lon = -lon
        folium.Marker(
            [lat, lon],
            popup=f"<b>TERKINI</b><br>{quake.get('wilayah')}<br>{quake.get('magnitude')} M",
            icon=folium.Icon(color="blue")
        ).add_to(m)

    map_html = m.get_root().render()

    html = f"""
    <html>
    <head>
      <meta http-equiv="refresh" content="15">
      <title>Monitoring Gempa BMKG</title>
      <style>
        body {{
          font-family: Arial, sans-serif;
          margin: 0;
          background: #f4f6f8;
        }}
        .navbar {{
          background-color: #006994;
          color: white;
          padding: 16px;
          font-size: 20px;
          font-weight: bold;
          text-align: center;
          letter-spacing: 0.5px;
          box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        }}
        .content {{
          margin: 20px;
        }}
        .container {{
          display: flex;
          gap: 20px;
          margin-bottom: 20px;
        }}
        .map {{
          width: 65%;
          height: 480px;
          border: 2px solid #ddd;
          border-radius: 8px;
          overflow: hidden;
        }}
        .auto {{
          width: 35%;
          padding: 12px;
          border: 2px solid #ddd;
          border-radius: 8px;
          background: #ffffff;
        }}
        table {{
          border-collapse: collapse;
          width: 100%;
          background: white;
          border-radius: 8px;
          overflow: hidden;
        }}
        th, td {{
          border: 1px solid #ccc;
          padding: 6px 8px;
          text-align: left;
        }}
        th {{
          background: #eeeeee;
        }}
        .auto-box {{
          background: #fff8e1;
          padding: 10px;
          border-radius: 8px;
        }}
      </style>
    </head>
    <body>
      <div class="navbar">
        🌍 BMKG | Sistem Monitoring Gempa Real-Time (UDP + Flask)
      </div>

      <div class="content">
        <div class="container">
          <div class="map">{map_html}</div>
          <div class="auto" id="auto-section">
            <h3>Gempa Otomatis (AUTO) <br> Interval update: setiap 10 detik</h3>
            <div class="auto-box" id="auto-data">Menunggu data...</div>
          </div>
        </div>

        <h3>🕓 Riwayat Gempa (Terkini)</h3>
        <table>
          <thead>
            <tr><th>No</th><th>Tipe</th><th>Waktu</th><th>Jam</th><th>Magnitude</th><th>Wilayah</th><th>Update</th></tr>
          </thead>
          <tbody id="tbody"></tbody>
        </table>
      </div>

      <script>
        async function loadData() {{
          const res = await fetch('/api/data');
          const arr = await res.json();
          const tbody = document.getElementById('tbody');
          const autoDiv = document.getElementById('auto-data');
          tbody.innerHTML = '';
          autoDiv.innerHTML = '';

          let index = 1;
          arr.forEach(item => {{
            const data = JSON.parse(item.data);
            const tipe = data.tipe || "terkini";
            const update = item.updated_at || "-";

            if (tipe === "auto") {{
              autoDiv.innerHTML = `
                <b>Waktu:</b> ${{data.waktu}} ${{data.jam}}<br>
                <b>Magnitudo:</b> ${{data.magnitude}}<br>
                <b>Wilayah:</b> ${{data.wilayah}}<br>
                <b>Dirasakan:</b> ${{data.dirasakan}}<br>
                <b>Update terakhir:</b> ${{update}}<br>`;
            }} else {{
              const row = `
                <tr>
                  <td>${{index++}}</td>
                  <td>${{tipe}}</td>
                  <td>${{data.waktu}}</td>
                  <td>${{data.jam}}</td>
                  <td>${{data.magnitude}}</td>
                  <td>${{data.wilayah}}</td>
                  <td>${{update}}</td>
                </tr>`;
              tbody.insertAdjacentHTML('beforeend', row);
            }}
          }});
        }}
        loadData();
        setInterval(loadData, 5000);
      </script>
    </body>
    </html>
    """
    return render_template_string(html)


# ===============================
# API untuk data JSON
# ===============================
@app.route("/api/data")
def get_data():
    combined = []
    if latest_auto:
        combined.append(latest_auto)
    combined.extend(reversed(latest_data[-20:]))  
    return jsonify(combined)


# ===============================
# UDP SERVER
# ===============================
def udp_server():
    global latest_auto, latest_data
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))
    print(f"[UDP] Listening on {HOST}:{PORT}")

    while True:
        try:
            data, addr = sock.recvfrom(65536)
            msg = data.decode("utf-8", errors="ignore")
            quake = json.loads(msg)
            tipe = quake.get("tipe", "terkini")

            if tipe == "auto":
                latest_auto = {"from": str(addr), "data": msg, "updated_at": now_str()}
                print(f"[UDP] AUTO updated at {latest_auto['updated_at']}")
            else:
                entry = {"from": str(addr), "data": msg, "updated_at": now_str()}
                latest_data.append(entry)
                if len(latest_data) > 20:
                    latest_data.pop(0)
                print(f"[UDP] TERKINI diterima: {quake.get('wilayah')}")
        except Exception as e:
            print("[UDP] Error:", e)


if __name__ == "__main__":
    t = threading.Thread(target=udp_server, daemon=True)
    t.start()
    print("[Flask] Running on http://127.0.0.1:8080")
    app.run(host="0.0.0.0", port=8080, debug=False, use_reloader=False)
