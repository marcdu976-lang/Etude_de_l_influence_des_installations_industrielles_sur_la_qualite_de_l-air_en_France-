
import pandas as pd
from pathlib import Path

DOSSIER = Path("data/raw/eau")
SORTIE = Path("data/processed")
SORTIE.mkdir(parents=True, exist_ok=True)

UNITES = {
    "nitrates": "mg(NO3)/L",
    "ammonium": "mg(NH4)/L",
    "orthophosphates": "mg(PO4)/L"
}

resultats = []

for polluant, unite in UNITES.items():
    for annee in range(2018, 2025):
        fichier = DOSSIER / f"{polluant}_{annee}.csv"

        df = pd.read_csv(
            fichier,
            dtype={"code_station": str},
            low_memory=False
        )

        # Filtrage des mesures
        df = df[
            (df["symbole_unite"] == unite)
            & (df["code_remarque"].astype(str) == "1")
            & (df["code_qualification"].astype(str) == "1")
        ].copy()

        df["resultat"] = pd.to_numeric(
            df["resultat"], errors="coerce"
        )

        df = df.dropna(
            subset=["resultat", "latitude", "longitude"]
        )

        df = df[df["resultat"] >= 0]

        # Année issue de la date réelle du prélèvement
        df["annee"] = pd.to_datetime(
            df["date_prelevement"], errors="coerce"
        ).dt.year

        df = df[df["annee"] == annee]

        # Moyenne annuelle par station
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
            f"{len(annuel)} stations"
        )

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

chemin = SORTIE / "qualite_eau_annuelle.csv"
dataset.to_csv(chemin, index=False)

print("\nDataset final créé :", chemin)
print("Nombre de lignes :", len(dataset))
print("Nombre de stations :", dataset["code_station"].nunique())
print("Période :", dataset["annee"].min(), "-", dataset["annee"].max())
