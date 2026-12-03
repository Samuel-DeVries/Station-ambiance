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
  $("nom-objet").textContent = donnees.objet;

  // null en JSON = la carte n'a pas encore réussi de mesure
  $("temperature").textContent =
    donnees.temperature === null ? "--.-" : donnees.temperature.toFixed(1);
  $("humidite").textContent =
    donnees.humidite === null ? "--" : Math.round(donnees.humidite);

  // L'état affiché vient TOUJOURS de la carte, jamais du dernier clic
  $("voyant").classList.toggle("allume", donnees.del);
  $("etat-del").textContent = donnees.del ? "allumée" : "éteinte";

  $("maj").textContent = new Date().toLocaleTimeString("fr-CA");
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
async function commanderDel(etat) {
  $("bouton-on").disabled = true;            // évite les doubles clics
  $("bouton-off").disabled = true;
  try {
    const reponse = await fetch("/api/del?etat=" + etat, { method: "POST" });
    if (!reponse.ok) throw new Error("HTTP " + reponse.status);
    afficherEtat(await reponse.json());      // la carte répond avec son nouvel état
    marquerEnLigne(true);
  } catch (erreur) {
    console.warn("Commande refusée :", erreur.message);
    marquerEnLigne(false);
  } finally {
    $("bouton-on").disabled = false;
    $("bouton-off").disabled = false;
  }
}

$("bouton-on").addEventListener("click", () => commanderDel("on"));
$("bouton-off").addEventListener("click", () => commanderDel("off"));

rafraichir();                                 // tout de suite au chargement...
setInterval(rafraichir, INTERVALLE_MS);       // ...puis toutes les 2 secondes
