
from pathlib import Path

import pandas as pd

# Dossiers
DOSSIER = Path("data/raw/eau")
SORTIE = Path("data/processed")
SORTIE.mkdir(parents=True, exist_ok=True)

# Unités de mesure retenues
UNITES = {
    "nitrates": "mg(NO3)/L",
    "ammonium": "mg(NH4)/L",
    "orthophosphates": "mg(PO4)/L"
}

# Période d'étude : 2015-2024
ANNEES = range(2015, 2025)

resultats = []

for polluant, unite in UNITES.items():
    for annee in ANNEES:

        fichier = DOSSIER / f"{polluant}_{annee}.csv"

        if not fichier.exists():
            raise FileNotFoundError(
                f"Fichier manquant : {fichier}"
            )

        df = pd.read_csv(
            fichier,
            dtype={"code_station": str},
            low_memory=False
        )

        observations_initiales = len(df)

        # 1. Filtrage des mesures valides
        df = df[
            (df["symbole_unite"] == unite)
            & (df["code_remarque"].astype(str) == "1")
            & (df["code_qualification"].astype(str) == "1")
        ].copy()

        # 2. Conversion des concentrations
        df["resultat"] = pd.to_numeric(
            df["resultat"],
            errors="coerce"
        )

        df["latitude"] = pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )

        df["longitude"] = pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )

        # 3. Suppression des valeurs manquantes
        df = df.dropna(
            subset=[
                "code_station",
                "resultat",
                "latitude",
                "longitude"
            ]
        )

        # 4. Concentrations positives ou nulles
        df = df[df["resultat"] >= 0].copy()

        # 5. Vérification des coordonnées
        df = df[
            df["latitude"].between(-90, 90)
            & df["longitude"].between(-180, 180)
        ].copy()

        # 6. Année du prélèvement
        df["annee"] = pd.to_datetime(
            df["date_prelevement"],
            errors="coerce"
        ).dt.year

        df = df[df["annee"] == annee].copy()

        # 7. Agrégation annuelle par station
        annuel = df.groupby(
            ["code_station", "annee"],
            as_index=False
        ).agg(
            concentration_moyenne=("resultat", "mean"),
            concentration_mediane=("resultat", "median"),
            nombre_mesures=("resultat", "size"),
            latitude=("latitude", "median"),
            longitude=("longitude", "median")
        )

        annuel["polluant"] = polluant
        annuel["unite"] = unite

        resultats.append(annuel)

        print(
            f"{polluant} {annee} : "
            f"{observations_initiales} mesures brutes, "
            f"{len(df)} mesures conservées, "
            f"{len(annuel)} stations"
        )

# 8. Fusion de toutes les années et polluants
dataset = pd.concat(resultats, ignore_index=True)

colonnes = [
    "code_station",
    "annee",
    "polluant",
    "concentration_moyenne",
    "concentration_mediane",
    "nombre_mesures",
    "unite",
    "latitude",
    "longitude"
]

dataset = dataset[colonnes]

# 9. Vérification des doublons
cles = ["code_station", "annee", "polluant"]

assert not dataset.duplicated(cles).any(), (
    "Doublons station-année-polluant détectés"
)

# 10. Sauvegarde dans un nouveau fichier
chemin = SORTIE / "qualite_eau_annuelle_2015_2024.csv"

dataset.to_csv(chemin, index=False)

print("\n=== RÉSULTATS FINAUX ===")
print("Observations annuelles :", len(dataset))
print("Stations distinctes :", dataset["code_station"].nunique())
print("Période :", dataset["annee"].min(), "-", dataset["annee"].max())

print("\nObservations par année :")
print(dataset["annee"].value_counts().sort_index())

print("\nObservations par polluant :")
print(dataset["polluant"].value_counts())

print("\nFichier créé :", chemin)
