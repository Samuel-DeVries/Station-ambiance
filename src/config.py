# =====================================================================
#  config.py  -  Reglages de la Sonde-Ambiance connectee
#  420-5A3-UC  Application pour objets connectes
# ---------------------------------------------------------------------
#  Toutes les valeurs reglables du projet sont regroupees ici.
#  main.py les lit avec  import config,  puis  config.NOM_DU_REGLAGE.
#
#  ATTENTION : ce fichier contient le mot de passe de votre Wi-Fi.
#  Ne le publiez jamais tel quel (GitHub, Teams, capture d'ecran).
#  Gardez une copie config_exemple.py avec des valeurs bidon.
# =====================================================================

# ---- Identite de l'objet --------------------------------------------
OBJET_NOM     = "Station-Ambiance"
OBJET_VERSION = "5.0.0"

# ---- Reseau Wi-Fi ---------------------------------------------------
# L'ESP32 ne capte que le 2,4 GHz. Un partage de connexion de
# telephone fonctionne tres bien (activez le mode "compatibilite").

# WIFI_SSID         = "Linksys23476"
# WIFI_MOT_DE_PASSE = "MauvaisMotDePasse"
WIFI_SSID         = "SamLaptop"
WIFI_MOT_DE_PASSE = "abcdef123"
WIFI_DELAI_MAX_S  = 15          # on abandonne apres 15 s d'essai

# ---- Broches (pins) -------------------------------------------------
BROCHE_DHT = 15                 # fil DATA du DHT22 (ou DHT11)
BROCHE_DEL = 4                  # DEL commandee par le tableau de bord
TYPE_CAPTEUR = "DHT11"          # "DHT22" ou "DHT11" selon votre module

# ---- Serveur web (le tableau de bord) --------------------------------
PORT_HTTP = 80                  # port par defaut du web : pas besoin
                                # de l'ecrire dans l'adresse du navigateur

# ---- Rythmes, en millisecondes ---------------------------------------
INTERVALLE_DHT_MS   = 2000      # le DHT22 ne donne pas plus d'une
                                # mesure toutes les 2 secondes
INTERVALLE_ENVOI_MS = 30000     # envoi vers le service en ligne

# ---- Service en ligne ------------------------------------------------
# httpbin.org/post est un service d'echo : il renvoie exactement ce
# qu'il a recu. Parfait pour verifier un envoi, sans compte a creer.
ENVOI_ACTIF  = False
URL_SERVICE  = "https://httpbin.org/post"
DELAI_ENVOI_S = 5               # temps maximal d'attente de la reponse
# ---- Station-Ambiance : broches ajoutées -----------------------------
BROCHE_VEILLEUSE = 25          # DEL blanche, commandée en PWM
BROCHE_LUMIERE   = 34          # photorésistance (ADC)
 
# ---- Lumière : valeurs brutes mesurées à l’étape 1 -------------------
LUM_MIN = 26374                 # main posée dessus (à remplacer)
LUM_MAX = 65535                # lampe du téléphone (à remplacer)
INTERVALLE_LUMIERE_MS = 500    # une lecture de lumière toutes les 0,5 s
SEUIL_NUIT_PCT = 30            # sous 30 % de lumière, la veilleuse s’allume
 
# ---- Alerte de chaleur (valeurs de départ) ---------------------------
SEUIL_ALERTE_ON_C  = 22.0      # au-dessus : DEL rouge allumée
SEUIL_ALERTE_OFF_C = 20.0      # en dessous : DEL rouge éteinte
SEUIL_MIN_C = 10               # plus petit seuil accepté par l’API
SEUIL_MAX_C = 40               # plus grand seuil accepté par l’API
