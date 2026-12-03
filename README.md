# Sonde-Ambiance connectée — tableau de bord

Exemple complet pour une **vraie carte ESP32** sous MicroPython :

- un capteur **DHT22** (ou DHT11) mesure température et humidité ;
- une **DEL** s'allume et s'éteint depuis le navigateur ;
- l'ESP32 sert lui-même le **tableau de bord** (HTML + CSS + JS) ;
- toutes les 30 s, il **envoie ses mesures** à un service en ligne (httpbin.org, service d'écho).

## Montage

| Composant | Broche du composant | ESP32 |
|---|---|---|
| DHT22 (module 3 broches) | `+` / VCC | 3V3 |
| | `out` / DATA | GPIO 15 |
| | `-` / GND | GND |
| DEL | patte longue (+) | GPIO 4 → résistance 220 Ω |
| | patte courte (−) | GND |

> DHT22 « nu » à 4 broches : ajoutez une résistance de 10 kΩ entre DATA et 3V3.
> DHT11 : mettez `TYPE_CAPTEUR = "DHT11"` dans `config.py`.

## Arborescence

```
exemple_tableau_de_bord/
├── simulateur_esp32.py   ← tester la page SANS la carte (Python sur l'ordinateur)
└── src/                  ← tout ce qui est copié sur l'ESP32
    ├── main.py
    ├── config.py         ← réseau Wi-Fi, broches, rythmes
    ├── lib/
    │   ├── wifi.py
    │   └── serveur_web.py
    └── www/
        ├── index.html
        ├── style.css
        └── app.js
```

## Installation (voir le *Guide : Programmer un ESP32 avec MicroPython*)

1. Ouvrez `src/config.py` et remplacez `WIFI_SSID` et `WIFI_MOT_DE_PASSE`
   (réseau **2,4 GHz** ; un partage de connexion de téléphone convient).
2. Venv activé, carte branchée, depuis le dossier `exemple_tableau_de_bord` :

```bash
mpremote connect PORT cp -r src/lib : + cp -r src/www : + cp src/config.py :config.py + cp src/main.py :main.py + reset + repl
```

3. Le terminal affiche :

```
Wi-Fi : connecte, adresse IP 192.168.1.42
Tableau de bord : http://192.168.1.42/
```

4. Ouvrez cette adresse dans un navigateur **connecté au même réseau Wi-Fi**
   (ordinateur ou téléphone).

## L'API de l'objet

| Méthode | Chemin | Réponse |
|---|---|---|
| GET | `/` | la page `www/index.html` |
| GET | `/api/mesures` | `{"objet": "...", "temperature": 22.4, "humidite": 41.0, "del": false, "uptime_s": 125}` |
| POST | `/api/del?etat=on` | allume la DEL, renvoie l'état complet |
| POST | `/api/del?etat=off` | éteint la DEL, renvoie l'état complet |

Tester sans la page :

```bash
curl http://192.168.1.42/api/mesures
curl -X POST "http://192.168.1.42/api/del?etat=on"
```

## Tester la page sans la carte

```bash
python3 simulateur_esp32.py          # puis http://localhost:8000/
python3 simulateur_esp32.py --panne  # pour voir l'affichage « Hors ligne »
```

## Dépannage rapide

| Symptôme | Cause probable |
|---|---|
| `Wi-Fi : echec, statut 201` | réseau introuvable : nom erroné, réseau 5 GHz |
| `Wi-Fi : echec, statut 202` (ou 204) | mot de passe refusé |
| La carte se connecte, mais la page ne s'ouvre pas | réseau d'établissement qui isole les appareils : utilisez un partage de connexion |
| La page ne s'ouvre pas | le navigateur n'est pas sur le même réseau que la carte |
| `OSError: [Errno 112] EADDRINUSE` | ancien serveur encore ouvert : appuyez sur EN/RST |
| Valeurs `--.-` | DHT mal branché, ou type DHT11/DHT22 erroné dans `config.py` |
| `Envoi : echec -202` | pas d'accès Internet (le réseau local suffit au tableau de bord, pas à l'envoi) |
| Page modifiée mais rien ne change | fichier non recopié sur la carte, ou cache : Ctrl + Maj + R |
