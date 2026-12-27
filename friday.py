import json, os, re, subprocess, datetime, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
WEB = "127.0.0.1:8080"
APPS = {"youtube": "https://www.youtube.com", "whatsapp": "https://wa.me/",
        "maps": "https://maps.google.com", "spotify": "https://open.spotify.com"}
historial = []
ARCHIVO = os.path.expanduser("~/memoria.json")
try:
    with open(ARCHIVO, encoding="utf-8") as f:
        memoria = json.load(f)
except (OSError, ValueError):
    memoria = []

def guarda():
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(memoria, f, ensure_ascii=False)

def responde(texto):
    global historial
    t = texto.lower()
    if re.match(r"(olvida todo|borra tu memoria)", t):
        memoria.clear(); historial = []; guarda()
        return "He borrado todo lo que recordaba, señor."
    if re.search(r"(qué|que) (sabes|recuerdas) de m[ií]", t):
        return "Recuerdo esto: " + "; ".join(memoria) if memoria else "Aún no recuerdo nada, señor."
    m = re.match(r"(?:recuerda|apunta)(?: que)?\s+(.+)", texto, re.I)
    if m or re.match(r"(me llamo|me gusta|no me gusta|mi \w+ (es|favorit))", t):
        dato = m[1] if m else texto
        if dato not in memoria:
            memoria.append(dato); del memoria[:-30]; guarda()
        return "Anotado, señor."
    if "linterna" in t:
        estado = "off" if re.search(r"apag|quita|desactiv", t) else "on"
        subprocess.run(["termux-torch", estado], timeout=10)
        return "Linterna " + ("apagada" if estado == "off" else "encendida") + ", señor."
    if "batería" in t or "bateria" in t:
        d = json.loads(subprocess.check_output(["termux-battery-status"], timeout=10))
        return f"Le queda un {d['percentage']} por ciento de batería, señor."
    if re.search(r"qué hora|que hora", t):
        return f"Son las {datetime.datetime.now():%H:%M}, señor."
    m = re.match(r"(?:abre|abrir|ábreme)\s+(\w+)", t)
    if m and m[1] in APPS:
        subprocess.run(["termux-open-url", APPS[m[1]]], timeout=10)
        return f"Abriendo {m[1]}, señor."
    mensajes = historial + [{"role": "user", "content": texto}]
    sistema = {"role": "system", "content": "Eres F.R.I.D.A.Y., asistente formal. Tratas de usted y llamas señor al usuario. Respondes en español, en una o dos frases. Lo que el usuario te ha contado sobre sí mismo (habla él en primera persona): " + ("; ".join(memoria) or "nada todavía")}
    datos = json.dumps({"model": "gemma3:1b", "messages": [sistema] + mensajes, "stream": False}).encode()
    with urllib.request.urlopen("http://127.0.0.1:11434/api/chat", datos, timeout=180) as r:
        resp = json.load(r)["message"]["content"]
    historial = (mensajes + [{"role": "assistant", "content": resp}])[-8:]
    return resp

class H(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/index.html"):
            return self.send_error(404)
        super().do_GET()

    def do_POST(self):
        # Solo acepta peticiones de la propia app, no de otras webs
        if (self.path != "/chat" or self.headers.get("Host") != WEB
                or self.headers.get("Origin") != "http://" + WEB):
            return self.send_error(403)
        try:
            n = int(self.headers["Content-Length"])
            resp = responde(json.loads(self.rfile.read(n))["texto"])
        except Exception as e:
            resp = "No he podido hacerlo, señor. " + str(e)
        cuerpo = json.dumps({"resp": resp}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

print("F.R.I.D.A.Y. en http://" + WEB)
ThreadingHTTPServer(("127.0.0.1", 8080), H).serve_forever()
