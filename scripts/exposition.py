from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree


RAYON_TERRE_KM = 6371.0
RAYONS_KM = (5, 10, 20)


def filtrer_coordonnees(df):
    """Conserve les coordonnées géographiques valides."""
    return df.loc[
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    ].copy()


def preparer_stations_irep(df, milieu):
    """Prépare les stations-années pour le calcul IREP."""
    colonnes = [
        "code_station",
        "annee",
        "latitude",
        "longitude"
    ]

    stations = df[colonnes].copy()

    if milieu == "Air":
        stations = stations.drop_duplicates()

    elif milieu == "Eau (direct)":
        stations = stations.drop_duplicates(
            subset=["code_station", "annee"]
        )

    else:
        raise ValueError(f"Milieu non reconnu : {milieu}")

    stations = stations.dropna(
        subset=["latitude", "longitude"]
    )

    return stations


def preparer_industries_irep(irep, milieu):
    """Sélectionne les établissements déclarant dans le milieu étudié."""
    industries = irep.loc[
        (irep["milieu"] == milieu)
        & irep["position_france"].eq(True)
        & irep["identifiant"].notna()
    ].copy()

    industries = industries[
        ["annee", "identifiant", "latitude", "longitude"]
    ].drop_duplicates(
        subset=["annee", "identifiant"]
    )

    industries = industries.dropna(
        subset=["latitude", "longitude"]
    )

    return industries


def preparer_stations_icpe(df):
    """Prépare les stations pour le calcul statique ICPE."""
    stations = df[
        ["code_station", "latitude", "longitude"]
    ].drop_duplicates(
        subset=["code_station"]
    ).copy()

    return filtrer_coordonnees(stations)


def preparer_industries_icpe(icpe):
    """Sélectionne les installations industrielles ICPE."""
    industries = icpe.loc[
        (icpe["industrie"] == 1)
        & icpe["code_aiot"].notna()
    ].copy()

    industries = filtrer_coordonnees(industries)

    industries = industries.drop_duplicates(
        subset=["code_aiot"]
    )

    return industries


def compter_installations(
    stations,
    industries,
    prefixe,
    rayons=RAYONS_KM
):
    """Compte les installations autour de chaque station."""
    stations = filtrer_coordonnees(stations)
    industries = filtrer_coordonnees(industries)

    for rayon in rayons:
        stations[f"{prefixe}_{rayon}km"] = 0

    if stations.empty or industries.empty:
        return stations

    coords_industries = np.radians(
        industries[
            ["latitude", "longitude"]
        ].to_numpy()
    )

    coords_stations = np.radians(
        stations[
            ["latitude", "longitude"]
        ].to_numpy()
    )

    arbre = BallTree(
        coords_industries,
        metric="haversine"
    )

    for rayon in rayons:

        voisins = arbre.query_radius(
            coords_stations,
            r=rayon / RAYON_TERRE_KM,
            count_only=True
        )

        stations[f"{prefixe}_{rayon}km"] = voisins

    return stations


def verifier_rayons(
    df,
    prefixe,
    rayons=RAYONS_KM,
    exiger_complet=False
):
    """Vérifie la cohérence des comptages entre les rayons."""
    colonnes = [
        f"{prefixe}_{rayon}km"
        for rayon in sorted(rayons)
    ]

    if exiger_complet:
        assert df[colonnes].notna().all().all(), (
            "Certaines observations sont sans exposition"
        )

    valides = df.dropna(subset=colonnes)

    for colonne in colonnes:
        assert valides[colonne].ge(0).all()

    for petite, grande in zip(
        colonnes[:-1], colonnes[1:]
    ):
        assert (
            valides[petite] <= valides[grande]
        ).all(), "Incohérence dans les rayons"


def calculer_exposition_irep(
    df,
    irep,
    milieu,
    rayons=RAYONS_KM
):
    """Calcule les indicateurs IREP pour chaque station-année."""
    prefixes = {
        "Air": "nb_industries",
        "Eau (direct)": "nb_irep_eau"
    }

    if milieu not in prefixes:
        raise ValueError(f"Milieu non reconnu : {milieu}")

    prefixe = prefixes[milieu]

    stations = preparer_stations_irep(df, milieu)

    industries = preparer_industries_irep(
        irep, milieu
    )

    resultats = []

    for annee in sorted(stations["annee"].unique()):

        stations_annee = stations.loc[
            stations["annee"] == annee
        ].copy()

        industries_annee = industries.loc[
            industries["annee"] == annee
        ].copy()

        exposition_annee = compter_installations(
            stations_annee,
            industries_annee,
            prefixe,
            rayons
        )

        resultats.append(exposition_annee)

        print(
            f"Année {annee} : "
            f"{len(exposition_annee)} stations traitées"
        )

    exposition = pd.concat(
        resultats,
        ignore_index=True
    )

    assert not exposition.duplicated(
        ["code_station", "annee"]
    ).any()

    verifier_rayons(
        exposition,
        prefixe,
        rayons
    )

    return exposition


def calculer_exposition_icpe(
    df,
    icpe,
    rayons=RAYONS_KM
):
    """Calcule les indicateurs ICPE pour chaque station."""
    stations = preparer_stations_icpe(df)

    industries = preparer_industries_icpe(icpe)

    exposition = compter_installations(
        stations,
        industries,
        "nb_icpe",
        rayons
    )

    assert not exposition.duplicated(
        ["code_station"]
    ).any()

    verifier_rayons(
        exposition,
        "nb_icpe",
        rayons
    )

    return exposition


def fusionner_exposition(
    df,
    exposition,
    prefixe,
    cles,
    rayons=RAYONS_KM,
    exiger_complet=False
):
    """Ajoute les indicateurs d'exposition à une base."""
    colonnes = list(cles) + [
        f"{prefixe}_{rayon}km"
        for rayon in rayons
    ]

    base = df.merge(
        exposition[colonnes],
        on=list(cles),
        how="left",
        validate="many_to_one"
    )

    assert len(base) == len(df)

    verifier_rayons(
        base,
        prefixe,
        rayons,
        exiger_complet=exiger_complet
    )

    return base


def ajouter_exposition_irep(
    df,
    irep,
    milieu,
    rayons=RAYONS_KM
):
    """Calcule et ajoute les indicateurs IREP."""
    exposition = calculer_exposition_irep(
        df,
        irep,
        milieu,
        rayons
    )

    prefixe = (
        "nb_industries"
        if milieu == "Air"
        else "nb_irep_eau"
    )

    return fusionner_exposition(
        df,
        exposition,
        prefixe,
        ["code_station", "annee"],
        rayons
    )


def ajouter_exposition_icpe(
    df,
    icpe,
    rayons=RAYONS_KM
):
    """Calcule et ajoute les indicateurs ICPE."""
    exposition = calculer_exposition_icpe(
        df,
        icpe,
        rayons
    )

    return fusionner_exposition(
        df,
        exposition,
        "nb_icpe",
        ["code_station"],
        rayons,
        exiger_complet=True
    )


def sauvegarder_exposition(df, chemin):
    """Exporte une base enrichie avec les indicateurs."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
