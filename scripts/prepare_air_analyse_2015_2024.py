
from pathlib import Path

import pandas as pd

# Fichiers
ENTREE = Path("data/processed/qualite_air_annuelle_2015_2024.csv")
SORTIE_ANALYSE = Path("data/processed/qualite_air_analyse_2015_2024.csv")
SORTIE_ROBUSTESSE = Path("data/processed/qualite_air_robustesse_2015_2024.csv")

# Chargement
df = pd.read_csv(ENTREE, dtype={"code_station": str})

print("Observations initiales :", len(df))

# Conserver les mesures fixes
df = df[
    df["type_evaluation"].astype(str).str.strip().str.lower() == "mesures fixes"
].copy()

print("Après sélection des mesures fixes :", len(df))

# Convertir la couverture en valeur numérique
df["couverture_temporelle"] = pd.to_numeric(
    df["couverture_temporelle"],
    errors="coerce"
)

# Identifier les couvertures manquantes
df["couverture_manquante"] = (
    df["couverture_temporelle"].isna()
)

# Échantillon principal :
# couverture >= 75 % ou couverture non renseignée
analyse = df[
    (df["couverture_temporelle"] >= 75)
    | df["couverture_manquante"]
].copy()

# Échantillon de robustesse :
# couverture connue et >= 75 %
robustesse = df[
    df["couverture_temporelle"] >= 75
].copy()

# Sauvegarde
analyse.to_csv(SORTIE_ANALYSE, index=False)
robustesse.to_csv(SORTIE_ROBUSTESSE, index=False)

print("\n=== ÉCHANTILLON PRINCIPAL ===")
print("Observations :", len(analyse))
print("Stations :", analyse["code_station"].nunique())
print("Couvertures manquantes :", analyse["couverture_manquante"].sum())
print("Observations par année :")
print(analyse["annee"].value_counts().sort_index())

print("\n=== ÉCHANTILLON DE ROBUSTESSE ===")
print("Observations :", len(robustesse))
print("Stations :", robustesse["code_station"].nunique())

print("\nFichiers créés :")
print(SORTIE_ANALYSE)
print(SORTIE_ROBUSTESSE)
