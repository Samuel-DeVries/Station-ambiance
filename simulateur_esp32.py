#!/usr/bin/env python3
# =====================================================================
#  simulateur_esp32.py  -  Tester le tableau de bord SANS la carte
#  420-5A3-UC  Application pour objets connectes
# ---------------------------------------------------------------------
#  S'execute sur VOTRE ORDINATEUR (Python 3 normal, pas MicroPython).
#  Il imite l'API de l'ESP32 : memes chemins, meme JSON. Les mesures
#  sont inventees (elles varient un peu a chaque lecture).
#
#    python3 simulateur_esp32.py            -> http://localhost:8000/
#    python3 simulateur_esp32.py --port 8080
#    python3 simulateur_esp32.py --fixe     -> mesures constantes
#    python3 simulateur_esp32.py --panne    -> l'API ne repond plus
#
#  Quand la page marche ici, il ne reste qu'a la copier sur la carte.
# =====================================================================

import argparse
import json
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

DOSSIER_WWW = Path(__file__).parent / "src" / "www"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "application/javascript; charset=utf-8"}

etat = {"temperature": 22.4, "humidite": 41.0, "del": False}
debut = time.time()
options = None


def etat_objet():
    if not options.fixe:   # petite marche aleatoire, comme un vrai capteur
        etat["temperature"] = round(etat["temperature"] + random.uniform(-0.2, 0.2), 1)
        etat["humidite"] = round(min(100, max(0, etat["humidite"] + random.uniform(-0.5, 0.5))), 1)
    return {"objet": "Sonde-Ambiance", "temperature": etat["temperature"],
            "humidite": etat["humidite"], "del": etat["del"],
            "uptime_s": int(time.time() - debut)}


class Gestionnaire(BaseHTTPRequestHandler):
    def repondre(self, statut, type_contenu, corps):
        corps = corps.encode() if isinstance(corps, str) else corps
        self.send_response(statut)
        self.send_header("Content-Type", type_contenu)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corps)

    def traiter(self, methode):
        morceaux = urlsplit(self.path)
        chemin = morceaux.path
        params = {k: v[0] for k, v in parse_qs(morceaux.query).items()}

        if chemin.startswith("/api/") and options.panne:
            self.close_connection = True      # on coupe sans repondre :
            return                            # le navigateur voit "Failed to fetch"

        if methode == "GET" and chemin in ("/", "/index.html", "/style.css", "/app.js"):
            fichier = DOSSIER_WWW / ("index.html" if chemin == "/" else chemin.lstrip("/"))
            if fichier.exists():
                return self.repondre(200, TYPES[fichier.suffix], fichier.read_bytes())
        elif chemin == "/api/mesures":
            return self.repondre(200, "application/json", json.dumps(etat_objet()))
        elif chemin == "/api/del":
            if methode != "POST":
                return self.repondre(405, "text/plain; charset=utf-8", "Utilisez POST")
            valeur = params.get("etat")
            if valeur in ("on", "off"):
                etat["del"] = valeur == "on"
                print("DEL :", "ON" if etat["del"] else "OFF")
                return self.repondre(200, "application/json", json.dumps(etat_objet()))
            return self.repondre(400, "text/plain; charset=utf-8",
                                 "etat doit valoir on ou off")
        self.repondre(404, "text/plain; charset=utf-8", "404 Not Found : " + chemin)

    def do_GET(self):
        self.traiter("GET")

    def do_POST(self):
        self.traiter("POST")

    def log_message(self, fmt, *args):       # journal court, comme sur la carte
        print("HTTP :", self.command, self.path)


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description="Simulateur de l'API de la Sonde-Ambiance")
    analyseur.add_argument("--port", type=int, default=8000)
    analyseur.add_argument("--fixe", action="store_true", help="mesures constantes")
    analyseur.add_argument("--panne", action="store_true", help="l'API ne repond plus")
    options = analyseur.parse_args()
    print("Tableau de bord simule : http://localhost:{}/".format(options.port))
    ThreadingHTTPServer(("127.0.0.1", options.port), Gestionnaire).serve_forever()
