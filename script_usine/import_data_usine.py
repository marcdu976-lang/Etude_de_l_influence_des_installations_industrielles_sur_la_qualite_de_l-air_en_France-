from pathlib import Path
import zipfile

import pandas as pd
import requests

URL_IREP = f"https://files.georisques.fr/irep/2024.zip"

DOSSIER = Path("data") 
ZIP_LOCAL = DOSSIER / f"2024.zip"


if not ZIP_LOCAL.exists():
    print(f"Téléchargement de {URL_IREP} ...")
    ZIP_LOCAL.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(URL_IREP, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(ZIP_LOCAL, "wb") as f:
            for morceau in r.iter_content(chunk_size=1024 * 1024):
                f.write(morceau)
else:
    print(f"Archive déjà présente : {ZIP_LOCAL}")

# 2. Extraction (une seule fois) : les CSV sont mis à plat dans DOSSIER
if not any(DOSSIER.glob("*.csv")):
    with zipfile.ZipFile(ZIP_LOCAL) as zf:
        for membre in zf.infolist():
            if membre.filename.lower().endswith(".csv"):
                cible = DOSSIER / Path(membre.filename).name
                cible.write_bytes(zf.read(membre))
    print(f"CSV extraits dans {DOSSIER.resolve()}")

