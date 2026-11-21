import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

# ==========================================
# 1. CHARGEMENT
# ==========================================

eau = pd.read_csv(
    "data/processed/base_analyse_eau_irep_2015_2024.csv",
    dtype={"code_station": "string"},
    low_memory=False
)

icpe = pd.read_csv(
    "data/processed/installations_industrielles_validees.csv",
    dtype={"code_aiot": "string"},
    low_memory=False
)

print("Observations eau :", len(eau))
print("Installations ICPE initiales :", len(icpe))

# ==========================================
# 2. PREPARATION
# ==========================================

stations = eau[
    ["code_station", "latitude", "longitude"]
].drop_duplicates(subset=["code_station"]).copy()

icpe = icpe[
    (icpe["industrie"] == 1)
    & icpe["latitude"].between(-90, 90)
    & icpe["longitude"].between(-180, 180)
    & icpe["code_aiot"].notna()
].copy()

icpe = icpe.drop_duplicates(subset=["code_aiot"])

print("Stations distinctes :", len(stations))
print("Installations industrielles ICPE retenues :", len(icpe))

# ==========================================
# 3. CALCUL DES DISTANCES
# ==========================================

stations_valides = stations[
    stations["latitude"].between(-90, 90)
    & stations["longitude"].between(-180, 180)
].copy()

coords_icpe = np.radians(
    icpe[["latitude", "longitude"]].to_numpy()
)

coords_stations = np.radians(
    stations_valides[["latitude", "longitude"]].to_numpy()
)

arbre = BallTree(
    coords_icpe,
    metric="haversine"
)

for rayon in [5, 10, 20]:

    voisins = arbre.query_radius(
        coords_stations,
        r=rayon / 6371.0,
        count_only=True
    )

    stations_valides[f"nb_icpe_{rayon}km"] = voisins

# ==========================================
# 4. FUSION AVEC LA BASE EAU-IREP
# ==========================================

colonnes = [
    "code_station",
    "nb_icpe_5km",
    "nb_icpe_10km",
    "nb_icpe_20km"
]

base_finale = eau.merge(
    stations_valides[colonnes],
    on="code_station",
    how="left",
    validate="many_to_one"
)

assert len(base_finale) == len(eau)

# ==========================================
# 5. VERIFICATIONS
# ==========================================

print("\n========== VERIFICATION ==========")

print("Observations après fusion :", len(base_finale))

print(
    "Observations sans indicateur ICPE :",
    base_finale["nb_icpe_10km"].isna().sum()
)

assert base_finale["nb_icpe_10km"].notna().all(), (
    "Certaines stations n'ont pas d'indicateur ICPE !"
)

assert (
    (base_finale["nb_icpe_5km"] <= base_finale["nb_icpe_10km"])
    & (base_finale["nb_icpe_10km"] <= base_finale["nb_icpe_20km"])
).all(), "Incohérence dans les rayons !"

print("Vérification des rayons : OK")

print("\nStatistiques ICPE :")
print(
    base_finale[
        ["nb_icpe_5km", "nb_icpe_10km", "nb_icpe_20km"]
    ].describe().to_string()
)

# ==========================================
# 6. SAUVEGARDE
# ==========================================

chemin = "data/processed/base_eau_irep_icpe_2015_2024.csv"

base_finale.to_csv(chemin, index=False)

print("\n========== BASE EAU-IREP-ICPE ==========")
print("Fichier créé :", chemin)
print("Nombre de lignes :", len(base_finale))
print("Nombre de colonnes :", len(base_finale.columns))

print("\nExemples :")
print(
    base_finale[
        [
            "code_station",
            "annee",
            "polluant",
            "concentration_moyenne",
            "nb_irep_eau_10km",
            "nb_icpe_10km"
        ]
    ].head(10).to_string(index=False)
)
