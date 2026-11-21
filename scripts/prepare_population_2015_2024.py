
from pathlib import Path

import pandas as pd

# ==========================================
# 1. CHEMINS
# ==========================================

ENTREE = Path("data/raw/population/geo-pop-communes.csv")
SORTIE = Path(
    "data/processed/population_communes_annuelle_2015_2024.csv"
)

# ==========================================
# 2. CHARGEMENT DES DONNÉES
# ==========================================

df = pd.read_csv(
    ENTREE,
    sep=None,
    engine="python",
    encoding="utf-8-sig",
    dtype={
        "DCOE_C_CODE": str,
        "DDEP_C_CODE": str,
        "DREG_C_CODE": str,
        "EPCI_CODE": str
    }
)

print("Observations initiales :", len(df))

# ==========================================
# 3. FILTRAGE 2015-2024
# ==========================================

df["ANNEE_POPULATION"] = pd.to_numeric(
    df["ANNEE_POPULATION"],
    errors="coerce"
)

df = df[
    df["ANNEE_POPULATION"].between(2015, 2024)
].copy()

print("Après filtrage 2015-2024 :", len(df))

# ==========================================
# 4. RENOMMAGE DES VARIABLES
# ==========================================

df = df.rename(columns={
    "DCOE_C_CODE": "code_commune",
    "ANNEE_POPULATION": "annee",
    "ANNEE_TERRITOIRE": "annee_territoire",
    "DCOE_N_POP": "population",
    "DDEP_C_CODE": "code_departement",
    "DREG_C_CODE": "code_region",
    "EPCI_CODE": "code_epci",
    "STATUT_POPULATION": "statut_population"
})

# ==========================================
# 5. VÉRIFICATIONS
# ==========================================

df["population"] = pd.to_numeric(
    df["population"],
    errors="coerce"
)

cles = ["code_commune", "annee"]

assert not df.duplicated(cles).any(), (
    "Doublons commune-année détectés"
)

assert df["population"].notna().all(), (
    "Certaines populations sont manquantes"
)

assert (df["population"] >= 0).all(), (
    "Certaines populations sont négatives"
)

# ==========================================
# 6. SÉLECTION DES COLONNES
# ==========================================

colonnes = [
    "code_commune",
    "annee",
    "population",
    "annee_territoire",
    "statut_population",
    "code_departement",
    "code_region",
    "code_epci"
]

df = df[colonnes].copy()

# ==========================================
# 7. SAUVEGARDE
# ==========================================

SORTIE.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(SORTIE, index=False)

# ==========================================
# 8. RÉSULTATS FINAUX
# ==========================================

print("\n=== RÉSULTATS FINAUX ===")

print("Observations :", len(df))

print(
    "Communes distinctes :",
    df["code_commune"].nunique()
)

print(
    "Années :",
    sorted(df["annee"].unique())
)

print(
    "Populations nulles :",
    (df["population"] == 0).sum()
)

print("\nObservations par année :")
print(df["annee"].value_counts().sort_index())

print("\nFichier créé :", SORTIE)
