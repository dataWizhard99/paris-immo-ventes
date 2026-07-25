#!/usr/bin/env python3
"""
Transforme les données brutes DVF (data.gouv.fr) en fichiers GeoJSON
prêts à afficher sur la carte, un fichier par arrondissement parisien.

À relancer 2x/an quand data.gouv.fr publie une nouvelle version de la DVF
(généralement avril et octobre) : télécharger le nouveau
raw_data/paris75_<annee>.csv.gz puis mettre à jour la variable ANNEE plus bas.
"""
import csv
import gzip
import json
import statistics
from pathlib import Path

ANNEE = 2025
ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "raw_data" / f"paris75_{ANNEE}.csv.gz"
OUT_DIR = ROOT / "data"

# Bornes de nettoyage : on retire les lignes visiblement fausses ou
# inexploitables (erreurs de saisie, ventes de type parking classées
# par erreur en "Appartement", etc.)
SURFACE_MIN = 9
SURFACE_MAX = 500
PRIX_M2_MIN = 1500
PRIX_M2_MAX = 30000


def arrondissement_from_code_postal(code_postal: str) -> int | None:
    if not code_postal or len(code_postal) != 5 or not code_postal.startswith("75"):
        return None
    num = int(code_postal[3:5])
    if 1 <= num <= 20:
        return num
    return None


def load_rows():
    with gzip.open(RAW_FILE, mode="rt", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def main():
    OUT_DIR.mkdir(exist_ok=True)

    par_arrondissement: dict[int, dict[str, dict]] = {i: {} for i in range(1, 21)}
    lignes_brutes = 0
    lignes_gardees = 0

    for row in load_rows():
        lignes_brutes += 1
        if row["type_local"] != "Appartement" or row["nature_mutation"] != "Vente":
            continue

        arr = arrondissement_from_code_postal(row["code_postal"])
        if arr is None:
            continue

        try:
            prix = float(row["valeur_fonciere"])
            surface = float(row["surface_reelle_bati"])
            lat = float(row["latitude"])
            lon = float(row["longitude"])
        except (ValueError, TypeError):
            continue

        if not (SURFACE_MIN <= surface <= SURFACE_MAX):
            continue
        prix_m2 = prix / surface
        if not (PRIX_M2_MIN <= prix_m2 <= PRIX_M2_MAX):
            continue

        mutation_id = row["id_mutation"]
        # Une même vente (id_mutation) peut apparaître plusieurs fois dans la
        # DVF brute (plusieurs lots rattachés à la même transaction). On ne
        # garde que la première ligne rencontrée pour éviter les doublons.
        if mutation_id in par_arrondissement[arr]:
            continue

        adresse = " ".join(
            part for part in [row["adresse_numero"], row["adresse_nom_voie"]] if part
        ).strip()

        par_arrondissement[arr][mutation_id] = {
            "adresse": adresse.title(),
            "date": row["date_mutation"],
            "prix": round(prix),
            "surface": surface,
            "prix_m2": round(prix_m2),
            "pieces": row["nombre_pieces_principales"] or None,
            "lat": lat,
            "lon": lon,
        }
        lignes_gardees += 1

    resume = {"annee": ANNEE, "arrondissements": {}}

    for arr, ventes in par_arrondissement.items():
        features = []
        for v in ventes.values():
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [v["lon"], v["lat"]]},
                "properties": {
                    "adresse": v["adresse"],
                    "date": v["date"],
                    "prix": v["prix"],
                    "surface": v["surface"],
                    "prix_m2": v["prix_m2"],
                    "pieces": v["pieces"],
                },
            })

        geojson = {"type": "FeatureCollection", "features": features}
        out_path = OUT_DIR / f"arrondissement_{arr:02d}.geojson"
        out_path.write_text(json.dumps(geojson, ensure_ascii=False), encoding="utf-8")

        prix_m2_list = [v["prix_m2"] for v in ventes.values()]
        resume["arrondissements"][str(arr)] = {
            "nb_ventes": len(ventes),
            "prix_m2_median": round(statistics.median(prix_m2_list)) if prix_m2_list else None,
        }

    (OUT_DIR / "resume.json").write_text(
        json.dumps(resume, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Lignes brutes lues : {lignes_brutes}")
    print(f"Ventes propres conservées : {lignes_gardees}")
    for arr in range(1, 21):
        info = resume["arrondissements"][str(arr)]
        print(f"  {arr:>2}e arrondissement : {info['nb_ventes']:>4} ventes, "
              f"prix/m2 median = {info['prix_m2_median']}")


if __name__ == "__main__":
    main()
