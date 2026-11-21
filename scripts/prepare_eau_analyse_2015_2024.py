from pathlib import Path

import pandas as pd

ENTREE = Path("data/processed/qualite_eau_annuelle_2015_2024.csv")
SORTIE = Path("data/processed/qualite_eau_analyse_2015_2024.csv")


def main():
    df = pd.read_csv(ENTREE, dtype={"code_station": "string"})

    analyse = df.loc[df["nombre_mesures"] >= 4].copy()

    print("Observations initiales :", len(df))
    print("Observations retenues :", len(analyse))
    print("Observations exclues :", len(df) - len(analyse))

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    analyse.to_csv(SORTIE, index=False)

    print("Fichier créé :", SORTIE)


if __name__ == "__main__":
    main()
