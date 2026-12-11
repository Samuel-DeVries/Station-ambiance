# =====================================================================
#  main.py  -  Sonde-Ambiance connectee : tableau de bord + envoi
#  420-5A3-UC  Application pour objets connectes
# ---------------------------------------------------------------------
#  Carte reelle : ESP32 (DevKit, WROOM-32, S3...)  ·  MicroPython
#  Montage :  DHT22  -> DATA sur GPIO 15, VCC sur 3V3, GND sur GND
#             DEL    -> GPIO 4 -> resistance 220 ohms -> DEL -> GND
#
#  A chaque tour de boucle(), l'objet fait quatre choses, sans jamais
#  s'arreter longtemps sur l'une d'elles :
#     LIRE     le DHT22, toutes les 2 secondes
#     SERVIR   au plus UN client du tableau de bord (navigateur)
#     ENVOYER  les mesures vers un service en ligne, toutes les 30 s
#
#  Le tableau de bord (www/index.html, style.css, app.js) est stocke
#  sur la carte et servi par l'ESP32 lui-meme.
# =====================================================================

from machine import Pin, ADC, PWM
import dht
import time
import config
import wifi
import serveur_web

try:
    import requests                 # inclus dans les firmwares recents
except ImportError:
    import urequests as requests    # anciens firmwares

# ------------------------------------------------------------
# Valeurs
# ------------------------------------------------------------
lum_norm = 50652 #piece
lum_min = 26374 #dark
lum_max = 65535 #max

# temp 20
# humidite 29%
# ---------------------------------------------------------------------
#  Materiel
# ---------------------------------------------------------------------
if config.TYPE_CAPTEUR == "DHT11":
    capteur = dht.DHT11(Pin(config.BROCHE_DHT))
else:
    capteur = dht.DHT22(Pin(config.BROCHE_DHT))

del_commandee = Pin(config.BROCHE_DEL, Pin.OUT, value=0)
capteur_lumiere = ADC(Pin(config.BROCHE_LUMIERE))
capteur_lumiere.atten(ADC.ATTN_11DB)          # mesurer jusqu’à 3,3 V
 
veilleuse = PWM(Pin(config.BROCHE_VEILLEUSE), freq=1000)
veilleuse.duty_u16(0)                         # éteinte au démarrage


# ---------------------------------------------------------------------
#  Variables globales : l'etat de l'objet
# ---------------------------------------------------------------------
derniere_temp = None        # None tant qu'aucune mesure n'a reussi
derniere_hum  = None
del_allumee   = False
dernier_dht_ms   = 0
dernier_envoi_ms = 0
serveur = None              # cree dans demarrer(), si le Wi-Fi repond
derniere_lumiere = None    # en %, None tant qu’aucune lecture
veilleuse_pct    = 0       # intensité actuelle de la veilleuse, en %
alerte           = False   # True quand il fait trop chaud
mode             = "auto"  # "auto" ou "manuel"
seuil_on  = config.SEUIL_ALERTE_ON_C
seuil_off = config.SEUIL_ALERTE_OFF_C
dernier_lumiere_ms = 0


# ---------------------------------------------------------------------
#  LIRE
# ---------------------------------------------------------------------
def lire_dht():
    """Met a jour derniere_temp et derniere_hum. Une mesure ratee
    garde les anciennes valeurs : l'objet ne plante pas pour si peu."""
    global derniere_temp, derniere_hum
    try:
        capteur.measure()
        derniere_temp = capteur.temperature()
        derniere_hum  = capteur.humidity()
    except OSError as e:
        print("DHT : mesure ratee", e)
def lire_lumiere():
    global derniere_lumiere
    somme_mesure = 0
    for _ in range(10):
        somme_mesure += capteur_lumiere.read_u16()
    moyenne = somme_mesure/10
    lumiere_pct = (moyenne - config.LUM_MIN) * 100 // (config.LUM_MAX - config.LUM_MIN)
    if lumiere_pct > 100:
        lumiere_pct == 100
    elif lumiere_pct < 0:
          lumiere_pct = 0
    derniere_lumiere = lumiere_pct

# ---------------------------------------------------------------------
#  AGIR
# ---------------------------------------------------------------------
def commander_del(allumer):
    """Allume ou eteint la DEL, et l'ecrit seulement si l'etat change."""
    global del_allumee
    if allumer == del_allumee:
        return
    del_allumee = allumer
    del_commandee.value(1 if allumer else 0)
    print("DEL :", "ON" if allumer else "OFF")
def decider_alerte(t, alerte_avant):
    """Hystérésis : allume au-dessus de seuil_on, éteint sous seuil_off."""
    if t is None:              # mesure ratée : on ne change rien
        return alerte_avant
    if t >= seuil_on:
        return True
    if t <= seuil_off:
        return False
    return alerte_avant        # entre les deux seuils : on garde l’état
def decider_veilleuse(lumiere):
    """Renvoie l’intensité voulue, de 0 à 100 %, par paliers de 10."""
    if lumiere is None or lumiere >= config.SEUIL_NUIT_PCT:
        return 0               # il fait assez clair : veilleuse éteinte
    return (100 - lumiere) // 10 * 10   # plus il fait noir, plus elle éclaire
def commander_veilleuse(pct):
    """Allume ou eteint la DEL, et l'ecrit seulement si l'etat change."""
    global veilleuse_pct
    if pct == veilleuse_pct:
        return
    veilleuse_pct = pct
    veilleuse.duty_u16(int(pct * 65535 // 100))
    print("VEILLEUSE : ", pct, " %")
def mettre_a_jour():
    global alerte
    nouvelle = decider_alerte(derniere_temp, alerte)
    if nouvelle != alerte:
        alerte = nouvelle
        print("ALERTE :", "ON" if alerte else "OFF")
    if mode == "auto":         # en MANUEL, seul le tableau de bord commande
        commander_del(alerte)
        commander_veilleuse(decider_veilleuse(derniere_lumiere))
def changer_mode(nouveau):
    global mode
    if nouveau == mode:
        return
    mode = nouveau
    print("MODE :", mode.upper())
    mettre_a_jour()            # en revenant en AUTO, l’objet reprend la main
def changer_seuil(valeur):
    if valeur == config.SEUIL_ALERTE_ON_C:
        return
    config.SEUIL_ALERTE_ON_C = valeur
    config.SEUIL_ALERTE_OFF_C = valeur - 1
    print("Seuil on : ", config.SEUIL_ALERTE_ON_C, " Seuil off : ", config.SEUIL_ALERTE_OFF_C)
    mettre_a_jour()


# ---------------------------------------------------------------------
#  L'etat de l'objet, tel que le tableau de bord le recoit
# ---------------------------------------------------------------------
def etat_objet():
    """Dictionnaire Python -> deviendra du JSON."""
    return {
        "objet": config.OBJET_NOM,
        "temperature": derniere_temp,     # None -> null en JSON
        "humidite": derniere_hum,
        "lumiere": derniere_lumiere,
        "del": del_allumee,               # True -> true en JSON
        "veilleuse": veilleuse_pct,
        "alerte": alerte,
        "mode": mode,
        "seuil_on": seuil_on,
        "seuil_off": seuil_off,
        "uptime_s": time.ticks_ms() // 1000,
    }


# ---------------------------------------------------------------------
#  SERVIR : le routeur (comme les @GetMapping / @PostMapping de Spring)
# ---------------------------------------------------------------------
FICHIERS_WEB = ("/style.css", "/app.js")

def servir_client(client):
    try:
        methode, chemin, params = serveur_web.lire_requete(client)
        print("HTTP :", methode, chemin)

        if methode == "GET" and chemin == "/":
            serveur_web.envoyer_fichier(client, "www/index.html")
        elif methode == "GET" and chemin in FICHIERS_WEB:
            serveur_web.envoyer_fichier(client, "www" + chemin)
        elif chemin == "/api/mesures":
            serveur_web.envoyer_json(client, etat_objet())
        elif chemin == "/api/del":
            if methode != "POST":           # changer l'etat = POST
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")
            elif params.get("etat") in ("on", "off"):
                commander_del(params["etat"] == "on")
                serveur_web.envoyer_json(client, etat_objet())
            else:
                serveur_web.envoyer_texte(client, 400, "etat doit valoir on ou off")
        elif chemin == "/api/mode":
            if methode != "POST":
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")
            elif params.get("valeur") in ("auto", "manuel"):
                changer_mode(params["valeur"])
                serveur_web.envoyer_json(client, etat_objet())
            else:
                serveur_web.envoyer_texte(client, 400, "valeur doit valoir auto ou manuel")
        elif chemin == "/api/actionneur":
            if methode != "POST":
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")
            elif params.get("nom") not in ("del", "veilleuse"):
                serveur_web.envoyer_texte(client, 400, "nom doit valoir del ou veilleuse")
            elif params.get("etat") not in ("on", "off"):
                serveur_web.envoyer_texte(client, 400, "etat doit valoir on ou off")
            elif mode != "manuel":
                serveur_web.envoyer_texte(client, 409, "Passez en mode manuel d'abord")
            else:
                if params["nom"] == "del":
                    commander_del(params["etat"] == "on")
                else:
                    commander_veilleuse(100 if params["etat"] == "on" else 0)
                serveur_web.envoyer_json(client, etat_objet())
        elif chemin == "/api/seuil":
            if methode != "POST":
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")
            else:
                try:
                    valeur = float(params.get("valeur", ""))
                except ValueError:
                    serveur_web.envoyer_texte(client, 400, "valeur doit être un nombre")
                else:
                    if not (config.SEUIL_MIN_C <= valeur <= config.SEUIL_MAX_C):
                        serveur_web.envoyer_texte(client, 400, "valeur doit être entre 10 et 40")
                    else:
                        changer_seuil(valeur)
                        serveur_web.envoyer_json(client, etat_objet())
        else:
            serveur_web.envoyer_texte(client, 404, "404 Not Found : " + str(chemin))

    except OSError as e:                    # client parti, delai depasse...
        print("HTTP : erreur", e)
    finally:
        client.close()                      # TOUJOURS fermer


# ---------------------------------------------------------------------
#  ENVOYER : l'objet devient client d'un service en ligne
# ---------------------------------------------------------------------
def envoyer_mesures():
    if not wifi.est_connecte():
        print("Envoi : pas de Wi-Fi, envoi saute")
        return
    reponse = None
    try:
        reponse = requests.post(config.URL_SERVICE, json=etat_objet(),
                                timeout=config.DELAI_ENVOI_S)
        print("Envoi : statut", reponse.status_code)
        if reponse.status_code == 200:
            # httpbin renvoie ce qu'il a recu, dans la cle "json"
            print("Envoi : le service a recu", reponse.json().get("json"))
    except Exception as e:                  # pas d'Internet, DNS, delai...
        print("Envoi : echec", e)
    finally:
        if reponse is not None:
            reponse.close()                 # sinon la memoire fuit


# ---------------------------------------------------------------------
#  demarrer()  -  une seule fois
# ---------------------------------------------------------------------
def demarrer():
    global serveur
    print()
    print("=====================================")
    print("Objet    :", config.OBJET_NOM, config.OBJET_VERSION)
    print("=====================================")

    lire_dht()                              # une premiere valeur tout de suite

    ip = wifi.connecter_wifi(config.WIFI_SSID, config.WIFI_MOT_DE_PASSE,
                             config.WIFI_DELAI_MAX_S)
    if ip is None:
        print("Pas de reseau : l'objet continue sans tableau de bord.")
        return

    serveur = serveur_web.creer_serveur(config.PORT_HTTP)
    print("Tableau de bord : http://" + ip + "/")


# ---------------------------------------------------------------------
#  boucle()  -  sans fin, sans pause bloquante
# ---------------------------------------------------------------------
def boucle():
    global dernier_dht_ms, dernier_envoi_ms, dernier_lumiere_ms
    maintenant = time.ticks_ms()

    # LIRE : le capteur a son propre rythme
    if time.ticks_diff(maintenant, dernier_dht_ms) >= config.INTERVALLE_DHT_MS:
        dernier_dht_ms = maintenant
        lire_dht()
        mettre_a_jour()
    if time.ticks_diff(maintenant, dernier_lumiere_ms):
        dernier_lumiere_ms = maintenant
        lire_lumiere()
        mettre_a_jour()
    # SERVIR : au plus un client par tour, s'il y en a un
    if serveur is not None:
        client = serveur_web.accepter_client(serveur)
        if client is not None:
            servir_client(client)

    # ENVOYER : rarement, car un envoi bloque la boucle ~1 s
    if config.ENVOI_ACTIF and serveur is not None:
        if time.ticks_diff(maintenant, dernier_envoi_ms) >= config.INTERVALLE_ENVOI_MS:
            dernier_envoi_ms = maintenant
            envoyer_mesures()

    time.sleep_ms(10)                       # laisse respirer le Wi-Fi


# ---------------------------------------------------------------------
#  Point d'entree
# ---------------------------------------------------------------------
demarrer()
while True:
    boucle()
