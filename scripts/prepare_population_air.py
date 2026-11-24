import time
from pathlib import Path

import pandas as pd
import requests

# Chargement de la base air
df_air = pd.read_csv(
    "data/processed/base_air_irep_icpe_2015_2024.csv"
)

# Identification des stations distinctes
stations = df_air[
    ["code_station", "latitude", "longitude"]
].drop_duplicates().dropna()

print(f"Nombre de stations : {len(stations)}")

resultats = []

session = requests.Session()

for i, station in enumerate(
    stations.itertuples(index=False), 1
):

    resultat = {
        "code_station": station.code_station,
        "latitude": station.latitude,
        "longitude": station.longitude,
        "code_commune": None,
        "nom_commune": None,
        "superficie_km2": None,
        "statut": "non_trouvee"
    }

    try:
        reponse = session.get(
            "https://geo.api.gouv.fr/communes",
            params={
                "lat": station.latitude,
                "lon": station.longitude,
                "fields": "code,nom,surface"
            },
            timeout=30
        )

        reponse.raise_for_status()
        communes = reponse.json()

        if len(communes) == 1:

            commune = communes[0]
            surface = commune.get("surface")

            resultat.update({
                "code_commune": commune["code"],
                "nom_commune": commune["nom"],
                "superficie_km2": (
                    surface / 100
                    if surface is not None else None
                ),
                "statut": "ok"
            })

        elif len(communes) > 1:
            resultat["statut"] = "ambigu"

    except (requests.RequestException, ValueError) as e:
        resultat["statut"] = "erreur_api"
        print(f"Erreur pour {station.code_station} : {e}")

    resultats.append(resultat)

    if i % 50 == 0 or i == len(stations):
        print(f"Progression : {i}/{len(stations)}")

    time.sleep(0.2)

df_communes = pd.DataFrame(resultats)

# Sauvegarde
sortie = Path("data/processed/stations_air_communes.csv")

df_communes.to_csv(sortie, index=False)

print("\n=== BILAN ===")
print(df_communes["statut"].value_counts())

print("\n=== APERÇU ===")
print(df_communes.head().to_string(index=False))

print("\n=== VALEURS MANQUANTES ===")
print(df_communes.isna().sum())

print("\n=== NOMBRE DE COMMUNES DISTINCTES ===")
print(df_communes["code_commune"].nunique())

print(f"\nFichier sauvegardé : {sortie}")
