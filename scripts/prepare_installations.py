
import numpy as np
import pandas as pd
from pyproj import Transformer

ENTREE = "data/raw/installations_industrielles/installations_industrielles_france.csv"
SORTIE = "data/processed/installations_industrielles_validees.csv"

# 1. Lecture
df = pd.read_csv(
    ENTREE,
    encoding="utf-8-sig",
    dtype={
        "code_aiot": str,
        "cd_insee": str,
        "num_dep": str,
        "num_siret": str
    },
    low_memory=False
)

print("Installations initiales :", len(df))

# 2. Conserver les variables utiles
colonnes = [
    "code_aiot", "nom_ets", "cd_insee",
    "num_dep", "commune", "code_naf",
    "lib_naf", "cd_regime", "lib_regime",
    "industrie", "ied", "seveso",
    "lib_seveso", "x", "y", "code_epsg"
]

df = df[colonnes].copy()

# 3. Conversion numérique
for col in ["x", "y", "code_epsg"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# 4. Supprimer les coordonnées absentes
df = df.dropna(subset=["x", "y", "code_epsg"])

# 5. Convertir chaque système EPSG vers WGS84
df["longitude"] = np.nan
df["latitude"] = np.nan

for epsg in df["code_epsg"].unique():
    masque = df["code_epsg"] == epsg

    transformer = Transformer.from_crs(
        f"EPSG:{int(epsg)}",
        "EPSG:4326",
        always_xy=True
    )

    lon, lat = transformer.transform(
        df.loc[masque, "x"].to_numpy(),
        df.loc[masque, "y"].to_numpy()
    )

    df.loc[masque, "longitude"] = lon
    df.loc[masque, "latitude"] = lat

# 6. Vérifier les coordonnées géographiques
valides = (
    np.isfinite(df["longitude"])
    & np.isfinite(df["latitude"])
    & df["longitude"].between(-180, 180)
    & df["latitude"].between(-90, 90)
)

print("Coordonnées invalides :", (~valides).sum())

df = df.loc[valides].copy()
# Retirer les coordonnées manifestement aberrantes
coordonnees_aberrantes = df["latitude"] < -60

print("Coordonnées aberrantes :", coordonnees_aberrantes.sum())

df = df.loc[~coordonnees_aberrantes].copy()

# 7. Supprimer les doublons d'identifiants
df = df.drop_duplicates(subset="code_aiot")

# 8. Enregistrer
df.to_csv(SORTIE, index=False)

print("\nDataset final créé :", SORTIE)
print("Nombre d'installations :", len(df))
print("Installations industrie=1 :", (df["industrie"] == 1).sum())

print("\nAperçu des coordonnées :")
print(df[["longitude", "latitude"]].describe())
