import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import seaborn as sns

from scripts.analyse_descriptive import POLLUANTS_AIR


URL_REGIONS = (
    "https://raw.githubusercontent.com/gregoiredavid/"
    "france-geojson/master/regions.geojson"
)


def preparer_donnees_spatiales(
    df,
    polluants=POLLUANTS_AIR
):
    """Agrège les concentrations et coordonnées par station."""

    return (
        df[df["polluant"].isin(polluants)]
        .groupby(
            ["polluant", "code_station"],
            as_index=False
        )
        .agg(
            concentration_moyenne=("concentration_moyenne", "mean"),
            latitude=("latitude", "mean"),
            longitude=("longitude", "mean"),
            nb_annees=("annee", "nunique")
        )
    )


def preparer_relation_industrielle(
    df,
    polluants=POLLUANTS_AIR,
    min_annees=5
):
    """Prépare les concentrations et expositions moyennes par station."""

    df_relation = (
        df[df["polluant"].isin(polluants)]
        .groupby(
            ["polluant", "code_station"],
            as_index=False
        )
        .agg(
            concentration=("concentration_moyenne", "mean"),
            industries_10km=("nb_industries_10km", "mean"),
            nb_annees=("annee", "nunique")
        )
    )

    return df_relation[
        df_relation["nb_annees"] >= min_annees
    ].copy()


def tracer_relation_industrielle(
    df_relation,
    polluants=POLLUANTS_AIR
):
    """Trace la relation descriptive entre exposition et concentration."""

    fig, axes = plt.subplots(
        2, 3,
        figsize=(17, 10)
    )

    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df_relation[
            df_relation["polluant"] == polluant
        ]

        sns.regplot(
            data=donnees,
            x="industries_10km",
            y="concentration",
            scatter_kws={
                "alpha": 0.4,
                "s": 25
            },
            line_kws={
                "color": "red",
                "linewidth": 2
            },
            ax=axes[i]
        )

        axes[i].set_title(
            f"{polluant} — {len(donnees)} stations",
            fontweight="bold"
        )

        axes[i].set_xlabel(
            "Nombre moyen d'industries à 10 km"
        )

        axes[i].set_ylabel(
            "Concentration moyenne (µg/m³)"
        )

        axes[i].grid(alpha=0.2)

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Relation entre proximité industrielle "
        "et concentrations atmosphériques",
        fontsize=17,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


def charger_regions(source=URL_REGIONS):
    """Charge les frontières régionales de France métropolitaine."""

    regions = gpd.read_file(source)

    regions = regions.to_crs("EPSG:4326")

    return regions.cx[-6:10, 41:52].copy()


def tracer_cartes_concentrations(
    df_spatial,
    regions,
    polluants=POLLUANTS_AIR,
    min_annees=5
):
    """Cartographie les concentrations moyennes par polluant."""

    regions_l93 = regions.to_crs("EPSG:2154")

    fig, axes = plt.subplots(
        2, 3,
        figsize=(19, 13),
        constrained_layout=True
    )

    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df_spatial[
            (df_spatial["polluant"] == polluant) &
            (df_spatial["nb_annees"] >= min_annees) &
            (df_spatial["latitude"].between(41, 52)) &
            (df_spatial["longitude"].between(-6, 10))
        ].copy()

        stations = gpd.GeoDataFrame(
            donnees,
            geometry=gpd.points_from_xy(
                donnees["longitude"],
                donnees["latitude"]
            ),
            crs="EPSG:4326"
        ).to_crs("EPSG:2154")

        ax = axes[i]

        regions_l93.plot(
            ax=ax,
            color="#f5f5f5",
            edgecolor="#777777",
            linewidth=0.6
        )

        if stations.empty:
            ax.set_title(f"{polluant} — Aucune donnée")
            ax.set_axis_off()
            continue

        vmin = stations["concentration_moyenne"].min()
        vmax = stations["concentration_moyenne"].max()

        stations.plot(
            ax=ax,
            column="concentration_moyenne",
            cmap="YlOrRd",
            vmin=vmin,
            vmax=vmax,
            markersize=20,
            alpha=0.85,
            edgecolor="black",
            linewidth=0.15
        )

        sm = plt.cm.ScalarMappable(
            norm=mcolors.Normalize(
                vmin=vmin,
                vmax=vmax
            ),
            cmap="YlOrRd"
        )

        sm.set_array([])

        fig.colorbar(
            sm,
            ax=ax,
            shrink=0.65,
            label="µg/m³"
        )

        ax.set_title(
            f"{polluant} — {len(stations)} stations",
            fontsize=13,
            fontweight="bold"
        )

        ax.set_axis_off()

    for ax in axes[len(polluants):]:
        ax.set_visible(False)

    fig.suptitle(
        "Répartition spatiale des concentrations atmosphériques\n"
        "France métropolitaine — 2015–2024",
        fontsize=19,
        fontweight="bold"
    )

    return fig


def preparer_cartes_conjointes(
    df,
    polluants=POLLUANTS_AIR,
    min_annees=5
):
    """Prépare les données géographiques de concentration et d'exposition."""

    df_cartes = (
        df[df["polluant"].isin(polluants)]
        .groupby(
            ["polluant", "code_station"],
            as_index=False
        )
        .agg(
            concentration_moyenne=("concentration_moyenne", "mean"),
            nb_industries_10km=("nb_industries_10km", "mean"),
            latitude=("latitude", "mean"),
            longitude=("longitude", "mean"),
            nb_annees=("annee", "nunique")
        )
    )

    df_cartes = df_cartes[
        (df_cartes["nb_annees"] >= min_annees) &
        (df_cartes["latitude"].between(41, 52)) &
        (df_cartes["longitude"].between(-6, 10))
    ].dropna(
        subset=[
            "concentration_moyenne",
            "nb_industries_10km",
            "latitude",
            "longitude"
        ]
    ).copy()

    stations_geo = gpd.GeoDataFrame(
        df_cartes,
        geometry=gpd.points_from_xy(
            df_cartes["longitude"],
            df_cartes["latitude"]
        ),
        crs="EPSG:4326"
    ).to_crs("EPSG:2154")

    return stations_geo


def tracer_cartes_conjointes(
    stations_geo,
    regions,
    polluants=POLLUANTS_AIR
):
    """Représente simultanément les concentrations et l'exposition."""

    regions_l93 = regions.to_crs("EPSG:2154")

    fig, axes = plt.subplots(
        2, 3,
        figsize=(19, 13),
        constrained_layout=True
    )

    axes = axes.flatten()

    exposition_max = stations_geo[
        "nb_industries_10km"
    ].max()

    def taille_points(exposition):
        return 15 + 160 * np.sqrt(
            np.clip(exposition, 0, None) /
            max(exposition_max, 1)
        )

    for i, polluant in enumerate(polluants):

        ax = axes[i]

        donnees = stations_geo[
            stations_geo["polluant"] == polluant
        ].copy()

        regions_l93.plot(
            ax=ax,
            facecolor="#f2f2f2",
            edgecolor="#999999",
            linewidth=0.6
        )

        if donnees.empty:
            ax.set_title(f"{polluant} — Aucune donnée")
            ax.set_axis_off()
            continue

        vmin = donnees["concentration_moyenne"].min()
        vmax = donnees["concentration_moyenne"].max()

        if vmin == vmax:
            vmax = vmin + 1

        norm = mcolors.Normalize(
            vmin=vmin,
            vmax=vmax
        )

        points = ax.scatter(
            donnees.geometry.x,
            donnees.geometry.y,
            c=donnees["concentration_moyenne"],
            s=taille_points(donnees["nb_industries_10km"]),
            cmap="viridis",
            norm=norm,
            alpha=0.75,
            edgecolors="black",
            linewidths=0.25
        )

        fig.colorbar(
            points,
            ax=ax,
            shrink=0.65,
            label="Concentration (µg/m³)"
        )

        ax.set_title(
            f"{polluant} — {len(donnees)} stations",
            fontweight="bold"
        )

        ax.set_axis_off()

    valeurs_legende = [0, 5, 15, 30]

    handles = [
        axes[0].scatter(
            [],
            [],
            s=taille_points(v),
            facecolor="gray",
            edgecolor="black",
            alpha=0.6,
            label=f"{v} installations"
        )
        for v in valeurs_legende
    ]

    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=4,
        title="Nombre d'installations industrielles à moins de 10 km",
        bbox_to_anchor=(0.5, 0.02)
    )

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Concentrations atmosphériques et proximité industrielle "
        "(2015–2024)",
        fontsize=18,
        fontweight="bold"
    )

    return fig
