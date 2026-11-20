
import pandas as pd
from pathlib import Path

# Chemins
ENTREE = Path("data/raw/air/données d'air.csv")
SORTIE = Path("data/processed/qualite_air_annuelle.csv")

SORTIE.parent.mkdir(parents=True, exist_ok=True)

# 1. Chargement
df = pd.read_csv(
    ENTREE,
    sep=None,
    engine="python",
    encoding="utf-8-sig",
    dtype={"code site": str}
)

print("Observations initiales :", len(df))

# 2. Année
df["annee"] = pd.to_datetime(
    df["Date de début"],
    errors="coerce"
).dt.year

df = df[df["annee"].between(2018, 2024)].copy()
print("Après filtrage 2018-2024 :", len(df))

# 3. Validité
df = df[df["validité"] == 1].copy()
print("Après filtrage validité :", len(df))

# 4. Concentrations
df = df[
    df["valeur"].notna()
    & (df["valeur"] >= 0)
].copy()

print("Après filtrage concentrations :", len(df))

# 5. Harmonisation des unités
unites = {
    "µg-m3": "µg/m3",
    "µg/m3": "µg/m3",
    "microg/m3": "µg/m3",
    "ng-m3": "ng/m3",
    "ng/m3": "ng/m3"
}

df["unite"] = df["unité de mesure"].map(unites)

if df["unite"].isna().any():
    raise ValueError("Certaines unités ne sont pas reconnues")

# 6. Coordonnées
df["latitude"] = pd.to_numeric(
    df["Latitude"], errors="coerce"
)
df["longitude"] = pd.to_numeric(
    df["Longitude"], errors="coerce"
)

df = df[
    df["latitude"].between(-90, 90)
    & df["longitude"].between(-180, 180)
].copy()

# 7. Sélection des colonnes
df_clean = df[[
    "code site",
    "nom site",
    "annee",
    "Polluant",
    "valeur",
    "unite",
    "latitude",
    "longitude",
    "type d'influence",
    "type d'implantation",
    "type d'évaluation",
    "code qualité",
    "taux de saisie",
    "couverture temporelle",
    "couverture de données"
]].copy()

# Renommage
df_clean = df_clean.rename(columns={
    "code site": "code_station",
    "nom site": "nom_station",
    "Polluant": "polluant",
    "valeur": "concentration_moyenne",
    "type d'influence": "type_influence",
    "type d'implantation": "type_implantation",
    "type d'évaluation": "type_evaluation",
    "code qualité": "code_qualite",
    "taux de saisie": "taux_saisie",
    "couverture temporelle": "couverture_temporelle",
    "couverture de données": "couverture_donnees"
})

# 8. Contrôle des doublons
cles = ["code_station", "annee", "polluant"]

assert not df_clean.duplicated(cles).any(), (
    "Doublons station-année-polluant détectés"
)

# 9. Sauvegarde
df_clean.to_csv(SORTIE, index=False)

print("\n=== RÉSULTATS FINAUX ===")
print("Observations :", len(df_clean))
print("Stations distinctes :", df_clean["code_station"].nunique())
print("Années :", sorted(df_clean["annee"].unique()))
print("\nObservations par polluant :")
print(df_clean["polluant"].value_counts())

print("\nFichier créé :", SORTIE)
python - <<'PY'
import pandas as pd

df = pd.read_csv(
    "data/raw/air/air_2015_2017.csv",
    sep=None,
    engine="python",
    encoding="utf-8-sig"
)

print("=== DIMENSIONS ===")
print("Observations :", len(df))
print("Colonnes :", len(df.columns))

print("\n=== COLONNES ===")
print(df.columns.tolist())

print("\n=== ANNÉES ===")
dates = pd.to_datetime(df["Date de début"], errors="coerce", dayfirst=True)
print(dates.dt.year.value_counts().sort_index())

print("\n=== POLLUANTS ===")
print(df["Polluant"].value_counts())

print("\n=== PREMIÈRES LIGNES ===")
print(df.head(3).to_string())
PY