import pandas as pd
from pathlib import Path

ENTREE = Path("data/raw/population/geo-pop-communes.csv")
SORTIE = Path("data/processed/population_communes_annuelle.csv")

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

# Conserver la période étudiée
df = df[
    df["ANNEE_POPULATION"].between(2018, 2024)
].copy()

# Renommer les variables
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

# Vérifications
assert not df.duplicated(
    ["code_commune", "annee"]
).any(), "Doublons commune-année détectés"

assert df["population"].notna().all()
assert (df["population"] >= 0).all()

# Sélection des colonnes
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

# Sauvegarde
SORTIE.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(SORTIE, index=False)

print("\n=== RÉSULTATS FINAUX ===")
print("Observations :", len(df))
print("Communes distinctes :", df["code_commune"].nunique())
print("Années :", sorted(df["annee"].unique()))
print("Populations nulles :", (df["population"] == 0).sum())

print("\nObservations par année :")
print(df["annee"].value_counts().sort_index())

print("\nFichier créé :", SORTIE)
