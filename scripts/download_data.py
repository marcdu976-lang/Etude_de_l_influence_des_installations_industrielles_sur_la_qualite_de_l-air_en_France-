import time
from datetime import timedelta
from pathlib import Path

import pandas as pd
import requests


URL_EAU = (
    "https://hubeau.eaufrance.fr/api/v2/"
    "qualite_rivieres/analyse_pc"
)

POLLUANTS_EAU = {
    "nitrates": "1340",
    "ammonium": "1335",
    "orthophosphates": "1433"
}

COLONNES_EAU = [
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
    """Télécharge les observations sur une période donnée."""
    observations = []

    params = {
        "code_parametre": code,
        "date_debut_prelevement": debut.strftime("%Y-%m-%d"),
        "date_fin_prelevement": fin.strftime("%Y-%m-%d"),
        "size": 1000
    }

    url = URL_EAU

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

        observations.extend(
            contenu.get("data", [])
        )

        url = contenu.get("next")
        params = None

    return observations


def telecharger_eau_annuelle(nom, code, annee):
    """Télécharge les données annuelles d'un polluant."""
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

    df = df.reindex(columns=COLONNES_EAU)

    df = df.drop_duplicates(
        subset=["code_analyse"]
    )

    return df


def telecharger_eau(
    dossier="data/raw/eau",
    annee_debut=2015,
    annee_fin=2024,
    polluants=None
):
    """Télécharge les données manquantes de qualité de l'eau."""
    dossier = Path(dossier)

    dossier.mkdir(
        parents=True,
        exist_ok=True
    )

    if polluants is None:
        polluants = POLLUANTS_EAU

    fichiers = []

    for nom, code in polluants.items():

        for annee in range(
            annee_debut, annee_fin + 1
        ):

            fichier = dossier / f"{nom}_{annee}.csv"

            if fichier.exists():

                print(f"Déjà téléchargé : {fichier}")

                fichiers.append(fichier)

                continue

            print(
                f"\nTéléchargement : {nom} - {annee}"
            )

            df = telecharger_eau_annuelle(
                nom, code, annee
            )

            df.to_csv(
                fichier,
                index=False
            )

            fichiers.append(fichier)

            print(
                f"Terminé : {fichier} "
                f"({len(df)} observations)"
            )

    return fichiers


def telecharger_irep(
    dossier="data/raw/irep",
    annee_debut=2015,
    annee_fin=2024
):
    """Télécharge et extrait les données IREP manquantes."""
    import zipfile
    import shutil
    from tempfile import TemporaryDirectory

    dossier = Path(dossier)
    fichiers_requis = [
        "etablissements.csv",
        "emissions.csv"
    ]

    dossiers = []

    for annee in range(annee_debut, annee_fin + 1):

        destination = dossier / str(annee) / str(annee)

        if all(
            (destination / nom).is_file()
            and (destination / nom).stat().st_size > 0
            for nom in fichiers_requis
        ):
            print(f"{annee} : données déjà disponibles")
            dossiers.append(destination)
            continue

        url = f"https://files.georisques.fr/irep/{annee}.zip"

        print(f"{annee} : téléchargement en cours...")

        with TemporaryDirectory() as tmp:

            archive = Path(tmp) / f"{annee}.zip"

            with requests.get(
                url,
                stream=True,
                timeout=120
            ) as response:

                response.raise_for_status()

                with archive.open("wb") as fichier:
                    for morceau in response.iter_content(
                        chunk_size=1024 * 1024
                    ):
                        fichier.write(morceau)

            with zipfile.ZipFile(archive) as zf:

                membres = {
                    Path(m).name: m
                    for m in zf.namelist()
                    if m.lower().endswith(".csv")
                }

                for nom in fichiers_requis:
                    if nom not in membres:
                        raise ValueError(
                            f"{annee} : fichier absent : {nom}"
                        )

                destination.mkdir(
                    parents=True,
                    exist_ok=True
                )

                for nom, membre in membres.items():

                    cible = destination / nom

                    if cible.exists():
                        continue

                    temporaire = destination / (nom + ".part")

                    with zf.open(membre) as source:
                        with temporaire.open("wb") as sortie:
                            shutil.copyfileobj(source, sortie)

                    temporaire.replace(cible)

        dossiers.append(destination)

        print(f"{annee} : téléchargement terminé")

    return dossiers
