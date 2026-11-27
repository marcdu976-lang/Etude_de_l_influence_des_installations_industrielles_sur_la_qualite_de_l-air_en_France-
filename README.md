# Influence des installations industrielles sur la qualité de l'air en France (2015–2024)

**Projet Python pour la Data Science — ENSAE Paris — 2026–2027**

## Présentation du projet

La pollution atmosphérique constitue un enjeu majeur de santé publique et de protection de l'environnement. Parmi les différentes sources de pollution, les activités industrielles occupent une place importante, aux côtés du trafic routier, du chauffage résidentiel et d'autres activités humaines.

Ce projet étudie la relation entre la présence d'installations industrielles et les concentrations de polluants atmosphériques mesurées en France entre 2015 et 2024.

Notre étude s'articule autour de trois questions :

- Comment les concentrations de polluants atmosphériques ont-elles évolué entre 2015 et 2024 ?
- Les stations situées à proximité d'un plus grand nombre d'installations industrielles présentent-elles des concentrations plus élevées ?
- Dans quelle mesure ces relations persistent-elles lorsque l'on tient compte des caractéristiques des stations et de la densité démographique ?

L'analyse porte principalement sur cinq polluants : le dioxyde d'azote (NO₂), les particules fines (PM10 et PM2.5), le dioxyde de soufre (SO₂) et l'ozone (O₃).

## Sources de données

Le projet repose sur le croisement de quatre sources de données publiques.

| Source | Description |
|---|---|
| [Geod'Air](https://www.geodair.fr/) | Concentrations annuelles de polluants atmosphériques mesurées par les stations de surveillance et produites par les AASQA. |
| [IREP – Géorisques](https://www.georisques.gouv.fr/donnees/bases-de-donnees/installations-industrielles-rejetant-des-polluants) | Déclarations annuelles d'émissions polluantes et localisation des établissements déclarants. Licence Ouverte 2.0. |
| [ICPE – Géorisques](https://www.georisques.gouv.fr/donnees/bases-de-donnees/installations-industrielles) | Localisation et caractéristiques des installations industrielles. Licence Ouverte 2.0, sauf mention contraire. |
| [ADEME – SINOE®-Déchets](https://data.sinoe-dechets.ademe.fr/datasets/geo-pop-communes) | Données de population communale issues de l'INSEE et de l'ADEME. Licence Ouverte 2.0. |

Les organismes producteurs des données atmosphériques sont : Air Breizh, Air Pays de la Loire, Airparif, Atmo Auvergne-Rhône-Alpes, Atmo Bourgogne-Franche-Comté, Atmo Grand Est, Atmo Guyane, Atmo Hauts-de-France, Atmo Normandie, Atmo Nouvelle-Aquitaine, Atmo Occitanie, Atmo Réunion, AtmoSud, Gwad'Air, Hawa Mayotte, Lig'Air, Madininair et Qualitair Corse.

Deux ressources complémentaires sont utilisées :

- [API Géo](https://geo.api.gouv.fr/) pour le rattachement géographique des stations aux communes.
- [France GeoJSON](https://github.com/gregoiredavid/france-geojson) pour la représentation cartographique des régions françaises.


## Méthodologie

Le projet est organisé en quatre grandes parties.

### 1. Collecte et présentation des données

- Chargement des données atmosphériques, industrielles et démographiques.
- Téléchargement automatisé des données IREP.
- Exploration des bases et identification des problèmes de qualité des données.

### 2. Préparation des bases d'analyse

- Nettoyage et harmonisation des données.
- Sélection des observations atmosphériques exploitables.
- Harmonisation des coordonnées géographiques.
- Construction d'indicateurs de proximité industrielle dans des rayons de 5, 10 et 20 km autour des stations, à l'aide de la distance de Haversine et de l'algorithme BallTree.
- Rattachement des stations aux communes et intégration de la densité démographique.
- Validation et sauvegarde des bases finales.

### 3. Analyse statistique et économétrique

- Analyse descriptive des concentrations et comparaison selon les caractéristiques des stations.
- Étude de l'évolution temporelle des concentrations, notamment à partir d'un panel équilibré de stations.
- Analyse spatiale et cartographie des concentrations et de la proximité industrielle.
- Estimation de modèles de régression linéaire avec variables de contrôle et erreurs standards regroupées par station.
- Analyse de sensibilité au choix du rayon de proximité industrielle.
- Prise en compte de la densité démographique.

### 4. Discussion et conclusion

Synthèse des résultats, discussion des limites méthodologiques et présentation des pistes de prolongement de l'étude.

## Principaux résultats

L'analyse met en évidence une diminution des concentrations de NO₂, PM10, PM2.5 et SO₂ entre 2015 et 2024, tandis que les concentrations d'ozone restent relativement stables.

Les modèles économétriques révèlent une association positive entre le nombre d'établissements industriels déclarants à proximité des stations et les concentrations de NO₂, PM10, PM2.5 et SO₂. Ces associations restent statistiquement significatives après l'introduction de la densité démographique.

Pour l'ozone, la relation initialement négative n'est plus statistiquement significative après la prise en compte de cette variable.

Ces résultats mettent en évidence des associations statistiques, mais ne permettent pas d'établir un lien de causalité entre la présence industrielle et les concentrations observées.

## Organisation du dépôt

Le fichier `main.ipynb` constitue le point d'entrée du projet. Il contient l'ensemble de la démarche, depuis la collecte des données jusqu'à l'interprétation des résultats.

Les fonctions de traitement, de visualisation et de modélisation sont regroupées dans des modules Python afin de faciliter la lecture du notebook et la réutilisation du code.

### Fichiers principaux

| Fichier ou dossier | Description |
|---|---|
| `main.ipynb` | Notebook principal contenant l'intégralité de l'étude. |
| `scripts/` | Modules Python utilisés dans le notebook. |
| `data/raw/` | Données brutes. |
| `data/processed/` | Bases finales et correspondance stations-communes. |
| `requirements.txt` | Dépendances Python et versions utilisées. |
| `.gitignore` | Règles d'exclusion des fichiers locaux et temporaires. |

### Modules Python

| Module | Rôle |
|---|---|
| `download_data.py` | Téléchargement et extraction des données IREP. |
| `traitement_air.py` | Nettoyage et préparation des données atmosphériques. |
| `traitement_irep.py` | Préparation des données d'émissions industrielles. |
| `traitement_icpe.py` | Préparation des données des installations industrielles. |
| `traitement_population.py` | Traitement des données démographiques et rattachement communal. |
| `exposition.py` | Construction des indicateurs de proximité industrielle. |
| `analyse_descriptive.py` | Statistiques descriptives et visualisations. |
| `analyse_temporelle.py` | Étude des évolutions temporelles et construction des panels. |
| `analyse_spatiale.py` | Analyse géographique et cartographie. |
| `modelisation.py` | Estimation et comparaison des modèles économétriques. |

## Installation et exécution

Le projet a été développé sur SSP Cloud, dans un environnement VS Code utilisant Python 3.13.15.

### 1. Cloner le dépôt

```bash
git clone https://github.com/marcdu976-lang/Etude_de_l_influence_des_installations_industrielles_sur_la_qualite_de_l-air_en_France-.git
cd Etude_de_l_influence_des_installations_industrielles_sur_la_qualite_de_l-air_en_France-
```

### 2. Créer un environnement virtuel

```bash
python -m venv .venv
source .venv/bin/activate
```

Sous Windows :

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Installer les dépendances

```bash
python -m pip install -r requirements.txt
```

Les versions des bibliothèques utilisées sont précisées dans le fichier `requirements.txt`.

### 4. Exécuter le notebook

Ouvrir le fichier `main.ipynb` dans VS Code avec l'extension Jupyter, sélectionner le kernel correspondant à l'environnement virtuel, puis exécuter toutes les cellules avec **Run All**.

Le notebook doit être exécuté depuis la racine du dépôt.

## Reproductibilité

Les données brutes atmosphériques, les données ICPE, les données démographiques et le fichier de correspondance entre les stations et les communes sont directement disponibles dans le dépôt.

Les données IREP, plus volumineuses, sont téléchargées automatiquement lors de l'exécution du notebook lorsqu'elles ne sont pas déjà présentes localement.

Les bases finales sont également disponibles dans le dossier `data/processed/` :

- `base_air_irep_icpe_2015_2024.csv`
- `base_air_population_2015_2024.csv`
- `stations_air_communes.csv`

Une connexion Internet est nécessaire pour le téléchargement des données IREP manquantes et des fonds cartographiques. La durée de la première exécution dépend notamment du téléchargement des données.

Le notebook a été exécuté intégralement après redémarrage du kernel dans l'environnement de développement, sans erreur.

## Auteurs

- Vincent Feraille
- Marc Ahouansou
- Wissem Ben Abdallah

**ENSAE Paris — Année universitaire 2026–2027**

Projet réalisé dans le cadre du cours Python pour la Data Science.
