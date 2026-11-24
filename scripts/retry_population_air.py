import time
from pathlib import Path

import pandas as pd
import requests

p = Path("data/processed/stations_air_communes.csv")

df = pd.read_csv(
    p,
    dtype={"code_commune": str}
)

# Sauvegarde de sécurité
backup = p.with_name("stations_air_communes_backup.csv")

if not backup.exists():
    df.to_csv(backup, index=False)

indices = df.index[df["statut"] == "erreur_api"]

print(f"Stations à récupérer : {len(indices)}")

session = requests.Session()

for i in indices:

    station = df.loc[i]

    print(f"\nStation : {station['code_station']}")

    for tentative in range(1, 4):

        try:
            reponse = session.get(
                "https://geo.api.gouv.fr/communes",
                params={
                    "lat": station["latitude"],
                    "lon": station["longitude"],
                    "fields": "code,nom,surface"
                },
                timeout=30
            )

            reponse.raise_for_status()
            communes = reponse.json()

            if len(communes) == 1:

                commune = communes[0]
                surface = commune.get("surface")

                df.loc[i, "code_commune"] = commune["code"]
                df.loc[i, "nom_commune"] = commune["nom"]

                df.loc[i, "superficie_km2"] = (
                    surface / 100
                    if surface is not None else None
                )

                df.loc[i, "statut"] = "ok"

                print(
                    f"Succès : {commune['nom']} "
                    f"({commune['code']})"
                )

            elif len(communes) == 0:
                df.loc[i, "statut"] = "non_trouvee"
                print("Commune non trouvée")

            else:
                df.loc[i, "statut"] = "ambigu"
                print("Plusieurs communes trouvées")

            break

        except (requests.RequestException, ValueError) as e:

            print(f"Tentative {tentative}/3 : {e}")
            time.sleep(3 * tentative)

    # Sauvegarde progressive après chaque station
    df.to_csv(p, index=False)

    time.sleep(0.5)

print("\n=== BILAN FINAL ===")
print(df["statut"].value_counts())

print("\n=== TAUX DE RÉUSSITE ===")
print(f"{100 * df['statut'].eq('ok').mean():.2f} %")

print("\n=== VALEURS MANQUANTES ===")
print(df.isna().sum())

print("\n=== COMMUNES DISTINCTES ===")
print(df["code_commune"].nunique())

print("\n=== STATIONS NON RÉSOLUES ===")
print(df.loc[df["statut"] != "ok"].to_string(index=False))
