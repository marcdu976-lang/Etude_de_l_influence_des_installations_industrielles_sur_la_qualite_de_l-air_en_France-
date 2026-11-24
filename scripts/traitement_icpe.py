from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer


def charger_icpe(chemin):
    """Charge les données brutes des installations ICPE."""
    return pd.read_csv(
        chemin,
        encoding="utf-8-sig",
        dtype={
            "code_aiot": str,
            "cd_insee": str,
            "num_dep": str,
            "num_siret": str
        },
        low_memory=False
    )


def nettoyer_icpe(df):
    """Sélectionne les variables utiles et nettoie les coordonnées."""
    colonnes = [
        "code_aiot", "nom_ets", "cd_insee",
        "num_dep", "commune", "code_naf",
        "lib_naf", "cd_regime", "lib_regime",
        "industrie", "ied", "seveso",
        "lib_seveso", "x", "y", "code_epsg"
    ]

    df = df[colonnes].copy()

    for col in ["x", "y", "code_epsg"]:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    df = df.dropna(
        subset=["x", "y", "code_epsg"]
    ).copy()

    return df


def convertir_coordonnees_icpe(df):
    """Convertit les coordonnées des installations en WGS84."""
    df = df.copy()

    df["longitude"] = np.nan
    df["latitude"] = np.nan

    for epsg in df["code_epsg"].unique():

        masque = df["code_epsg"] == epsg

        transformer = Transformer.from_crs(
            f"EPSG:{int(epsg)}",
            "EPSG:4326",
            always_xy=True
        )

        lon, lat = transformer.transform(
            df.loc[masque, "x"].to_numpy(),
            df.loc[masque, "y"].to_numpy()
        )

        df.loc[masque, "longitude"] = lon
        df.loc[masque, "latitude"] = lat

    return df


def valider_icpe(df):
    """Supprime les coordonnées invalides et les doublons."""
    df = df.copy()

    valides = (
        np.isfinite(df["longitude"])
        & np.isfinite(df["latitude"])
        & df["longitude"].between(-180, 180)
        & df["latitude"].between(-90, 90)
    )

    print("Coordonnées invalides :", (~valides).sum())

    df = df.loc[valides].copy()

    coordonnees_aberrantes = df["latitude"] < -60

    print(
        "Coordonnées aberrantes :",
        coordonnees_aberrantes.sum()
    )

    df = df.loc[~coordonnees_aberrantes].copy()

    df = df.drop_duplicates(subset="code_aiot")

    return df


def sauvegarder_icpe(df, chemin):
    """Exporte la base des installations ICPE."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
