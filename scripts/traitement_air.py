from pathlib import Path

import pandas as pd


def charger_air(chemin):
    """Charge les données annuelles brutes de qualité de l'air."""
    return pd.read_csv(
        chemin,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype={"code site": str}
    )


def nettoyer_air(df, annee_debut=2015, annee_fin=2024):
    """Sélectionne les observations valides sur la période étudiée."""
    df = df.copy()

    df["annee"] = pd.to_datetime(
        df["Date de début"], errors="coerce"
    ).dt.year

    df = df[df["annee"].between(annee_debut, annee_fin)].copy()

    df["validité"] = pd.to_numeric(
        df["validité"], errors="coerce"
    )
    df = df[df["validité"] == 1].copy()

    df["valeur"] = pd.to_numeric(
        df["valeur"], errors="coerce"
    )
    df = df[
        df["valeur"].notna() & (df["valeur"] >= 0)
    ].copy()

    return df


def harmoniser_air(df):
    """Harmonise les unités, les coordonnées et les noms de colonnes."""
    df = df.copy()

    unites = {
        "µg-m3": "µg/m3",
        "µg/m3": "µg/m3",
        "microg/m3": "µg/m3",
        "ng-m3": "ng/m3",
        "ng/m3": "ng/m3"
    }

    df["unite"] = df["unité de mesure"].map(unites)

    if df["unite"].isna().any():
        raise ValueError("Certaines unités ne sont pas reconnues")

    df["latitude"] = pd.to_numeric(
        df["Latitude"], errors="coerce"
    )
    df["longitude"] = pd.to_numeric(
        df["Longitude"], errors="coerce"
    )

    df = df[
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    ].copy()

    colonnes = {
        "code site": "code_station",
        "nom site": "nom_station",
        "annee": "annee",
        "Polluant": "polluant",
        "valeur": "concentration_moyenne",
        "unite": "unite",
        "latitude": "latitude",
        "longitude": "longitude",
        "type d'influence": "type_influence",
        "type d'implantation": "type_implantation",
        "type d'évaluation": "type_evaluation",
        "code qualité": "code_qualite",
        "taux de saisie": "taux_saisie",
        "couverture temporelle": "couverture_temporelle",
        "couverture de données": "couverture_donnees"
    }

    df = df[list(colonnes)].rename(columns=colonnes)

    cles = ["code_station", "annee", "polluant"]

    assert not df.duplicated(cles).any(), (
        "Doublons station-année-polluant détectés"
    )

    return df


def construire_echantillons_air(df, seuil=75):
    """Construit les échantillons principal et de robustesse."""
    df = df.copy()

    df = df[
        df["type_evaluation"].astype(str)
        .str.strip().str.lower() == "mesures fixes"
    ].copy()

    df["couverture_temporelle"] = pd.to_numeric(
        df["couverture_temporelle"], errors="coerce"
    )

    df["couverture_manquante"] = (
        df["couverture_temporelle"].isna()
    )

    analyse = df[
        (df["couverture_temporelle"] >= seuil)
        | df["couverture_manquante"]
    ].copy()

    robustesse = df[
        df["couverture_temporelle"] >= seuil
    ].copy()

    return analyse, robustesse


def sauvegarder_air(df, chemin):
    """Exporte une base de données au format CSV."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
