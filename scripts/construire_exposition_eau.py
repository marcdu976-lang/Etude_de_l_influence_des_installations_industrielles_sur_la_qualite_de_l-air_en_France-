from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

# ==========================================
# 1. CHARGEMENT
# ==========================================

eau = pd.read_csv(
    "data/processed/qualite_eau_analyse_2015_2024.csv",
    dtype={"code_station": "string"},
    low_memory=False
)

irep = pd.read_csv(
    "data/processed/emissions_irep_2015_2024.csv",
    dtype={"identifiant": "string"},
    low_memory=False
)

print("Observations qualité de l'eau :", len(eau))
print("Déclarations IREP :", len(irep))

# ==========================================
# 2. PREPARATION DES STATIONS
# ==========================================

stations = eau[
    ["code_station", "annee", "latitude", "longitude"]
].drop_duplicates(
    subset=["code_station", "annee"]
).copy()

stations = stations.dropna(
    subset=["latitude", "longitude"]
)

print("\nNombre de stations-années :", len(stations))

# ==========================================
# 3. PREPARATION DES ETABLISSEMENTS IREP
# ==========================================

industries = irep[
    (irep["milieu"] == "Eau (direct)")
    & (irep["position_france"].eq(True))
    & (irep["identifiant"].notna())
].copy()

# Une seule ligne par établissement et par année
industries = industries[
    ["annee", "identifiant", "latitude", "longitude"]
].drop_duplicates(
    subset=["annee", "identifiant"]
)

industries = industries.dropna(
    subset=["latitude", "longitude"]
)

print(
    "Établissements-années avec rejets directs dans l'eau :",
    len(industries)
)

print("\nÉtablissements par année :")
print(industries.groupby("annee").size())

# ==========================================
# 4. CALCUL DES DISTANCES
# ==========================================

resultats = []
RAYON_TERRE_KM = 6371.0

for annee in sorted(stations["annee"].unique()):

    stations_annee = stations[
        stations["annee"] == annee
    ].copy()

    industries_annee = industries[
        industries["annee"] == annee
    ].copy()

    stations_annee = stations_annee[
        stations_annee["latitude"].between(-90, 90)
        & stations_annee["longitude"].between(-180, 180)
    ].copy()

    industries_annee = industries_annee[
        industries_annee["latitude"].between(-90, 90)
        & industries_annee["longitude"].between(-180, 180)
    ].copy()

    for rayon in [5, 10, 20]:
        stations_annee[f"nb_irep_eau_{rayon}km"] = 0

    if not industries_annee.empty:

        coords_industries = np.radians(
            industries_annee[
                ["latitude", "longitude"]
            ].to_numpy()
        )

        coords_stations = np.radians(
            stations_annee[
                ["latitude", "longitude"]
            ].to_numpy()
        )

        arbre = BallTree(
            coords_industries,
            metric="haversine"
        )

        for rayon in [5, 10, 20]:

            voisins = arbre.query_radius(
                coords_stations,
                r=rayon / RAYON_TERRE_KM,
                count_only=True
            )

            stations_annee[
                f"nb_irep_eau_{rayon}km"
            ] = voisins

    resultats.append(stations_annee)

    print(
        f"Année {annee} : "
        f"{len(stations_annee)} stations traitées"
    )

# ==========================================
# 5. VERIFICATIONS
# ==========================================

exposition_eau = pd.concat(
    resultats,
    ignore_index=True
)

print("\n========== BILAN EXPOSITION EAU ==========")

print("Nombre de stations-années :", len(exposition_eau))

colonnes = [
    "nb_irep_eau_5km",
    "nb_irep_eau_10km",
    "nb_irep_eau_20km"
]

assert (
    (exposition_eau["nb_irep_eau_5km"]
     <= exposition_eau["nb_irep_eau_10km"])
    &
    (exposition_eau["nb_irep_eau_10km"]
     <= exposition_eau["nb_irep_eau_20km"])
).all(), "Incohérence dans les rayons !"

print("Vérification des rayons : OK")

print("\nStatistiques descriptives :")
print(exposition_eau[colonnes].describe().to_string())

print("\nExemples :")
print(exposition_eau.head(10).to_string(index=False))


# ==========================================
# 6. FUSION AVEC LA QUALITE DE L'EAU
# ==========================================


assert not exposition_eau.duplicated(
    subset=["code_station", "annee"]
).any(), "Doublons stations-années !"

colonnes_exposition = [
    "code_station",
    "annee",
    "nb_irep_eau_5km",
    "nb_irep_eau_10km",
    "nb_irep_eau_20km"
]

base_eau = eau.merge(
    exposition_eau[colonnes_exposition],
    on=["code_station", "annee"],
    how="left",
    validate="many_to_one"
)

# Vérifications
assert len(base_eau) == len(eau)

print("\n========== VERIFICATION FUSION EAU ==========")

print("Observations initiales :", len(eau))
print("Observations après fusion :", len(base_eau))

print(
    "Observations sans exposition IREP :",
    base_eau["nb_irep_eau_10km"].isna().sum()
)

# Vérifier les rayons sur les lignes avec exposition
valides = base_eau.dropna(
    subset=[
        "nb_irep_eau_5km",
        "nb_irep_eau_10km",
        "nb_irep_eau_20km"
    ]
)

assert (
    (valides["nb_irep_eau_5km"] <= valides["nb_irep_eau_10km"])
    & (valides["nb_irep_eau_10km"] <= valides["nb_irep_eau_20km"])
).all()

# Sauvegarde
dossier = Path("data/processed")
dossier.mkdir(parents=True, exist_ok=True)

chemin = dossier / "base_analyse_eau_irep_2015_2024.csv"

base_eau.to_csv(chemin, index=False)

print("\n========== BASE EAU-IREP ==========")
print("Fichier créé :", chemin)
print("Nombre de lignes :", len(base_eau))
print("Nombre de colonnes :", len(base_eau.columns))

print("\nExemples :")
print(
    base_eau[
        [
            "code_station",
            "annee",
            "polluant",
            "concentration_moyenne",
            "nb_irep_eau_5km",
            "nb_irep_eau_10km",
            "nb_irep_eau_20km"
        ]
    ].head(10).to_string(index=False)
)
