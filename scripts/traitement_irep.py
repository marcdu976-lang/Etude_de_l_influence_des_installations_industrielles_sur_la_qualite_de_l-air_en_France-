from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer


EPSG_VALIDES = [4326, 2154, 27572, 3727, 4559]

ZONES_FRANCE = [
    (-6, 10, 41, 52),       # Métropole et Corse
    (-62, -60, 14, 17),     # Guadeloupe
    (-62, -60, 13, 15),     # Martinique
    (-55, -51, 2, 6),       # Guyane
    (55, 56, -22, -20),     # La Réunion
    (44, 46, -14, -12)      # Mayotte
]


def charger_irep(dossier, annee_debut=2015, annee_fin=2024):
    """Charge les établissements et émissions IREP."""
    dossier = Path(dossier)

    liste_etablissements = []
    liste_emissions = []

    for annee in range(annee_debut, annee_fin + 1):

        chemin = dossier / str(annee) / str(annee)

        etab = pd.read_csv(
            chemin / "etablissements.csv",
            sep=None,
            engine="python",
            encoding="utf-8-sig",
            dtype=str
        )

        em = pd.read_csv(
            chemin / "emissions.csv",
            sep=None,
            engine="python",
            encoding="utf-8-sig",
            dtype=str
        )

        etab["annee"] = annee
        em["annee"] = annee

        liste_etablissements.append(etab)
        liste_emissions.append(em)

        print(
            f"{annee} : {len(etab)} établissements, "
            f"{len(em)} émissions"
        )

    etablissements = pd.concat(
        liste_etablissements, ignore_index=True
    )

    emissions = pd.concat(
        liste_emissions, ignore_index=True
    )

    return etablissements, emissions


def convertir_coordonnees_irep(etablissements):
    """Convertit les coordonnées géographiques en WGS84."""
    etablissements = etablissements.copy()

    etablissements["x_original"] = pd.to_numeric(
        etablissements["coordonnees_x"], errors="coerce"
    )

    etablissements["y_original"] = pd.to_numeric(
        etablissements["coordonnees_y"], errors="coerce"
    )

    etablissements["epsg_original"] = pd.to_numeric(
        etablissements["code_epsg"], errors="coerce"
    )

    etablissements["longitude"] = np.nan
    etablissements["latitude"] = np.nan

    for epsg in EPSG_VALIDES:

        masque = (
            (etablissements["epsg_original"] == epsg)
            & etablissements["x_original"].notna()
            & etablissements["y_original"].notna()
        )

        if masque.sum() == 0:
            continue

        transformer = Transformer.from_crs(
            f"EPSG:{epsg}",
            "EPSG:4326",
            always_xy=True
        )

        x = etablissements.loc[
            masque, "x_original"
        ].to_numpy()

        y = etablissements.loc[
            masque, "y_original"
        ].to_numpy()

        lon, lat = transformer.transform(x, y)

        etablissements.loc[masque, "longitude"] = lon
        etablissements.loc[masque, "latitude"] = lat

    etablissements["coordonnees_valides"] = (
        np.isfinite(etablissements["longitude"])
        & np.isfinite(etablissements["latitude"])
        & etablissements["longitude"].between(-180, 180)
        & etablissements["latitude"].between(-90, 90)
    )

    return etablissements


def valider_positions_irep(etablissements):
    """Identifie les positions plausibles en France."""
    etablissements = etablissements.copy()

    etablissements["position_france"] = False

    for lon_min, lon_max, lat_min, lat_max in ZONES_FRANCE:

        masque = (
            etablissements["longitude"].between(
                lon_min, lon_max
            )
            & etablissements["latitude"].between(
                lat_min, lat_max
            )
        )

        etablissements.loc[
            masque, "position_france"
        ] = True

    return etablissements


def nettoyer_emissions_irep(emissions):
    """Nettoie les quantités et unités des émissions."""
    emissions = emissions.copy()

    emissions["identifiant"] = (
        emissions["identifiant"]
        .astype("string")
        .str.strip()
    )

    emissions["quantite_originale"] = emissions["quantite"]

    emissions["sous_seuil"] = (
        emissions["quantite"]
        .astype("string")
        .str.strip()
        .eq("< seuil")
        .fillna(False)
    )

    emissions["quantite_kg_an"] = pd.to_numeric(
        emissions["quantite"]
        .astype("string")
        .str.strip()
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    emissions["unite_kg_an"] = (
        emissions["unite"]
        .astype("string")
        .str.strip()
        .eq("kg/an")
        .fillna(False)
    )

    emissions.loc[
        ~emissions["unite_kg_an"],
        "quantite_kg_an"
    ] = np.nan

    emissions["quantite_numerique"] = (
        emissions["quantite_kg_an"].notna()
    )

    emissions["quantite_non_renseignee"] = (
        ~emissions["sous_seuil"]
        & ~emissions["quantite_numerique"]
    )

    return emissions


def verifier_identifiants_irep(etablissements, emissions):
    """Contrôle les identifiants et leurs correspondances."""
    etablissements = etablissements.copy()
    emissions = emissions.copy()

    etablissements["identifiant"] = (
        etablissements["identifiant"]
        .astype("string")
        .str.strip()
    )

    etablissements["numero_siret"] = (
        etablissements["numero_siret"]
        .astype("string")
        .str.strip()
    )

    for df in [etablissements, emissions]:
        df["identifiant"] = (
            df["identifiant"]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    etablissements["id_manquant"] = (
        etablissements["identifiant"].isna()
    )

    emissions["id_manquant"] = (
        emissions["identifiant"].isna()
    )

    etablissements["id_duplique"] = (
        etablissements["identifiant"].notna()
        & etablissements.duplicated(
            subset=["annee", "identifiant"],
            keep=False
        )
    )

    cles_etablissements = pd.MultiIndex.from_frame(
        etablissements.loc[
            ~etablissements["id_manquant"],
            ["annee", "identifiant"]
        ]
    )

    cles_emissions = pd.MultiIndex.from_frame(
        emissions[["annee", "identifiant"]]
    )

    emissions["etablissement_trouve"] = (
        ~emissions["id_manquant"]
        & cles_emissions.isin(cles_etablissements)
    )

    return etablissements, emissions


def fusionner_irep(etablissements, emissions):
    """Associe les émissions aux coordonnées des établissements."""
    colonnes_geo = [
        "annee",
        "identifiant",
        "longitude",
        "latitude",
        "position_france"
    ]

    etablissements_geo = etablissements.loc[
        etablissements["identifiant"].notna(),
        colonnes_geo
    ].copy()

    assert not etablissements_geo.duplicated(
        ["annee", "identifiant"]
    ).any(), "Doublons dans les identifiants"

    emissions_avec_id = emissions.loc[
        emissions["identifiant"].notna()
    ].copy()

    emissions_sans_id = emissions.loc[
        emissions["identifiant"].isna()
    ].copy()

    emissions_avec_id = emissions_avec_id.merge(
        etablissements_geo,
        on=["annee", "identifiant"],
        how="left",
        validate="many_to_one"
    )

    emissions_finales = pd.concat(
        [emissions_avec_id, emissions_sans_id],
        ignore_index=True
    )

    emissions_finales = emissions_finales.sort_index()

    emissions_finales["position_france"] = (
        emissions_finales["position_france"]
        .fillna(False)
        .astype(bool)
    )

    assert len(emissions_finales) == len(emissions), (
        "Le nombre de lignes a changé après la fusion"
    )

    return emissions_finales


def sauvegarder_irep(df, chemin):
    """Exporte une base IREP au format CSV."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
