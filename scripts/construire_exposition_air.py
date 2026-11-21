from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

# ==========================================
# 1. CHARGEMENT DES DONNEES
# ==========================================

air = pd.read_csv(
    "data/processed/qualite_air_analyse_2015_2024.csv"
)

irep = pd.read_csv(
    "data/processed/emissions_irep_2015_2024.csv",
    dtype={"identifiant": "string"},
    low_memory=False
)

print("Données chargées.")

print("Observations qualité de l'air :", len(air))
print("Observations émissions IREP :", len(irep))


# ==========================================
# 2. PREPARATION DES STATIONS
# ==========================================

stations = air[
    ["code_station", "annee", "latitude", "longitude"]
].drop_duplicates().copy()

stations = stations.dropna(
    subset=["latitude", "longitude"]
)

print("\nNombre de stations-années :", len(stations))


# ==========================================
# 3. PREPARATION DES INDUSTRIES
# ==========================================

# Conserver uniquement les émissions dans l'air
industries = irep[
    (irep["milieu"] == "Air")
    & (irep["position_france"].eq(True))
    & (irep["identifiant"].notna())
].copy()

# Une industrie peut déclarer plusieurs polluants :
# on ne doit la compter qu'une seule fois par année.
industries = industries[
    ["annee", "identifiant", "latitude", "longitude"]
].drop_duplicates(
    subset=["annee", "identifiant"]
)

industries = industries.dropna(
    subset=["latitude", "longitude"]
)

print("Nombre d'établissements-années avec émissions dans l'air :",
      len(industries))

print("\n========== BILAN PAR ANNEE ==========")

print("\nStations :")
print(stations.groupby("annee").size())

print("\nIndustries :")
print(industries.groupby("annee").size())


# ==========================================
# 4. CALCUL DE L'EXPOSITION INDUSTRIELLE
# ==========================================


RAYON_TERRE_KM = 6371.0

resultats = []

for annee in sorted(stations["annee"].unique()):

    stations_annee = stations[
        stations["annee"] == annee
    ].copy()

    industries_annee = industries[
        industries["annee"] == annee
    ].copy()

    # Vérifier les coordonnées
    stations_annee = stations_annee[
        stations_annee["latitude"].between(-90, 90)
        & stations_annee["longitude"].between(-180, 180)
    ].copy()

    industries_annee = industries_annee[
        industries_annee["latitude"].between(-90, 90)
        & industries_annee["longitude"].between(-180, 180)
    ].copy()

    if stations_annee.empty:
        continue

    # Initialiser les indicateurs
    for rayon in [5, 10, 20]:
        stations_annee[f"nb_industries_{rayon}km"] = 0

    if not industries_annee.empty:

        # BallTree utilise les coordonnées en radians
        coords_industries = np.radians(
            industries_annee[["latitude", "longitude"]].to_numpy()
        )

        coords_stations = np.radians(
            stations_annee[["latitude", "longitude"]].to_numpy()
        )

        arbre = BallTree(
            coords_industries,
            metric="haversine"
        )

        for rayon in [5, 10, 20]:

            indices = arbre.query_radius(
                coords_stations,
                r=rayon / RAYON_TERRE_KM
            )

            stations_annee[f"nb_industries_{rayon}km"] = [
                len(voisins) for voisins in indices
            ]

    resultats.append(stations_annee)

    print(
        f"Année {annee} : "
        f"{len(stations_annee)} stations traitées"
    )


# Regrouper les résultats
exposition_air = pd.concat(
    resultats,
    ignore_index=True
)

print("\n========== BILAN EXPOSITION INDUSTRIELLE ==========")

print("Nombre de stations-années :", len(exposition_air))

print("\nStatistiques descriptives :")

print(
    exposition_air[
        [
            "nb_industries_5km",
            "nb_industries_10km",
            "nb_industries_20km"
        ]
    ].describe().to_string()
)

print("\nExemples :")

print(exposition_air.head(10).to_string(index=False))


# ==========================================
# 5. FUSION AVEC LA QUALITE DE L'AIR
# ==========================================


# Vérifier l'unicité des stations-années
assert not exposition_air.duplicated(
    subset=["code_station", "annee"]
).any(), "Doublons dans les stations-années !"

# Indicateurs à ajouter
colonnes_exposition = [
    "code_station",
    "annee",
    "nb_industries_5km",
    "nb_industries_10km",
    "nb_industries_20km"
]

# Fusion
base_air = air.merge(
    exposition_air[colonnes_exposition],
    on=["code_station", "annee"],
    how="left",
    validate="many_to_one"
)

# Vérifier qu'aucune observation n'a été perdue
assert len(base_air) == len(air)

# Vérifier les correspondances
print("\n========== VERIFICATION FUSION ==========")

print("Observations initiales :", len(air))
print("Observations après fusion :", len(base_air))

print(
    "Observations sans exposition :",
    base_air["nb_industries_10km"].isna().sum()
)

# Vérifier la cohérence des rayons
valides = base_air.dropna(
    subset=["nb_industries_5km", "nb_industries_10km",
            "nb_industries_20km"]
)

assert (
    (valides["nb_industries_5km"] <= valides["nb_industries_10km"])
    & (valides["nb_industries_10km"] <= valides["nb_industries_20km"])
).all(), "Incohérence dans les distances !"

print("Vérification des rayons : OK")

# ==========================================
# 6. SAUVEGARDE
# ==========================================

dossier_sortie = Path("data/processed")
dossier_sortie.mkdir(parents=True, exist_ok=True)

chemin_sortie = (
    dossier_sortie / "base_analyse_air_industrie_2015_2024.csv"
)

base_air.to_csv(
    chemin_sortie,
    index=False
)

print("\n========== BASE AIR-INDUSTRIE ==========")

print("Fichier créé :", chemin_sortie)
print("Nombre d'observations :", len(base_air))
print("Nombre de colonnes :", len(base_air.columns))

print("\nExemples :")

print(
    base_air[
        [
            "code_station",
            "annee",
            "polluant",
            "concentration_moyenne",
            "nb_industries_5km",
            "nb_industries_10km",
            "nb_industries_20km"
        ]
    ].head(10).to_string(index=False)
)
