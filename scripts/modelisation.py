import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.formula.api as smf

from scripts.analyse_descriptive import POLLUANTS_AIR


CONTROLES_AIR = (
    "C(type_influence) + "
    "C(type_implantation) + "
    "C(annee)"
)

VARIABLES_AIR = [
    "concentration_moyenne",
    "type_influence",
    "type_implantation",
    "annee",
    "code_station"
]


def estimer_ols_cluster(formule, donnees):
    """Estime un modèle OLS avec erreurs clusterisées par station."""

    return smf.ols(
        formule,
        data=donnees
    ).fit(
        cov_type="cluster",
        cov_kwds={"groups": donnees["code_station"]}
    )


def extraire_resultats(modele, donnees, variable):
    """Extrait les principaux résultats d'une régression."""

    ic = modele.conf_int().loc[variable]

    return {
        "observations": int(modele.nobs),
        "stations": donnees["code_station"].nunique(),
        "coefficient": modele.params[variable],
        "erreur_standard": modele.bse[variable],
        "p_value": modele.pvalues[variable],
        "IC_95_inf": ic.iloc[0],
        "IC_95_sup": ic.iloc[1],
        "R2": modele.rsquared
    }


def estimer_modeles_lineaires(
    df,
    polluants=POLLUANTS_AIR,
    rayon=10
):
    """Estime les modèles linéaires pour chaque polluant."""

    variable = f"nb_industries_{rayon}km"

    formule = (
        f"concentration_moyenne ~ {variable}"
        f" + {CONTROLES_AIR}"
    )

    resultats = []

    for polluant in polluants:

        donnees = df[
            df["polluant"] == polluant
        ].dropna(
            subset=VARIABLES_AIR + [variable]
        ).copy()

        modele = estimer_ols_cluster(
            formule,
            donnees
        )

        resultats.append({
            "polluant": polluant,
            **extraire_resultats(
                modele,
                donnees,
                variable
            )
        })

    return pd.DataFrame(resultats)


def analyser_sensibilite_rayons(
    df,
    polluants=POLLUANTS_AIR,
    rayons=(5, 10, 20)
):
    """Compare les modèles selon les rayons d'exposition."""

    resultats = []

    for polluant in polluants:

        for rayon in rayons:

            tableau = estimer_modeles_lineaires(
                df,
                polluants=[polluant],
                rayon=rayon
            )

            ligne = tableau.iloc[0].to_dict()

            resultats.append({
                "polluant": polluant,
                "rayon_km": rayon,
                **{
                    cle: valeur
                    for cle, valeur in ligne.items()
                    if cle != "polluant"
                }
            })

    return pd.DataFrame(resultats)


def comparer_modeles_population(
    df,
    polluants=POLLUANTS_AIR
):
    """Compare les modèles avec et sans contrôle démographique."""

    variable = "nb_industries_10km"

    variables_requises = VARIABLES_AIR + [
        variable,
        "log_densite_population"
    ]

    formule_initiale = (
        f"concentration_moyenne ~ {variable}"
        f" + {CONTROLES_AIR}"
    )

    formule_population = (
        formule_initiale + " + log_densite_population"
    )

    resultats = []

    for polluant in polluants:

        donnees = df[
            df["polluant"] == polluant
        ].dropna(
            subset=variables_requises
        ).copy()

        modele_1 = estimer_ols_cluster(
            formule_initiale,
            donnees
        )

        modele_2 = estimer_ols_cluster(
            formule_population,
            donnees
        )

        ic_1 = modele_1.conf_int().loc[variable]
        ic_2 = modele_2.conf_int().loc[variable]

        resultats.append({
            "polluant": polluant,
            "nb_observations": len(donnees),
            "nb_stations": donnees["code_station"].nunique(),

            "coef_sans_population": modele_1.params[variable],
            "coef_avec_population": modele_2.params[variable],

            "p_value_sans_population": modele_1.pvalues[variable],
            "p_value_avec_population": modele_2.pvalues[variable],

            "coef_log_densite": modele_2.params[
                "log_densite_population"
            ],

            "p_value_log_densite": modele_2.pvalues[
                "log_densite_population"
            ],

            "R2_sans_population": modele_1.rsquared,
            "R2_avec_population": modele_2.rsquared,

            "IC_inf_sans_population": ic_1.iloc[0],
            "IC_sup_sans_population": ic_1.iloc[1],

            "IC_inf_avec_population": ic_2.iloc[0],
            "IC_sup_avec_population": ic_2.iloc[1]
        })

    return pd.DataFrame(resultats)


def tracer_comparaison_population(
    df_resultats,
    polluants=POLLUANTS_AIR
):
    """Compare les coefficients avec leurs intervalles de confiance."""

    fig, axes = plt.subplots(
        2, 3,
        figsize=(16, 9)
    )

    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        ligne = df_resultats[
            df_resultats["polluant"] == polluant
        ].iloc[0]

        coefficients = np.array([
            ligne["coef_sans_population"],
            ligne["coef_avec_population"]
        ])

        bornes_inf = np.array([
            ligne["IC_inf_sans_population"],
            ligne["IC_inf_avec_population"]
        ])

        bornes_sup = np.array([
            ligne["IC_sup_sans_population"],
            ligne["IC_sup_avec_population"]
        ])

        erreurs = np.array([
            coefficients - bornes_inf,
            bornes_sup - coefficients
        ])

        axes[i].errorbar(
            [0, 1],
            coefficients,
            yerr=erreurs,
            fmt="o",
            markersize=7,
            capsize=5
        )

        axes[i].axhline(
            0,
            color="gray",
            linestyle="--"
        )

        axes[i].set_xticks([0, 1])

        axes[i].set_xticklabels([
            "Sans population",
            "Avec population"
        ])

        axes[i].set_title(
            polluant,
            fontweight="bold"
        )

        axes[i].set_ylabel(
            "Coefficient industriel"
        )

        axes[i].grid(alpha=0.25)

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Effet du contrôle démographique sur les "
        "coefficients industriels",
        fontsize=16,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


FORMULE_QUADRATIQUE = (
    "concentration_moyenne ~ nb_industries_10km "
    "+ I(nb_industries_10km ** 2) "
    "+ C(type_influence) "
    "+ C(type_implantation) "
    "+ C(annee)"
)

FORMULE_INTERACTION = (
    "concentration_moyenne ~ "
    "nb_industries_10km * "
    "C(type_influence, Treatment(reference='Fond')) "
    "+ C(type_implantation) "
    "+ C(annee)"
)


def tracer_non_linearites(
    df_relation,
    polluants=POLLUANTS_AIR
):
    """Compare les tendances linéaires et les courbes LOWESS."""

    fig, axes = plt.subplots(2, 3, figsize=(17, 10))
    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df_relation[
            df_relation["polluant"] == polluant
        ].copy()

        sns.regplot(
            data=donnees,
            x="industries_10km",
            y="concentration",
            scatter_kws={"alpha": 0.25, "s": 20},
            line_kws={"color": "red", "linewidth": 2},
            ci=None,
            ax=axes[i],
            label="Tendance linéaire"
        )

        sns.regplot(
            data=donnees,
            x="industries_10km",
            y="concentration",
            scatter=False,
            lowess=True,
            line_kws={
                "color": "blue",
                "linewidth": 2.5
            },
            ax=axes[i],
            label="LOWESS"
        )

        axes[i].set_title(
            f"{polluant} — Relation linéaire vs LOWESS",
            fontweight="bold"
        )

        axes[i].set_xlabel(
            "Nombre moyen d'industries à 10 km"
        )

        axes[i].set_ylabel("Concentration (µg/m³)")
        axes[i].legend()
        axes[i].grid(alpha=0.2)

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Analyse des non-linéarités entre proximité "
        "industrielle et pollution",
        fontsize=17,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


def estimer_modeles_quadratiques(
    df,
    polluants=POLLUANTS_AIR
):
    """Estime les modèles quadratiques avec variables de contrôle."""

    resultats = []

    variable = "nb_industries_10km"
    variable_quad = "I(nb_industries_10km ** 2)"

    for polluant in polluants:

        donnees = df[
            df["polluant"] == polluant
        ].dropna(
            subset=VARIABLES_AIR + [variable]
        ).copy()

        modele = estimer_ols_cluster(
            FORMULE_QUADRATIQUE,
            donnees
        )

        resultats.append({
            "polluant": polluant,
            "coef_lineaire": modele.params[variable],
            "coef_quadratique": modele.params[variable_quad],
            "p_value_quadratique": modele.pvalues[variable_quad],
            "R2": modele.rsquared,
            "n": int(modele.nobs)
        })

    return pd.DataFrame(resultats)


def tracer_contribution_quadratique(
    df,
    df_quadratique,
    polluants=POLLUANTS_AIR
):
    """Trace la contribution estimée relativement à zéro installation."""

    fig, axes = plt.subplots(2, 3, figsize=(17, 10))
    axes = axes.flatten()

    for i, polluant in enumerate(polluants):

        donnees = df[
            df["polluant"] == polluant
        ].dropna(
            subset=VARIABLES_AIR + ["nb_industries_10km"]
        ).copy()

        ligne = df_quadratique[
            df_quadratique["polluant"] == polluant
        ].iloc[0]

        beta1 = ligne["coef_lineaire"]
        beta2 = ligne["coef_quadratique"]

        # Limiter la visualisation au 99e percentile
        x_max = donnees["nb_industries_10km"].quantile(0.99)

        x = np.linspace(0, x_max, 200)

        # Contribution relative à zéro installation
        y = beta1 * x + beta2 * x**2

        axes[i].plot(
            x, y,
            color="darkblue",
            linewidth=2.5
        )

        axes[i].axhline(
            0,
            color="gray",
            linestyle="--"
        )

        axes[i].set_title(
            f"{polluant} — Relation quadratique ajustée",
            fontweight="bold"
        )

        axes[i].set_xlabel(
            "Nombre d'industries à 10 km"
        )

        axes[i].set_ylabel(
            "Différence prédite vs 0 industrie (µg/m³)"
        )

        axes[i].grid(alpha=0.25)

    for ax in axes[len(polluants):]:
        fig.delaxes(ax)

    fig.suptitle(
        "Contribution estimée de la proximité industrielle "
        "selon les modèles quadratiques",
        fontsize=16,
        fontweight="bold"
    )

    plt.tight_layout()

    return fig


def analyser_robustesse_quadratique(
    df,
    polluants=POLLUANTS_AIR
):
    """Teste la sensibilité aux observations les plus exposées."""

    resultats = []

    variable = "nb_industries_10km"
    terme = "I(nb_industries_10km ** 2)"

    for polluant in polluants:

        donnees = df[
            df["polluant"] == polluant
        ].dropna(
            subset=VARIABLES_AIR + [variable]
        ).copy()

        seuil = donnees[variable].quantile(0.99)

        echantillons = [
            ("Complet", donnees),
            (
                "Sans top 1 %",
                donnees[donnees[variable] <= seuil].copy()
            )
        ]

        for echantillon, df_test in echantillons:

            modele = estimer_ols_cluster(
                FORMULE_QUADRATIQUE,
                df_test
            )

            resultats.append({
                "polluant": polluant,
                "echantillon": echantillon,
                "n": int(modele.nobs),
                "coef_quadratique": modele.params[terme],
                "p_value": modele.pvalues[terme],
                "R2": modele.rsquared
            })

    return pd.DataFrame(resultats)


def estimer_modele_interaction(df, polluant):
    """Estime le modèle avec interactions pour un polluant."""

    donnees = df[
        df["polluant"] == polluant
    ].dropna(
        subset=VARIABLES_AIR + ["nb_industries_10km"]
    ).copy()

    modele = estimer_ols_cluster(
        FORMULE_INTERACTION,
        donnees
    )

    types_presents = set(
        donnees["type_influence"].unique()
    )

    return modele, types_presents


def analyser_interactions(
    df,
    polluants=POLLUANTS_AIR
):
    """Calcule les pentes estimées selon le type de station."""

    resultats = []

    for polluant in polluants:

        modele, types_presents = estimer_modele_interaction(
            df,
            polluant
        )

        beta_fond = modele.params["nb_industries_10km"]

        for type_station in ["Fond", "Industrielle", "Trafic"]:

            if type_station not in types_presents:

                pente = np.nan

            elif type_station == "Fond":

                pente = beta_fond

            else:

                terme = (
                    "nb_industries_10km:"
                    "C(type_influence, Treatment(reference='Fond'))"
                    f"[T.{type_station}]"
                )

                pente = (
                    beta_fond + modele.params[terme]
                    if terme in modele.params.index
                    else np.nan
                )

            resultats.append({
                "polluant": polluant,
                "type_station": type_station,
                "pente_estimee": pente,
                "R2": modele.rsquared
            })

    return pd.DataFrame(resultats)


def tester_differences_pentes(
    df,
    polluants=POLLUANTS_AIR
):
    """Teste les différences de pente par rapport aux stations de fond."""

    resultats = []

    for polluant in polluants:

        modele, types_presents = estimer_modele_interaction(
            df,
            polluant
        )

        for type_station in ["Industrielle", "Trafic"]:

            if type_station not in types_presents:
                continue

            terme = (
                "nb_industries_10km:"
                "C(type_influence, Treatment(reference='Fond'))"
                f"[T.{type_station}]"
            )

            if terme not in modele.params.index:
                continue

            resultats.append({
                "polluant": polluant,
                "comparaison": f"{type_station} vs Fond",
                "difference_pente": modele.params[terme],
                "p_value": modele.pvalues[terme],
                "significatif_5%": modele.pvalues[terme] < 0.05
            })

    return pd.DataFrame(resultats)
