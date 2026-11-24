"""
Enrichissement de la base de qualité de l'air
avec les données démographiques communales.

Période : 2015-2024.

La densité démographique est calculée à partir
des populations annuelles et des superficies
communales actuelles. Elle constitue donc une
approximation en cas de changement de périmètre.
"""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

AIR_PATH = (
    ROOT / "data/processed/base_air_irep_icpe_2015_2024.csv"
)

COMMUNES_PATH = (
    ROOT / "data/processed/stations_air_communes.csv"
)

POPULATION_PATH = (
    ROOT / "data/raw/population/geo-pop-communes.csv"
)

OUTPUT_PATH = (
    ROOT / "data/processed/base_air_population_2015_2024.csv"
)

ANNEE_DEBUT = 2015
ANNEE_FIN = 2024


def charger_donnees():
    """Charge les trois bases nécessaires."""

    df_air = pd.read_csv(AIR_PATH)

    df_communes = pd.read_csv(
        COMMUNES_PATH,
        dtype={"code_commune": str}
    )

    df_pop = pd.read_csv(
        POPULATION_PATH,
        sep=None,
        engine="python",
        dtype={"DCOE_C_CODE": str}
    )

    return df_air, df_communes, df_pop


def preparer_population(df_pop):
    """Prépare les populations communales annuelles."""

    df_pop = df_pop.loc[
        df_pop["ANNEE_POPULATION"].between(
            ANNEE_DEBUT, ANNEE_FIN
        )
    ].copy()

    df_pop = df_pop[
        [
            "DCOE_C_CODE",
            "ANNEE_POPULATION",
            "ANNEE_TERRITOIRE",
            "DCOE_N_POP",
            "STATUT_POPULATION"
        ]
    ].rename(columns={
        "DCOE_C_CODE": "code_commune",
        "ANNEE_POPULATION": "annee",
        "ANNEE_TERRITOIRE": "annee_territoire",
        "DCOE_N_POP": "population_commune",
        "STATUT_POPULATION": "statut_population"
    })

    df_pop["code_commune"] = (
        df_pop["code_commune"]
        .str.strip()
        .str.zfill(5)
    )

    assert not df_pop.duplicated(
        ["code_commune", "annee"]
    ).any()

    assert not df_pop.isna().any().any()

    return df_pop


def reconstruire_grandes_villes(df_pop):
    """
    Reconstruit les populations de Paris, Lyon
    et Marseille à partir de leurs arrondissements.
    """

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
            range(ANNEE_DEBUT, ANNEE_FIN + 1)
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


def enrichir_base_air(df_air, df_communes, df_pop):
    """Réalise les jointures et calcule les densités."""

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

    # Contrôle de la conservation des observations
    assert len(df) == len(df_air)

    # Contrôle des données démographiques
    assert df["population_commune"].notna().all()
    assert df["superficie_km2"].notna().all()
    assert df["population_commune"].ge(0).all()
    assert df["superficie_km2"].gt(0).all()

    # Calcul de la densité démographique
    df["densite_population"] = (
        df["population_commune"]
        / df["superficie_km2"]
    )

    # Transformation logarithmique
    df["log_densite_population"] = np.log1p(
        df["densite_population"]
    )

    assert np.isfinite(df["densite_population"]).all()
    assert np.isfinite(df["log_densite_population"]).all()

    return df


def main():

    print("=== CHARGEMENT DES DONNÉES ===")

    df_air, df_communes, df_pop = charger_donnees()

    print("Base air :", df_air.shape)
    print("Base communes :", df_communes.shape)
    print("Base population :", df_pop.shape)

    print("\n=== PRÉPARATION DE LA POPULATION ===")

    df_pop = preparer_population(df_pop)
    df_pop = reconstruire_grandes_villes(df_pop)

    print("\n=== ENRICHISSEMENT DE LA BASE AIR ===")

    df_final = enrichir_base_air(
        df_air,
        df_communes,
        df_pop
    )

    print("Dimensions finales :", df_final.shape)

    print(
        "Couverture démographique :",
        f"{100 * df_final['population_commune'].notna().mean():.2f} %"
    )

    print(
        "Stations distinctes :",
        df_final["code_station"].nunique()
    )

    print(
        "Communes distinctes :",
        df_final["code_commune"].nunique()
    )

    print("\n=== SAUVEGARDE ===")

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df_final.to_csv(OUTPUT_PATH, index=False)

    print("Fichier :", OUTPUT_PATH.relative_to(ROOT))
    print(
        "Taille :",
        f"{OUTPUT_PATH.stat().st_size / 1024**2:.2f} Mo"
    )

    print("\nTraitement terminé avec succès.")


if __name__ == "__main__":
    main()