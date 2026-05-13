"""
EA FC 26 - Buscador de jugadores extintos
Flask web app para Railway
"""

from flask import Flask, request, jsonify, render_template_string
import requests
import re
from bs4 import BeautifulSoup
from datetime import datetime

app = Flask(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Referer": "https://www.futbin.com/",
}

HEADERS_JSON = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Referer": "https://www.futbin.com/26/players",
    "X-Requested-With": "XMLHttpRequest",
}

HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>EA FC 26 — Buscador de Extintos</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #0a0a0f;
    color: #e0e0e0;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 40px 16px;
  }
  .logo { font-size: 13px; letter-spacing: 0.15em; color: #555; text-transform: uppercase; margin-bottom: 8px; }
  h1 { font-size: 28px; font-weight: 600; color: #fff; margin-bottom: 6px; }
  .sub { font-size: 14px; color: #666; margin-bottom: 36px; }
  .search-box {
    display: flex; gap: 10px; width: 100%; max-width: 560px; margin-bottom: 32px;
  }
  input {
    flex: 1; padding: 14px 18px; border-radius: 12px;
    border: 1px solid #222; background: #111; color: #fff;
    font-size: 15px; outline: none; transition: border 0.2s;
  }
  input:focus { border-color: #4a7fff; }
  input::placeholder { color: #444; }
  button {
    padding: 14px 24px; border-radius: 12px; border: none;
    background: #4a7fff; color: #fff; font-size: 15px;
    font-weight: 500; cursor: pointer; transition: background 0.2s;
    white-space: nowrap;
  }
  button:hover { background: #3a6fff; }
  button:disabled { background: #333; cursor: not-allowed; }

  .results { width: 100%; max-width: 720px; display: flex; flex-direction: column; gap: 12px; }

  .card {
    background: #111; border: 1px solid #1e1e1e;
    border-radius: 16px; padding: 18px 20px;
    display: flex; align-items: center; gap: 16px;
    transition: border 0.2s;
  }
  .card:hover { border-color: #2a2a2a; }
  .card.extinto { border-left: 4px solid #ff4444; }
  .card.disponible { border-left: 4px solid #00c851; }
  .card.desconocido { border-left: 4px solid #ffaa00; }

  .card-img {
    width: 64px; height: 64px; border-radius: 50%;
    object-fit: cover; background: #1a1a1a; flex-shrink: 0;
    border: 2px solid #222;
  }
  .card-img-placeholder {
    width: 64px; height: 64px; border-radius: 50%;
    background: #1a1a2e; flex-shrink: 0; display: flex;
    align-items: center; justify-content: center;
    font-size: 22px; border: 2px solid #222;
  }
  .card-info { flex: 1; min-width: 0; }
  .card-name { font-size: 17px; font-weight: 600; color: #fff; }
  .card-meta { font-size: 13px; color: #666; margin-top: 3px; }
  .card-right { text-align: right; flex-shrink: 0; }
  .badge {
    display: inline-block; padding: 5px 12px; border-radius: 20px;
    font-size: 12px; font-weight: 600; letter-spacing: 0.05em;
    text-transform: uppercase; margin-bottom: 6px;
  }
  .badge.extinto { background: rgba(255,68,68,0.15); color: #ff6666; }
  .badge.disponible { background: rgba(0,200,81,0.15); color: #00c851; }
  .badge.desconocido { background: rgba(255,170,0,0.15); color: #ffaa00; }
  .precio { font-size: 18px; font-weight: 700; color: #fff; }
  .precio.extinto { color: #ff6666; }
  .precio.disponible { color: #00c851; }
  .futbin-link {
    display: block; font-size: 12px; color: #4a7fff;
    text-decoration: none; margin-top: 4px;
  }
  .futbin-link:hover { text-decoration: underline; }

  .loading { color: #555; font-size: 14px; text-align: center; padding: 24px; }
  .error-msg { color: #ff6666; font-size: 14px; text-align: center; padding: 24px; }
  .empty { color: #555; font-size: 14px; text-align: center; padding: 24px; }

  .stats-bar {
    display: flex; gap: 24px; margin-bottom: 20px;
    font-size: 13px; color: #555;
  }
  .stats-bar span { color: #fff; font-weight: 600; }

  footer { margin-top: 48px; font-size: 12px; color: #333; }
</style>
</head>
<body>
  <div class="logo">EA FC 26</div>
  <h1>Buscador de Extintos</h1>
  <p class="sub">Ingresa un jugador y verifica si está disponible en el mercado de PC</p>

  <div class="search-box">
    <input type="text" id="input" placeholder="Ej: Mbappé, Vinícius, Haaland..." />
    <button id="btn" onclick="buscar()">Buscar</button>
  </div>

  <div class="results" id="results"></div>
  <footer>EA FC 26 Price Bot • Powered by FUTBIN</footer>

<script>
  document.getElementById('input').addEventListener('keydown', e => {
    if (e.key === 'Enter') buscar();
  });

  async function buscar() {
    const query = document.getElementById('input').value.trim();
    if (!query) return;
    const btn = document.getElementById('btn');
    const results = document.getElementById('results');

    btn.disabled = true;
    btn.textContent = 'Buscando...';
    results.innerHTML = '<div class="loading">🔍 Buscando en FUTBIN...</div>';

    try {
      const res = await fetch('/buscar?q=' + encodeURIComponent(query));
      const data = await res.json();

      if (data.error) {
        results.innerHTML = `<div class="error-msg">⚠️ ${data.error}</div>`;
        return;
      }
      if (!data.jugadores || data.jugadores.length === 0) {
        results.innerHTML = '<div class="empty">No se encontraron jugadores. Prueba con otro nombre.</div>';
        return;
      }

      const extintos  = data.jugadores.filter(j => j.estado === 'extinto').length;
      const disponibles = data.jugadores.filter(j => j.estado === 'disponible').length;

      let html = '';
      if (data.jugadores.length > 1) {
        html += `<div class="stats-bar">
          ${data.jugadores.length} resultados &nbsp;|&nbsp;
          🟢 Disponibles: <span>${disponibles}</span> &nbsp;|&nbsp;
          🔴 Extintos: <span>${extintos}</span>
        </div>`;
      }

      data.jugadores.forEach(j => {
        const imgHtml = j.imagen
          ? `<img class="card-img" src="${j.imagen}" onerror="this.style.display='none';this.nextElementSibling.style.display='flex';" /><div class="card-img-placeholder" style="display:none">⚽</div>`
          : `<div class="card-img-placeholder">⚽</div>`;

        const precioHtml = j.estado === 'extinto'
          ? `<div class="precio extinto">EXTINTO</div>`
          : j.precio_pc > 0
            ? `<div class="precio disponible">${formatearPrecio(j.precio_pc)} 🪙</div>`
            : `<div class="precio">—</div>`;

        html += `
        <div class="card ${j.estado}">
          ${imgHtml}
          <div class="card-info">
            <div class="card-name">${j.nombre}</div>
            <div class="card-meta">${j.ovr} OVR · ${j.posicion} · ${j.version}</div>
          </div>
          <div class="card-right">
            <div class="badge ${j.estado}">${j.estado === 'extinto' ? '💀 Extinto' : j.estado === 'disponible' ? '✅ Disponible' : '❓ Sin datos'}</div>
            ${precioHtml}
            <a class="futbin-link" href="${j.url}" target="_blank">Ver en FUTBIN ↗</a>
          </div>
        </div>`;
      });

      results.innerHTML = html;
    } catch (e) {
      results.innerHTML = '<div class="error-msg">Error conectando con el servidor.</div>';
    } finally {
      btn.disabled = false;
      btn.textContent = 'Buscar';
    }
  }

  function formatearPrecio(precio) {
    if (precio >= 1000000) return (precio / 1000000).toFixed(2) + 'M';
    if (precio >= 1000) return Math.round(precio / 1000) + 'K';
    return precio.toLocaleString();
  }
</script>
</body>
</html>
"""

def parsear_precio(texto):
    texto = texto.strip().upper()
    m = re.match(r"([\d.]+)\s*([MK]?)", texto)
    if not m:
        return 0
    try:
        num = float(m.group(1))
        sufijo = m.group(2)
        if sufijo == "M":
            return int(num * 1_000_000)
        if sufijo == "K":
            return int(num * 1_000)
        return int(num)
    except ValueError:
        return 0

def buscar_jugadores(query):
    """Busca jugadores en FUTBIN y devuelve lista con estado extinto/disponible."""
    # Usar headers de navegador real para evitar bloqueos desde Railway
    headers_busqueda = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
        "Referer": "https://www.futbin.com/26/players",
        "Origin": "https://www.futbin.com",
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
    }

    url = f"https://www.futbin.com/search?term={requests.utils.quote(query)}"
    try:
        session = requests.Session()
        # Primero visitar la home para obtener cookies
        session.get("https://www.futbin.com/26/players", headers=HEADERS, timeout=10)

        resp = session.get(url, headers=headers_busqueda, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        resultados = data if isinstance(data, list) else []

        jugadores = []
        for j in resultados[:8]:
            player_id = j.get("id", "")
            nombre    = j.get("name", j.get("full_name", "Desconocido"))
            url_name  = j.get("url_name", nombre.lower().replace(" ", "-"))
            version   = j.get("version", j.get("rare_type_name", "Normal"))
            ovr       = str(j.get("rating", "?"))
            posicion  = j.get("position", "?")
            imagen    = f"https://cdn.futbin.com/content/fc26/img/players/{player_id}.png"
            url_fut   = f"https://www.futbin.com/26/player/{player_id}/{url_name}"

            # Precio y estado usando la misma sesión con cookies
            precio_pc, estado = obtener_precio_y_estado(player_id, url_name, session)

            jugadores.append({
                "nombre":    nombre,
                "ovr":       ovr,
                "posicion":  posicion,
                "version":   version,
                "imagen":    imagen,
                "url":       url_fut,
                "precio_pc": precio_pc,
                "estado":    estado,
            })

        return jugadores

    except Exception as e:
        return []

def obtener_precio_y_estado(player_id, url_name, session=None):
    """
    Obtiene el precio PC y determina si el jugador está extinto o disponible.
    Extinto = sin listados en el mercado (precio N/A o 0).
    """
    url = f"https://www.futbin.com/26/player/{player_id}/{url_name}"
    try:
        getter = session or requests
        resp = getter.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Buscar precio PC — FUTBIN lo muestra con id o clase específica
        selectores = [
            "#PC-lowest-price",
            ".pc-lowest-price",
            "[data-platform='PC'] .price-holder",
            ".players-price[data-platform='PC']",
        ]
        for sel in selectores:
            elem = soup.select_one(sel)
            if elem:
                texto = elem.get_text(strip=True)
                if "n/a" in texto.lower() or texto in ["", "-", "0"]:
                    return 0, "extinto"
                precio = parsear_precio(texto)
                if precio > 0:
                    return precio, "disponible"

        # Fallback: buscar cualquier elemento que contenga precio PC
        precio_elem = soup.find(string=re.compile(r"PC", re.IGNORECASE))
        if precio_elem:
            parent = precio_elem.parent
            if parent:
                texto = parent.get_text(strip=True)
                if "n/a" in texto.lower():
                    return 0, "extinto"

        return 0, "desconocido"

    except Exception:
        return 0, "desconocido"


@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/buscar")
def buscar():
    query = request.args.get("q", "").strip()
    if not query or len(query) < 2:
        return jsonify({"error": "Escribe al menos 2 caracteres"})

    jugadores = buscar_jugadores(query)
    if not jugadores:
        return jsonify({"jugadores": []})

    return jsonify({"jugadores": jugadores})

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)