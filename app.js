const NOMS_ARRONDISSEMENT = {
  1: "Louvre", 2: "Bourse", 3: "Temple", 4: "Hôtel-de-Ville",
  5: "Panthéon", 6: "Luxembourg", 7: "Palais-Bourbon", 8: "Élysée",
  9: "Opéra", 10: "Entrepôt", 11: "Popincourt", 12: "Reuilly",
  13: "Gobelins", 14: "Observatoire", 15: "Vaugirard", 16: "Passy",
  17: "Batignolles-Monceau", 18: "Butte-Montmartre", 19: "Buttes-Chaumont", 20: "Ménilmontant",
};

function ordinal(n) {
  return n === 1 ? "1er" : `${n}e`;
}

function formatEuros(n) {
  return n.toLocaleString("fr-FR") + " €";
}

const map = L.map("map", { zoomControl: true }).setView([48.8566, 2.3522], 12);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  maxZoom: 19,
}).addTo(map);

let currentLayer = null;
const mapEmpty = document.getElementById("map-empty");

async function chargerArrondissement(numero, itemEl) {
  document.querySelectorAll(".arr-item").forEach((el) => el.classList.remove("active"));
  itemEl.classList.add("active");
  mapEmpty.classList.add("hidden");

  const res = await fetch(`data/arrondissement_${String(numero).padStart(2, "0")}.geojson`);
  const geojson = await res.json();

  if (currentLayer) {
    map.removeLayer(currentLayer);
  }

  currentLayer = L.geoJSON(geojson, {
    pointToLayer: (feature, latlng) =>
      L.circleMarker(latlng, {
        radius: 6,
        fillColor: "#d9822b",
        color: "#1c2b4a",
        weight: 1,
        fillOpacity: 0.85,
      }),
    onEachFeature: (feature, layer) => {
      const p = feature.properties;
      const dateFr = new Date(p.date).toLocaleDateString("fr-FR");
      layer.bindPopup(`
        <div class="popup-content">
          <div class="adresse">${p.adresse}</div>
          Prix : <strong>${formatEuros(p.prix)}</strong><br/>
          Prix/m² : <span class="prix-m2">${formatEuros(p.prix_m2)}</span><br/>
          Surface : ${p.surface} m²${p.pieces ? " · " + p.pieces + " pièce(s)" : ""}<br/>
          Vendu le ${dateFr}
        </div>
      `);
    },
  }).addTo(map);

  if (geojson.features.length > 0) {
    map.fitBounds(currentLayer.getBounds(), { padding: [30, 30] });
  }
}

async function init() {
  const res = await fetch("data/resume.json");
  const resume = await res.json();

  document.getElementById("subtitle").textContent =
    `Appartements vendus en ${resume.annee} · source : DVF (data.gouv.fr)`;

  const list = document.getElementById("arrondissement-list");

  for (let n = 1; n <= 20; n++) {
    const stats = resume.arrondissements[String(n)];
    const li = document.createElement("li");
    li.className = "arr-item";
    li.innerHTML = `
      <span class="arr-name">${ordinal(n)} arrondissement — ${NOMS_ARRONDISSEMENT[n]}</span>
      <span class="arr-stats">${stats.nb_ventes} ventes · <span class="prix">${stats.prix_m2_median ? formatEuros(stats.prix_m2_median) + "/m²" : "n/a"}</span> médian</span>
    `;
    li.addEventListener("click", () => chargerArrondissement(n, li));
    list.appendChild(li);
  }
}

init();
