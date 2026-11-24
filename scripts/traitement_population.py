from pathlib import Path
import time

import numpy as np
import pandas as pd
import requests


def charger_population(chemin):
    """Charge les données démographiques communales."""
    return pd.read_csv(
        chemin,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype={
            "DCOE_C_CODE": str,
            "DDEP_C_CODE": str,
            "DREG_C_CODE": str,
            "EPCI_CODE": str
        }
    )


def preparer_population(df, annee_debut=2015, annee_fin=2024):
    """Prépare les populations communales annuelles."""
    df = df.copy()

    df["ANNEE_POPULATION"] = pd.to_numeric(
        df["ANNEE_POPULATION"], errors="coerce"
    )

    df = df[
        df["ANNEE_POPULATION"].between(
            annee_debut, annee_fin
        )
    ].copy()

    df = df.rename(columns={
        "DCOE_C_CODE": "code_commune",
        "ANNEE_POPULATION": "annee",
        "ANNEE_TERRITOIRE": "annee_territoire",
        "DCOE_N_POP": "population",
        "DDEP_C_CODE": "code_departement",
        "DREG_C_CODE": "code_region",
        "EPCI_CODE": "code_epci",
        "STATUT_POPULATION": "statut_population"
    })

    df["population"] = pd.to_numeric(
        df["population"], errors="coerce"
    )

    assert not df.duplicated(
        ["code_commune", "annee"]
    ).any()

    assert df["population"].notna().all()
    assert df["population"].ge(0).all()

    colonnes = [
        "code_commune",
        "annee",
        "population",
        "annee_territoire",
        "statut_population",
        "code_departement",
        "code_region",
        "code_epci"
    ]

    return df[colonnes].copy()


def preparer_population_air(df_pop):
    """Sélectionne les variables démographiques utiles à l'air."""
    colonnes = [
        "code_commune",
        "annee",
        "annee_territoire",
        "population",
        "statut_population"
    ]

    df = df_pop[colonnes].rename(columns={
        "population": "population_commune"
    }).copy()

    df["code_commune"] = (
        df["code_commune"]
        .str.strip()
        .str.zfill(5)
    )

    assert not df.duplicated(
        ["code_commune", "annee"]
    ).any()

    assert not df.isna().any().any()

    return df


def reconstruire_grandes_villes(
    df_pop,
    annee_debut=2015,
    annee_fin=2024
):
    """Reconstruit les populations des grandes villes."""
    villes = {
        "Paris": ("75056", 75101, 75120),
        "Lyon": ("69123", 69381, 69389),
        "Marseille": ("13055", 13201, 13216)
    }

    populations_villes = []

    for ville, (code_ville, debut, fin) in villes.items():

        codes = [
            str(code)
            for code in range(debut, fin + 1)
        ]

        arrondissements = df_pop.loc[
            df_pop["code_commune"].isin(codes)
        ].copy()

        controle = arrondissements.groupby("annee").agg(
            nb_arrondissements=("code_commune", "nunique"),
            nb_millesimes=("annee_territoire", "nunique"),
            nb_statuts=("statut_population", "nunique")
        )

        assert set(controle.index) == set(
            range(annee_debut, annee_fin + 1)
        )

        assert controle["nb_arrondissements"].eq(
            len(codes)
        ).all()

        assert controle["nb_millesimes"].eq(1).all()
        assert controle["nb_statuts"].eq(1).all()

        population_ville = (
            arrondissements.groupby("annee", as_index=False)
            .agg(
                population_commune=("population_commune", "sum"),
                annee_territoire=("annee_territoire", "first"),
                statut_population=("statut_population", "first")
            )
        )

        population_ville["code_commune"] = code_ville

        populations_villes.append(population_ville)

        print(f"{ville} : population reconstruite")

    df_pop_complete = pd.concat(
        [df_pop] + populations_villes,
        ignore_index=True
    )

    assert not df_pop_complete.duplicated(
        ["code_commune", "annee"]
    ).any()

    return df_pop_complete


def rechercher_commune(session, latitude, longitude):
    """Recherche la commune correspondant à des coordonnées GPS."""
    reponse = session.get(
        "https://geo.api.gouv.fr/communes",
        params={
            "lat": latitude,
            "lon": longitude,
            "fields": "code,nom,surface"
        },
        timeout=30
    )

    reponse.raise_for_status()
    communes = reponse.json()

    resultat = {
        "code_commune": None,
        "nom_commune": None,
        "superficie_km2": None,
        "statut": "non_trouvee"
    }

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

    return resultat


def rattacher_stations_communes(df_air, pause=0.2):
    """Identifie les communes des stations via l'API."""
    stations = df_air[
        ["code_station", "latitude", "longitude"]
    ].drop_duplicates().dropna()

    resultats = []

    with requests.Session() as session:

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
                resultat.update(
                    rechercher_commune(
                        session,
                        station.latitude,
                        station.longitude
                    )
                )

            except (requests.RequestException, ValueError) as e:
                resultat["statut"] = "erreur_api"
                print(f"Erreur pour {station.code_station} : {e}")

            resultats.append(resultat)

            if i % 50 == 0 or i == len(stations):
                print(f"Progression : {i}/{len(stations)}")

            time.sleep(pause)

    return pd.DataFrame(resultats)


def recuperer_stations_en_erreur(df_communes, max_tentatives=3):
    """Relance les recherches ayant échoué."""
    df = df_communes.copy()

    indices = df.index[df["statut"] == "erreur_api"]

    print("Stations à récupérer :", len(indices))

    with requests.Session() as session:

        for i in indices:

            station = df.loc[i]

            for tentative in range(1, max_tentatives + 1):

                try:
                    resultat = rechercher_commune(
                        session,
                        station["latitude"],
                        station["longitude"]
                    )

                    for colonne, valeur in resultat.items():
                        df.loc[i, colonne] = valeur

                    break

                except (requests.RequestException, ValueError) as e:
                    print(f"Tentative {tentative} : {e}")
                    time.sleep(3 * tentative)

            time.sleep(0.5)

    return df


def charger_stations_communes(chemin):
    """Charge les correspondances station-commune existantes."""
    return pd.read_csv(
        chemin,
        dtype={
            "code_station": str,
            "code_commune": str
        }
    )


def enrichir_base_air(df_air, df_communes, df_pop):
    """Ajoute les populations et calcule les densités."""
    df_communes = df_communes.copy()

    df_communes["code_commune"] = (
        df_communes["code_commune"]
        .str.strip()
        .str.zfill(5)
    )

    df = df_air.merge(
        df_communes[
            [
                "code_station",
                "code_commune",
                "nom_commune",
                "superficie_km2"
            ]
        ],
        on="code_station",
        how="left",
        validate="many_to_one"
    )

    df = df.merge(
        df_pop,
        on=["code_commune", "annee"],
        how="left",
        validate="many_to_one"
    )

    assert len(df) == len(df_air)

    assert df["population_commune"].notna().all()
    assert df["superficie_km2"].notna().all()
    assert df["population_commune"].ge(0).all()
    assert df["superficie_km2"].gt(0).all()

    df["densite_population"] = (
        df["population_commune"]
        / df["superficie_km2"]
    )

    df["log_densite_population"] = np.log1p(
        df["densite_population"]
    )

    assert np.isfinite(df["densite_population"]).all()
    assert np.isfinite(df["log_densite_population"]).all()

    return df


def sauvegarder_population(df, chemin):
    """Exporte une base démographique au format CSV."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
