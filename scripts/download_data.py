from pathlib import Path

import requests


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
