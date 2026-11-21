
from pathlib import Path

import pandas as pd

# ==================================================
# 1. CHEMINS DES FICHIERS
# ==================================================

ENTREE = Path("data/raw/air/air_2015_2024.csv")
SORTIE = Path("data/processed/qualite_air_annuelle_2015_2024.csv")

SORTIE.parent.mkdir(parents=True, exist_ok=True)

# ==================================================
# 2. CHARGEMENT DES DONNÉES
# ==================================================

df = pd.read_csv(
    ENTREE,
    sep=None,
    engine="python",
    encoding="utf-8-sig",
    dtype={"code site": str}
)

print("Observations initiales :", len(df))

# ==================================================
# 3. FILTRAGE DES ANNÉES 2015-2024
# ==================================================

df["annee"] = pd.to_datetime(
    df["Date de début"],
    errors="coerce"
).dt.year

df = df[df["annee"].between(2015, 2024)].copy()

print("Après filtrage 2015-2024 :", len(df))

# ==================================================
# 4. FILTRAGE DES MESURES VALIDES
# ==================================================

df["validité"] = pd.to_numeric(
    df["validité"],
    errors="coerce"
)

df = df[df["validité"] == 1].copy()

print("Après filtrage validité :", len(df))

# ==================================================
# 5. FILTRAGE DES CONCENTRATIONS
# ==================================================

df["valeur"] = pd.to_numeric(
    df["valeur"],
    errors="coerce"
)

df = df[
    df["valeur"].notna()
    & (df["valeur"] >= 0)
].copy()

print("Après filtrage concentrations :", len(df))

# ==================================================
# 6. HARMONISATION DES UNITÉS
# ==================================================

unites = {
    "µg-m3": "µg/m3",
    "µg/m3": "µg/m3",
    "microg/m3": "µg/m3",
    "ng-m3": "ng/m3",
    "ng/m3": "ng/m3"
}

df["unite"] = df["unité de mesure"].map(unites)

if df["unite"].isna().any():
    raise ValueError(
        "Certaines unités ne sont pas reconnues"
    )

# ==================================================
# 7. VÉRIFICATION DES COORDONNÉES
# ==================================================

df["latitude"] = pd.to_numeric(
    df["Latitude"],
    errors="coerce"
)

df["longitude"] = pd.to_numeric(
    df["Longitude"],
    errors="coerce"
)

df = df[
    df["latitude"].between(-90, 90)
    & df["longitude"].between(-180, 180)
].copy()

# ==================================================
# 8. SÉLECTION DES COLONNES
# ==================================================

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

# ==================================================
# 9. RENOMMAGE DES COLONNES
# ==================================================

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

# ==================================================
# 10. CONTRÔLE DES DOUBLONS
# ==================================================

cles = [
    "code_station",
    "annee",
    "polluant"
]

assert not df_clean.duplicated(cles).any(), (
    "Doublons station-année-polluant détectés"
)

# ==================================================
# 11. SAUVEGARDE
# ==================================================

df_clean.to_csv(
    SORTIE,
    index=False
)

# ==================================================
# 12. RÉSULTATS FINAUX
# ==================================================

print("\n=== RÉSULTATS FINAUX ===")

print("Observations :", len(df_clean))

print(
    "Stations distinctes :",
    df_clean["code_station"].nunique()
)

print(
    "Années :",
    sorted(df_clean["annee"].unique())
)

print("\nObservations par année :")
print(df_clean["annee"].value_counts().sort_index())

print("\nObservations par polluant :")
print(df_clean["polluant"].value_counts())

print("\nFichier créé :", SORTIE)
