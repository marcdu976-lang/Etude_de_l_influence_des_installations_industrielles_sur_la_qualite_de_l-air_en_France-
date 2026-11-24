import matplotlib.pyplot as plt
import seaborn as sns


POLLUANTS_AIR = ["NO2", "PM10", "PM2.5", "SO2", "O3"]


def compter_observations(df):
    """Compte les observations par polluant et unité."""
    return (
        df.groupby(["polluant", "unite"])
        .size()
        .reset_index(name="nombre_observations")
        .sort_values(
            "nombre_observations",
            ascending=False
        )
    )


def statistiques_descriptives(df):
    """Calcule les statistiques descriptives par polluant."""
    return (
        df.groupby(
            ["polluant", "unite"]
        )["concentration_moyenne"]
        .agg(
            nombre_observations="count",
            moyenne="mean",
            mediane="median",
            ecart_type="std",
            minimum="min",
            maximum="max"
        )
        .round(2)
        .reset_index()
    )


def tracer_distributions(df, polluants=POLLUANTS_AIR):
    """Trace les distributions des concentrations atmosphériques."""

    sns.set_theme(
        style="whitegrid",
        context="notebook"
    )

    fig, axes = plt.subplots(
        2, 3,
        figsize=(16, 9)
    )

    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df.loc[
            df["polluant"] == polluant,
            "concentration_moyenne"
        ].dropna()

        sns.histplot(
            donnees,
            bins=30,
            kde=True,
            color=sns.color_palette("deep")[i],
            edgecolor="white",
            ax=axes[i]
        )

        axes[i].axvline(
            donnees.mean(),
            color="red",
            linestyle="--",
            linewidth=1.5,
            label=f"Moyenne : {donnees.mean():.1f}"
        )

        axes[i].set_title(
            f"{polluant} (n = {len(donnees)})",
            fontsize=13,
            fontweight="bold"
        )

        axes[i].set_xlabel(
            "Concentration annuelle (µg/m³)"
        )

        axes[i].set_ylabel(
            "Nombre d'observations"
        )

        axes[i].legend()

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Distribution des concentrations atmosphériques "
        "en France (2015–2024)",
        fontsize=17,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


def tracer_concentrations_influence(
    df,
    polluants=POLLUANTS_AIR
):
    """Compare les concentrations selon le type de station."""

    fig, axes = plt.subplots(
        2, 3,
        figsize=(17, 10)
    )

    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df[
            df["polluant"] == polluant
        ].copy()

        sns.boxplot(
            data=donnees,
            x="type_influence",
            y="concentration_moyenne",
            hue="type_influence",
            order=["Fond", "Industrielle", "Trafic"],
            palette="Set2",
            showfliers=False,
            legend=False,
            ax=axes[i]
        )

        axes[i].set_title(
            f"{polluant} — Type de station",
            fontsize=13,
            fontweight="bold"
        )

        axes[i].set_xlabel("")

        axes[i].set_ylabel(
            "Concentration annuelle (µg/m³)"
        )

        axes[i].tick_params(
            axis="x",
            rotation=15
        )

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Concentrations atmosphériques selon le type "
        "d'influence (2015–2024)",
        fontsize=17,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


import pandas as pd

CATEGORIES_EXPOSITION = ["0", "1–5", "6–15", ">15"]
TYPES_STATIONS = ["Fond", "Industrielle", "Trafic"]


def preparer_categories_exposition(df, polluants=POLLUANTS_AIR):
    """Construit les catégories de proximité industrielle."""
    df_exposition = df[
        df["polluant"].isin(polluants)
    ].copy()

    df_exposition["exposition_industrielle"] = pd.cut(
        df_exposition["nb_industries_10km"],
        bins=[-1, 0, 5, 15, float("inf")],
        labels=CATEGORIES_EXPOSITION
    )

    return df_exposition


def analyser_categories_exposition(
    df_exposition,
    polluants=POLLUANTS_AIR
):
    """Compare les concentrations par catégorie d'exposition."""

    comparaison = (
        df_exposition.groupby(
            ["polluant", "exposition_industrielle"],
            observed=True
        )["concentration_moyenne"]
        .agg(
            nombre_observations="count",
            moyenne="mean",
            mediane="median",
            ecart_type="std"
        )
        .round(2)
        .reset_index()
    )

    fig, axes = plt.subplots(2, 3, figsize=(17, 10))
    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df_exposition[
            df_exposition["polluant"] == polluant
        ]

        sns.barplot(
            data=donnees,
            x="exposition_industrielle",
            y="concentration_moyenne",
            order=CATEGORIES_EXPOSITION,
            errorbar=("ci", 95),
            color=sns.color_palette("deep")[i],
            ax=axes[i]
        )

        axes[i].set_title(
            f"{polluant} — Exposition industrielle",
            fontsize=13,
            fontweight="bold"
        )

        axes[i].set_xlabel(
            "Installations industrielles à moins de 10 km"
        )

        axes[i].set_ylabel(
            "Concentration annuelle (µg/m³)"
        )

        axes[i].grid(axis="y", alpha=0.3)

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Concentrations atmosphériques selon la proximité "
        "industrielle (2015–2024)",
        fontsize=16,
        fontweight="bold"
    )

    plt.tight_layout()

    return comparaison, fig


def analyser_exposition_type_station(
    df_exposition,
    polluants=POLLUANTS_AIR
):
    """Compare les concentrations selon l'exposition et le type de station."""

    comparaison = (
        df_exposition.groupby(
            [
                "polluant",
                "type_influence",
                "exposition_industrielle"
            ],
            observed=True
        )["concentration_moyenne"]
        .agg(
            nombre_observations="count",
            moyenne="mean"
        )
        .round(2)
        .reset_index()
    )

    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df_exposition[
            df_exposition["polluant"] == polluant
        ].copy()

        sns.barplot(
            data=donnees,
            x="exposition_industrielle",
            y="concentration_moyenne",
            hue="type_influence",
            order=CATEGORIES_EXPOSITION,
            hue_order=TYPES_STATIONS,
            errorbar=None,
            palette="Set2",
            ax=axes[i]
        )

        axes[i].set_title(
            f"{polluant} — Exposition et type de station",
            fontsize=13,
            fontweight="bold"
        )

        axes[i].set_xlabel(
            "Installations industrielles à moins de 10 km"
        )

        axes[i].set_ylabel(
            "Concentration annuelle (µg/m³)"
        )

        axes[i].grid(axis="y", alpha=0.3)

        if i != 0:
            legend = axes[i].get_legend()

            if legend is not None:
                legend.remove()

        else:
            axes[i].legend(title="Type de station")

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Concentrations selon l'exposition industrielle "
        "et le type de station (2015–2024)",
        fontsize=16,
        fontweight="bold"
    )

    plt.tight_layout()

    return comparaison, fig


def preparer_donnees_demographiques(df_air_pop):
    """Construit la base station-année et ses statistiques."""

    df_demo = df_air_pop.drop_duplicates(
        subset=["code_station", "annee"]
    ).copy()

    stats_demo = df_demo[
        [
            "population_commune",
            "superficie_km2",
            "densite_population",
            "log_densite_population"
        ]
    ].describe(
        percentiles=[0.05, 0.25, 0.5, 0.75, 0.95, 0.99]
    ).T

    return df_demo, stats_demo


def tracer_distributions_demographiques(df_demo):
    """Trace les distributions brute et logarithmique des densités."""

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    sns.histplot(
        data=df_demo,
        x="densite_population",
        bins=50,
        kde=True,
        color="steelblue",
        ax=axes[0]
    )

    axes[0].axvline(
        df_demo["densite_population"].median(),
        color="red",
        linestyle="--",
        label="Médiane"
    )

    axes[0].set_title(
        "Distribution de la densité démographique"
    )

    axes[0].set_xlabel("Densité (habitants/km²)")
    axes[0].set_ylabel("Nombre de couples station-année")
    axes[0].legend()

    sns.histplot(
        data=df_demo,
        x="log_densite_population",
        bins=50,
        kde=True,
        color="seagreen",
        ax=axes[1]
    )

    axes[1].axvline(
        df_demo["log_densite_population"].median(),
        color="red",
        linestyle="--",
        label="Médiane"
    )

    axes[1].set_title(
        "Distribution après transformation logarithmique"
    )

    axes[1].set_xlabel("ln(1 + densité)")
    axes[1].set_ylabel("Nombre de couples station-année")
    axes[1].legend()

    plt.tight_layout()

    return fig


def statistiques_demo_implantation(df_demo):
    """Calcule les statistiques démographiques par implantation."""

    return (
        df_demo.groupby("type_implantation")
        .agg(
            nb_station_annee=("densite_population", "size"),
            nb_stations=("code_station", "nunique"),
            densite_moyenne=("densite_population", "mean"),
            densite_mediane=("densite_population", "median"),
            densite_q1=(
                "densite_population",
                lambda x: x.quantile(0.25)
            ),
            densite_q3=(
                "densite_population",
                lambda x: x.quantile(0.75)
            )
        )
        .sort_values("densite_mediane")
    )


def tracer_demo_implantation(
    df_demo,
    stats_demo_implantation
):
    """Compare graphiquement les densités par implantation."""

    ordre_implantation = (
        stats_demo_implantation.index.tolist()
    )

    fig, ax = plt.subplots(figsize=(12, 6))

    sns.boxplot(
        data=df_demo,
        x="log_densite_population",
        y="type_implantation",
        order=ordre_implantation,
        color="steelblue",
        ax=ax
    )

    ax.set_title(
        "Densité démographique selon le type "
        "d'implantation des stations"
    )

    ax.set_xlabel("ln(1 + densité démographique)")
    ax.set_ylabel("Type d'implantation")

    ax.grid(axis="x", alpha=0.3)

    plt.tight_layout()

    return fig
