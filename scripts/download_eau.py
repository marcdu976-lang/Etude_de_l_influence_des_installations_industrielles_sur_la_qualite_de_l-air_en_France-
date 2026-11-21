
import time
from datetime import timedelta
from pathlib import Path

import pandas as pd
import requests

URL = "https://hubeau.eaufrance.fr/api/v2/qualite_rivieres/analyse_pc"

DOSSIER = Path("data/raw/eau")
DOSSIER.mkdir(parents=True, exist_ok=True)

POLLUANTS = {
    "nitrates": "1340",
    "ammonium": "1335",
    "orthophosphates": "1433"
}

ANNEES = range(2015, 2025)

COLONNES = [
    "code_analyse",
    "code_station",
    "libelle_station",
    "date_prelevement",
    "code_parametre",
    "libelle_parametre",
    "resultat",
    "symbole_unite",
    "code_remarque",
    "code_qualification",
    "latitude",
    "longitude"
]


def telecharger_periode(code, debut, fin):
    observations = []

    params = {
        "code_parametre": code,
        "date_debut_prelevement": debut.strftime("%Y-%m-%d"),
        "date_fin_prelevement": fin.strftime("%Y-%m-%d"),
        "size": 1000
    }

    url = URL

    while url:
        for tentative in range(3):
            try:
                response = requests.get(
                    url,
                    params=params,
                    timeout=60
                )
                response.raise_for_status()
                break
            except requests.RequestException:
                if tentative == 2:
                    raise
                time.sleep(3 * (tentative + 1))

        contenu = response.json()
        observations.extend(contenu.get("data", []))

        url = contenu.get("next")
        params = None

    return observations


for nom, code in POLLUANTS.items():
    for annee in ANNEES:
        fichier = DOSSIER / f"{nom}_{annee}.csv"

        if fichier.exists():
            print(f"Déjà téléchargé : {fichier}")
            continue

        print(f"\nTéléchargement : {nom} - {annee}")

        debut = pd.Timestamp(f"{annee}-01-01")
        fin_annee = pd.Timestamp(f"{annee}-12-31")

        donnees = []

        while debut <= fin_annee:
            fin = min(
                debut + timedelta(days=6),
                fin_annee
            )

            observations = telecharger_periode(
                code, debut, fin
            )

            # Un total exactement égal à 5000 est suspect
            if len(observations) >= 5000:
                raise RuntimeError(
                    f"Période potentiellement plafonnée : "
                    f"{nom}, {debut.date()} - {fin.date()}"
                )

            donnees.extend(observations)

            print(
                f"  {debut.date()} - {fin.date()} : "
                f"{len(observations)} observations"
            )

            debut = fin + timedelta(days=1)
            time.sleep(0.2)

        df = pd.DataFrame(donnees)
        df = df.reindex(columns=COLONNES)

        if "code_analyse" in df.columns:
            df = df.drop_duplicates(subset=["code_analyse"])

        df.to_csv(fichier, index=False)

        print(
            f"Terminé : {fichier} "
            f"({len(df)} observations)"
        )
