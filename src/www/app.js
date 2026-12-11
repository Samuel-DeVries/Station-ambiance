// =====================================================================
//  app.js  -  Logique du tableau de bord de la Sonde-Ambiance
//  Exécuté par le NAVIGATEUR (ordinateur ou téléphone), pas par l'ESP32.
// =====================================================================

const INTERVALLE_MS = 2000;   // même rythme que le DHT22 : inutile d'aller plus vite

// Raccourci pour trouver un élément par son id
const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------------
//  Afficher : met la page à jour à partir du JSON reçu de l'ESP32
// ---------------------------------------------------------------------
function afficherEtat(donnees) {
  console.log("donnees:",donnees);
  $("nom-objet").textContent = donnees.objet;
  // null en JSON = la carte n'a pas encore réussi de mesure
  $("temperature").textContent = donnees.temperature === null ? "--.-" : donnees.temperature.toFixed(1);
  $("humidite").textContent = donnees.humidite === null ? "--" : Math.round(donnees.humidite);
  // L'état affiché vient TOUJOURS de la carte, jamais du dernier clic
  $("voyant").classList.toggle("allume", Boolean(donnees.del));
  $("etat-del").textContent = donnees.del ? "allumée" : "éteinte";
  $("maj").textContent = new Date().toLocaleTimeString("fr-CA");

  // my stuff
  $("lumiere").textContent = donnees.lumiere === null || donnees.lumiere === undefined ? "--" : `${donnees.lumiere} %`;

  const veilleuseActuelle = donnees.veilleuse ?? 0;
  $("voyant-veilleuse").classList.toggle("allume", veilleuseActuelle > 0);
  $("etat-veilleuse").textContent = `${veilleuseActuelle} %`;

  $("mode").textContent = donnees.mode === "manuel" ? "MANUEL" : "AUTO";

  const isAuto = donnees.mode === "auto";
  $("bouton-on").disabled = isAuto;
  $("bouton-off").disabled = isAuto;
  $("veilleuse-on").disabled = isAuto;
  $("veilleuse-off").disabled = isAuto;

  $("seuil-actuel").textContent = donnees.seuil_on === null || donnees.seuil_on === undefined ? "--.-" : Number(donnees.seuil_on).toFixed(1);

  document.body.classList.toggle("alerte", Boolean(donnees.alerte));
}

function marquerEnLigne(enLigne) {
  $("badge").textContent = enLigne ? "En ligne" : "Hors ligne";
  $("badge").className = "badge " + (enLigne ? "en-ligne" : "hors-ligne");
  document.body.classList.toggle("deconnecte", !enLigne);
}

// ---------------------------------------------------------------------
//  Lire : GET /api/mesures toutes les 2 secondes
// ---------------------------------------------------------------------
async function rafraichir() {
  try {
    const reponse = await fetch("/api/mesures");          // chemin relatif
    if (!reponse.ok) throw new Error("HTTP " + reponse.status);
    const donnees = await reponse.json();                 // texte JSON -> objet
    afficherEtat(donnees);
    marquerEnLigne(true);
  } catch (erreur) {
    console.warn("Carte injoignable :", erreur.message);
    marquerEnLigne(false);
  }
}

// ---------------------------------------------------------------------
//  Commander : POST /api/del?etat=on|off
// ---------------------------------------------------------------------
async function envoyerCommande(url) {
  $("message").textContent = "";
  try {
    const reponse = await fetch(url, { method: "POST" });
    if (!reponse.ok) {                          // 400, 405 ou 409
      $("message").textContent = await reponse.text();
      return;
    }
    afficherEtat(await reponse.json());       // la carte renvoie son nouvel état
    marquerEnLigne(true);
  } catch (erreur) {
    marquerEnLigne(false);
  }
}

async function connectButtons(buttons) {
  for (const { id, url, getUrl } of buttons) {
    const el = $(id);
    if (!el) {
      console.warn(`Element not found for id: "${id}"`);
      continue;
    }

    el.addEventListener("click", () => {
      const targetUrl = typeof getUrl === "function" ? getUrl() : url;
      envoyerCommande(targetUrl);
    });
  }
}

// On connect chauqe bouton a l'API
connectButtons([
  { id: "mode-manuel", url: "/api/mode?valeur=manuel" },
  { id: "mode-auto", url: "/api/mode?valeur=auto" },
  { id: "bouton-on", url: "/api/actionneur?nom=del&etat=on" },
  { id: "bouton-off", url: "/api/actionneur?nom=del&etat=off" },
  { id: "veilleuse-on", url: "/api/actionneur?nom=veilleuse&etat=on" },
  { id: "veilleuse-off", url: "/api/actionneur?nom=veilleuse&etat=off" },
  { id: "bouton-seuil", getUrl: () => "/api/seuil?valeur=" + encodeURIComponent($("seuil").value),},
]);


rafraichir();                                 // tout de suite au chargement...
setInterval(rafraichir, INTERVALLE_MS);       // ...puis toutes les 2 secondes
