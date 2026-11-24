from pathlib import Path

import pandas as pd


UNITES = {
    "nitrates": "mg(NO3)/L",
    "ammonium": "mg(NH4)/L",
    "orthophosphates": "mg(PO4)/L"
}


def charger_eau(dossier, polluant, annee):
    """Charge les mesures d'un polluant pour une année."""
    fichier = Path(dossier) / f"{polluant}_{annee}.csv"

    if not fichier.exists():
        raise FileNotFoundError(f"Fichier manquant : {fichier}")

    return pd.read_csv(
        fichier,
        dtype={"code_station": str},
        low_memory=False
    )


def nettoyer_eau(df, unite, annee):
    """Sélectionne les mesures valides et vérifie les coordonnées."""
    df = df.copy()

    df = df[
        (df["symbole_unite"] == unite)
        & (df["code_remarque"].astype(str) == "1")
        & (df["code_qualification"].astype(str) == "1")
    ].copy()

    for colonne in ["resultat", "latitude", "longitude"]:
        df[colonne] = pd.to_numeric(
            df[colonne], errors="coerce"
        )

    df = df.dropna(
        subset=[
            "code_station",
            "resultat",
            "latitude",
            "longitude"
        ]
    )

    df = df[df["resultat"] >= 0].copy()

    df = df[
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    ].copy()

    df["annee"] = pd.to_datetime(
        df["date_prelevement"], errors="coerce"
    ).dt.year

    df = df[df["annee"] == annee].copy()

    return df


def agreger_eau(df, polluant, unite):
    """Calcule les statistiques annuelles par station."""
    annuel = df.groupby(
        ["code_station", "annee"],
        as_index=False
    ).agg(
        concentration_moyenne=("resultat", "mean"),
        concentration_mediane=("resultat", "median"),
        nombre_mesures=("resultat", "size"),
        latitude=("latitude", "median"),
        longitude=("longitude", "median")
    )

    annuel["polluant"] = polluant
    annuel["unite"] = unite

    return annuel


def construire_base_eau(
    dossier,
    annee_debut=2015,
    annee_fin=2024
):
    """Construit la base annuelle pour tous les polluants."""
    resultats = []

    for polluant, unite in UNITES.items():
        for annee in range(annee_debut, annee_fin + 1):

            df = charger_eau(dossier, polluant, annee)
            observations_initiales = len(df)

            df_propre = nettoyer_eau(df, unite, annee)

            annuel = agreger_eau(
                df_propre, polluant, unite
            )

            resultats.append(annuel)

            print(
                f"{polluant} {annee} : "
                f"{observations_initiales} mesures brutes, "
                f"{len(df_propre)} mesures conservées, "
                f"{len(annuel)} stations"
            )

    dataset = pd.concat(resultats, ignore_index=True)

    colonnes = [
        "code_station",
        "annee",
        "polluant",
        "concentration_moyenne",
        "concentration_mediane",
        "nombre_mesures",
        "unite",
        "latitude",
        "longitude"
    ]

    dataset = dataset[colonnes]

    cles = ["code_station", "annee", "polluant"]

    assert not dataset.duplicated(cles).any(), (
        "Doublons station-année-polluant détectés"
    )

    return dataset


def construire_echantillon_eau(df, min_mesures=4):
    """Retient les observations suffisamment documentées."""
    return df.loc[
        df["nombre_mesures"] >= min_mesures
    ].copy()


def sauvegarder_eau(df, chemin):
    """Exporte une base de données au format CSV."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
