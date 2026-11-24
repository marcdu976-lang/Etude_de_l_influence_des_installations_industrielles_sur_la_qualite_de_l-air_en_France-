import pandas as pd
import matplotlib.pyplot as plt

from scripts.analyse_descriptive import POLLUANTS_AIR


def tracer_evolution_annuelle(
    df,
    polluants=POLLUANTS_AIR
):
    """Trace les moyennes et médianes annuelles des concentrations."""

    fig, axes = plt.subplots(2, 3, figsize=(17, 10))
    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df[df["polluant"] == polluant]

        evolution = (
            donnees.groupby("annee")["concentration_moyenne"]
            .agg(moyenne="mean", mediane="median", n="count")
            .reset_index()
        )

        axes[i].plot(
            evolution["annee"],
            evolution["moyenne"],
            marker="o",
            linewidth=2,
            label="Moyenne"
        )

        axes[i].plot(
            evolution["annee"],
            evolution["mediane"],
            marker="s",
            linestyle="--",
            linewidth=1.5,
            label="Médiane"
        )

        axes[i].set_title(
            f"{polluant} — Évolution annuelle",
            fontsize=13,
            fontweight="bold"
        )

        axes[i].set_xlabel("Année")
        axes[i].set_ylabel("Concentration (µg/m³)")
        axes[i].legend()
        axes[i].grid(alpha=0.3)

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Évolution des concentrations atmosphériques "
        "en France (2015–2024)",
        fontsize=17,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


def identifier_stations_constantes(
    donnees,
    annees=range(2015, 2025)
):
    """Identifie les stations présentes chaque année de la période."""

    donnees = donnees[
        donnees["annee"].isin(annees)
    ]

    annees_par_station = (
        donnees.groupby("code_station")["annee"]
        .nunique()
    )

    stations_constantes = annees_par_station[
        annees_par_station == len(annees)
    ].index

    return stations_constantes


def statistiques_panel(
    df,
    polluants=POLLUANTS_AIR,
    annees=range(2015, 2025)
):
    """Calcule les effectifs de stations du panel équilibré."""

    resultats = []

    for polluant in polluants:

        donnees = df[
            (df["polluant"] == polluant) &
            (df["annee"].isin(annees))
        ].copy()

        stations_constantes = identifier_stations_constantes(
            donnees,
            annees
        )

        stations_total = donnees["code_station"].nunique()

        resultats.append({
            "polluant": polluant,
            "stations_total": stations_total,
            "stations_completes": len(stations_constantes),
            "pourcentage_complet": (
                100 * len(stations_constantes)
                / stations_total
                if stations_total else float("nan")
            )
        })

    return pd.DataFrame(resultats)


def calculer_evolutions_panel(
    donnees,
    annees=range(2015, 2025)
):
    """Calcule les moyennes annuelles avec et sans panel équilibré."""

    donnees = donnees[
        donnees["annee"].isin(annees)
    ].copy()

    evolution_complete = (
        donnees.groupby("annee")["concentration_moyenne"]
        .mean()
    )

    stations_constantes = identifier_stations_constantes(
        donnees,
        annees
    )

    panel = donnees[
        donnees["code_station"].isin(stations_constantes)
    ].copy()

    panel_station = (
        panel.groupby(["code_station", "annee"])[
            "concentration_moyenne"
        ]
        .mean()
        .reset_index()
    )

    evolution_panel = (
        panel_station.groupby("annee")[
            "concentration_moyenne"
        ]
        .mean()
    )

    return (
        evolution_complete,
        evolution_panel,
        stations_constantes
    )


def tracer_comparaison_panel(
    df,
    polluants=POLLUANTS_AIR,
    annees=range(2015, 2025)
):
    """Compare les tendances de toutes les stations et du panel équilibré."""

    fig, axes = plt.subplots(2, 3, figsize=(17, 10))
    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df[df["polluant"] == polluant]

        evolution_complete, evolution_panel, stations = (
            calculer_evolutions_panel(donnees, annees)
        )

        axes[i].plot(
            evolution_complete.index,
            evolution_complete.values,
            marker="o",
            linewidth=2,
            label="Toutes les stations"
        )

        axes[i].plot(
            evolution_panel.index,
            evolution_panel.values,
            marker="s",
            linestyle="--",
            linewidth=2,
            label="Panel équilibré"
        )

        axes[i].set_title(
            f"{polluant} — {len(stations)} stations constantes",
            fontweight="bold"
        )

        axes[i].set_xlabel("Année")
        axes[i].set_ylabel("Concentration (µg/m³)")
        axes[i].legend()
        axes[i].grid(alpha=0.3)

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Évolution des concentrations : "
        "toutes les stations vs panel équilibré",
        fontsize=17,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


def calculer_variations_temporelles(
    df,
    polluants=POLLUANTS_AIR,
    annee_debut=2015,
    annee_fin=2024
):
    """Calcule les variations relatives des concentrations."""

    annees = range(annee_debut, annee_fin + 1)

    resultats = []

    for polluant in polluants:

        donnees = df[df["polluant"] == polluant]

        moyennes, moyennes_panel, _ = (
            calculer_evolutions_panel(donnees, annees)
        )

        variation_complete = (
            (moyennes.loc[annee_fin] /
             moyennes.loc[annee_debut]) - 1
        ) * 100

        variation_panel = (
            (moyennes_panel.loc[annee_fin] /
             moyennes_panel.loc[annee_debut]) - 1
        ) * 100

        resultats.append({
            "polluant": polluant,
            "variation_toutes_stations_%": variation_complete,
            "variation_panel_equilibre_%": variation_panel,
            "ecart_points": variation_panel - variation_complete
        })

    return pd.DataFrame(resultats)
