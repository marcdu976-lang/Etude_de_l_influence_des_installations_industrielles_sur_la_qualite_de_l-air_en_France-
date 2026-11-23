import time
 
import requests
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
 
URL = "https://recherche-entreprises.api.gouv.fr/search"
DEPARTEMENTS = ["75", "77", "78", "91", "92", "93", "94", "95"]
 
# Session avec nouvelles tentatives automatiques (coupures, 429, erreurs 5xx)
session = requests.Session()
session.headers["User-Agent"] = "usines-idf/1.0"
session.mount("https://", HTTPAdapter(max_retries=Retry(
    total=8, connect=8, read=8, backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
)))
 
resultats = []
for dept in DEPARTEMENTS:
    page = 1
    while True:
        r = session.get(URL, timeout=60, params={
            "departement": dept,
            "section_activite_principale": "C",  # industrie manufacturière
            "etat_administratif": "A",
            "per_page": 25,
            "page": page,
        })
        r.raise_for_status()
        data = r.json()
        resultats += data["results"]
        print(dept, page, "/", data["total_pages"])
        if page >= data["total_pages"]:
            break
        page += 1
        time.sleep(0.3)  # pause pour respecter la limite de l'API
 
df = pd.json_normalize(resultats)
df.to_csv("usines_idf.csv", index=False, encoding="utf-8")
