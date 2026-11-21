from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer

RAW_DIR = Path("data/raw/irep")
PROCESSED_DIR = Path("data/processed")

ANNEES = range(2015, 2025)

EPSG_VALIDES = [4326, 2154, 27572, 3727, 4559]

TRANSFORMERS = {
    epsg: Transformer.from_crs(
        f"EPSG:{epsg}",
        "EPSG:4326",
        always_xy=True
    )
    for epsg in EPSG_VALIDES
}

print("Configuration IREP 2015-2024 initialisée.")


# ==========================================
# 2. CHARGEMENT DES DONNEES IREP 2015-2024
# ==========================================

liste_etablissements = []
liste_emissions = []

for annee in ANNEES:

    print(f"\n========== ANNEE {annee} ==========")

    dossier = RAW_DIR / str(annee) / str(annee)

    # Charger les établissements
    etab = pd.read_csv(
        dossier / "etablissements.csv",
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype=str
    )

    # Charger les émissions
    em = pd.read_csv(
        dossier / "emissions.csv",
        sep=None,
        engine="python",
        encoding="utf-8-sig",
        dtype=str
    )

    # Ajouter l'année
    etab["annee"] = annee
    em["annee"] = annee

    liste_etablissements.append(etab)
    liste_emissions.append(em)

    print("Établissements :", len(etab))
    print("Émissions :", len(em))


# Regrouper les dix années
etablissements = pd.concat(
    liste_etablissements,
    ignore_index=True
)

emissions = pd.concat(
    liste_emissions,
    ignore_index=True
)

print("\n========== BILAN GLOBAL ==========")

print("Total établissements-années :", len(etablissements))
print("Total lignes d'émissions :", len(emissions))

print("\nÉtablissements par année :")
print(etablissements.groupby("annee").size())

print("\nÉmissions par année :")
print(emissions.groupby("annee").size())


# ==========================================
# 3. CONVERSION DES COORDONNEES GEOGRAPHIQUES
# ==========================================

# Conversion des coordonnées d'origine en nombres
etablissements["x_original"] = pd.to_numeric(
    etablissements["coordonnees_x"],
    errors="coerce"
)

etablissements["y_original"] = pd.to_numeric(
    etablissements["coordonnees_y"],
    errors="coerce"
)

etablissements["epsg_original"] = pd.to_numeric(
    etablissements["code_epsg"],
    errors="coerce"
)

# Initialisation
etablissements["longitude"] = np.nan
etablissements["latitude"] = np.nan

# Conversion par système EPSG
for epsg, transformer in TRANSFORMERS.items():

    masque = (
        (etablissements["epsg_original"] == epsg)
        & etablissements["x_original"].notna()
        & etablissements["y_original"].notna()
    )

    if masque.sum() == 0:
        continue

    x = etablissements.loc[masque, "x_original"].to_numpy()
    y = etablissements.loc[masque, "y_original"].to_numpy()

    lon, lat = transformer.transform(x, y)

    etablissements.loc[masque, "longitude"] = lon
    etablissements.loc[masque, "latitude"] = lat

    print(f"EPSG:{epsg} -> {masque.sum()} coordonnées traitées")


# Vérification des coordonnées géographiques
# Limites mondiales de longitude et latitude
coordonnees_valides = (
    np.isfinite(etablissements["longitude"])
    & np.isfinite(etablissements["latitude"])
    & etablissements["longitude"].between(-180, 180)
    & etablissements["latitude"].between(-90, 90)
)

etablissements["coordonnees_valides"] = coordonnees_valides

print("\n========== BILAN GEOGRAPHIQUE ==========")

print("Total établissements-années :", len(etablissements))

print(
    "Coordonnées valides :",
    etablissements["coordonnees_valides"].sum()
)

print(
    "Coordonnées invalides ou non converties :",
    (~etablissements["coordonnees_valides"]).sum()
)

print("\nCoordonnées valides par année :")

print(
    etablissements.groupby("annee")["coordonnees_valides"]
    .agg(["sum", "count"])
)

print("\nExemples de coordonnées converties :")

print(
    etablissements[
        [
            "annee",
            "code_epsg",
            "longitude",
            "latitude",
            "coordonnees_valides"
        ]
    ].head(15).to_string(index=False)
)


# ==========================================
# 4. VALIDATION GEOGRAPHIQUE
# ==========================================

# Zones approximatives de France métropolitaine et DROM
zones_france = [
    (-6, 10, 41, 52),       # Métropole et Corse
    (-62, -60, 14, 17),     # Guadeloupe
    (-62, -60, 13, 15),     # Martinique
    (-55, -51, 2, 6),       # Guyane
    (55, 56, -22, -20),     # La Réunion
    (44, 46, -14, -12),     # Mayotte
]

etablissements["position_france"] = False

for lon_min, lon_max, lat_min, lat_max in zones_france:

    masque = (
        etablissements["longitude"].between(lon_min, lon_max)
        & etablissements["latitude"].between(lat_min, lat_max)
    )

    etablissements.loc[masque, "position_france"] = True

print("\n========== VALIDATION FRANCE ==========")

print(
    "Positions plausibles :",
    etablissements["position_france"].sum()
)

print(
    "Positions hors zones ou non converties :",
    (~etablissements["position_france"]).sum()
)

print("\nPositions hors zones par année :")

print(
    etablissements.loc[
        ~etablissements["position_france"]
    ].groupby("annee").size()
)

print("\nExemples de positions problématiques :")

print(
    etablissements.loc[
        ~etablissements["position_france"],
        [
            "annee",
            "nom_etablissement",
            "code_epsg",
            "coordonnees_x",
            "coordonnees_y",
            "longitude",
            "latitude"
        ]
    ].head(15).to_string(index=False)
)


# ==========================================
# 5. NETTOYAGE DES EMISSIONS IREP
# ==========================================

# Conserver les identifiants comme texte
etablissements["identifiant"] = etablissements["identifiant"].astype("string")
etablissements["numero_siret"] = etablissements["numero_siret"].astype("string")
emissions["identifiant"] = emissions["identifiant"].astype("string")

# Nettoyer les espaces autour des identifiants
etablissements["identifiant"] = etablissements["identifiant"].str.strip()
etablissements["numero_siret"] = etablissements["numero_siret"].str.strip()
emissions["identifiant"] = emissions["identifiant"].str.strip()

# Conserver la valeur brute de la quantité
emissions["quantite_originale"] = emissions["quantite"]

# Identifier les déclarations sous seuil
emissions["sous_seuil"] = (
    emissions["quantite"]
    .astype("string")
    .str.strip()
    .eq("< seuil")
    .fillna(False)
)

# Convertir uniquement les quantités numériques
emissions["quantite_kg_an"] = pd.to_numeric(
    emissions["quantite"]
    .astype("string")
    .str.strip()
    .str.replace(",", ".", regex=False),
    errors="coerce"
)

# Vérifier l'unité
emissions["unite_kg_an"] = (
    emissions["unite"]
    .astype("string")
    .str.strip()
    .eq("kg/an")
    .fillna(False)
)

# Ne pas interpréter une autre unité comme des kg/an
emissions.loc[
    ~emissions["unite_kg_an"],
    "quantite_kg_an"
] = np.nan

emissions["quantite_numerique"] = emissions["quantite_kg_an"].notna()

emissions["quantite_non_renseignee"] = (
    ~emissions["sous_seuil"]
    & ~emissions["quantite_numerique"]
)

print("\n========== BILAN NETTOYAGE EMISSIONS ==========")

print("Total émissions :", len(emissions))
print("Quantités numériques :", emissions["quantite_numerique"].sum())
print("Déclarations sous seuil :", emissions["sous_seuil"].sum())
print("Autres valeurs non renseignées :", emissions["quantite_non_renseignee"].sum())

print("\nBilan par année :")

print(
    emissions.groupby("annee")[
        ["quantite_numerique", "sous_seuil", "quantite_non_renseignee"]
    ].sum().to_string()
)

print("\nUnités rencontrées :")
print(emissions["unite"].value_counts(dropna=False).to_string())

print("\nQuantités numériques négatives :")
print((emissions["quantite_kg_an"] < 0).sum())


# ==========================================
# 6. VERIFICATION DES IDENTIFIANTS IREP
# ==========================================

# Les chaînes vides doivent être considérées comme manquantes
for df in [etablissements, emissions]:
    df["identifiant"] = df["identifiant"].replace("", pd.NA)

# Identifiant manquant
etablissements["id_manquant"] = etablissements["identifiant"].isna()
emissions["id_manquant"] = emissions["identifiant"].isna()

# Doublons uniquement parmi les identifiants renseignés
etablissements["id_duplique"] = (
    etablissements["identifiant"].notna()
    & etablissements.duplicated(
        subset=["annee", "identifiant"],
        keep=False
    )
)

print("\n========== CONTROLE IDENTIFIANTS ==========")

print("Établissements sans identifiant :",
      etablissements["id_manquant"].sum())

print("Émissions sans identifiant :",
      emissions["id_manquant"].sum())

print("Lignes établissements avec ID dupliqué :",
      etablissements["id_duplique"].sum())

print("\nBilan par année :")

print(
    etablissements.groupby("annee")[
        ["id_manquant", "id_duplique"]
    ].sum().to_string()
)

print("\nIdentifiants manquants dans les émissions par année :")

print(
    emissions.groupby("annee")["id_manquant"]
    .sum().to_string()
)

# Vérifier la correspondance des émissions
# avec les établissements de la même année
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

print("\nÉmissions avec établissement correspondant :",
      emissions["etablissement_trouve"].sum())

print("Émissions sans établissement correspondant :",
      (~emissions["etablissement_trouve"]).sum())



# ==========================================
# 7. FUSION ET SAUVEGARDE DES DONNEES IREP
# ==========================================

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Informations géographiques à récupérer
colonnes_geo = [
    "annee",
    "identifiant",
    "longitude",
    "latitude",
    "position_france"
]

# Une seule ligne par établissement et par année
etablissements_geo = etablissements.loc[
    etablissements["identifiant"].notna(),
    colonnes_geo
].copy()

# Vérification avant fusion
assert not etablissements_geo.duplicated(
    ["annee", "identifiant"]
).any(), "Doublons dans les identifiants !"

# Éviter de fusionner les identifiants manquants
emissions_avec_id = emissions.loc[
    emissions["identifiant"].notna()
].copy()

emissions_sans_id = emissions.loc[
    emissions["identifiant"].isna()
].copy()

# Fusion des émissions avec les coordonnées
emissions_avec_id = emissions_avec_id.merge(
    etablissements_geo,
    on=["annee", "identifiant"],
    how="left",
    validate="many_to_one"
)

# Conserver les émissions sans identifiant
emissions_finales = pd.concat(
    [emissions_avec_id, emissions_sans_id],
    ignore_index=True
)

# Restaurer l'ordre initial des observations
emissions_finales = emissions_finales.sort_index()

# Ne jamais utiliser une position non validée
emissions_finales["position_france"] = (
    emissions_finales["position_france"]
    .fillna(False)
    .astype(bool)
)

# Sauvegarde des établissements
chemin_etablissements = (
    PROCESSED_DIR / "etablissements_irep_2015_2024.csv"
)

etablissements.to_csv(
    chemin_etablissements,
    index=False
)

# Sauvegarde des émissions
chemin_emissions = (
    PROCESSED_DIR / "emissions_irep_2015_2024.csv"
)

emissions_finales.to_csv(
    chemin_emissions,
    index=False
)

print("\n========== SAUVEGARDE IREP ==========")

print("Fichier établissements :", chemin_etablissements)
print("Nombre de lignes :", len(etablissements))

print("\nFichier émissions :", chemin_emissions)
print("Nombre de lignes :", len(emissions_finales))

print("\nÉmissions avec coordonnées françaises plausibles :")
print(emissions_finales["position_france"].sum())

print("\nÉmissions sans coordonnées françaises plausibles :")
print((~emissions_finales["position_france"]).sum())

assert len(etablissements) == 113902
assert len(emissions_finales) == 296360

print("\nVérification des nombres de lignes : OK")