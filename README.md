# ha-metar-taf — intégration Home Assistant

Intégration HA qui récupère METAR + TAF officiels (NOAA Aviation Weather, gratuit, sans clé) pour une liste d'aéroports OACI et expose 10 sensors par station, dont un sensor `*_raw` riche en attributs (vent, couches nuageuses, ceiling, TAF, historique 24 h) consommé par la card Lovelace [metar-taf-card](https://github.com/ticranou/ha-metar-taf-card).

Stations testées : **LFRM** (Le Mans-Arnage), **LFRK** (Caen-Carpiquet), **LFRD** (Dinard-Pleurtuit). Toute station OACI à 4 lettres fonctionne.

## Architecture en deux dépôts

| Dépôt | Catégorie HACS | Rôle |
|---|---|---|
| **ha-metar-taf** (ce repo) | Integration | Sensors HA alimentés par NOAA |
| [ha-metar-taf-card](https://github.com/ticranou/ha-metar-taf-card) | Lovelace (Frontend) | Card visuelle qui consomme le sensor `*_raw` |

Les deux sont indépendants : tu peux n'utiliser que l'intégration (par ex. pour automatisations) sans la card.

## Installation

### Option A — via HACS (recommandé)

> Pré-requis : [HACS](https://hacs.xyz) installé.

1. HACS → **Intégrations** → ⋮ → *Dépôts personnalisés*.
   - URL : `https://github.com/ticranou/ha-metar-taf`, catégorie **Integration**, *Ajouter*.
   - Chercher **METAR/TAF** dans HACS et installer.
2. Pour la card visuelle, ajouter aussi le 2e repo :
   - HACS → **Frontend** → ⋮ → *Dépôts personnalisés*.
   - URL : `https://github.com/ticranou/ha-metar-taf-card`, catégorie **Lovelace**, *Ajouter*.
   - Chercher **metar-taf-card** et installer.
3. Redémarrer Home Assistant.
4. Continuer à *Configuration* ci-dessous.

### Option B — copie manuelle

1. Copier `custom_components/metar_taf/` → `/config/custom_components/metar_taf/`.
2. (Optionnel pour la card) Récupérer `metar-taf-card.js` depuis [ha-metar-taf-card](https://github.com/ticranou/ha-metar-taf-card) et le copier dans `/config/www/metar-taf-card/metar-taf-card.js`. Ajouter ensuite la ressource Lovelace `/local/metar-taf-card/metar-taf-card.js` (type Module JavaScript).
3. Redémarrer HA.

> Au premier démarrage, HA installe la dépendance Python `metar==1.11.0` (déclarée dans `manifest.json`). ~30 s ajoutées au boot.

## Configuration

*Paramètres → Appareils & services → + Ajouter une intégration → **METAR/TAF***. Saisir tes codes OACI séparés par des virgules :

```
LFRM,LFRK,LFRD
```

L'intégration crée 10 entités par station :

- `sensor.metar_<icao>_raw` — METAR brut, **avec tous les attributs riches** (utilisé par la card)
- `sensor.metar_<icao>_flight_category`
- `sensor.metar_<icao>_wind_direction` / `_wind_speed` / `_wind_gust`
- `sensor.metar_<icao>_visibility`, `_ceiling`
- `sensor.metar_<icao>_temperature`, `_dewpoint`, `_qnh`

## Utilisation avec la card

Voir [examples/lovelace.yaml](examples/lovelace.yaml) ou la [doc complète de la card](https://github.com/ticranou/ha-metar-taf-card).

```yaml
type: custom:metar-taf-card
entity: sensor.metar_lfrk_raw
runways:
  - { name: "13/31", heading: 130 }
default_runway: 0
show_taf: true
show_history: true
```

## Calcul de la catégorie de vol

Standard FAA, calculé à partir de la visibilité et du plafond (couche BKN/OVC la plus basse) :

| Catégorie | Plafond | Visibilité |
|---|---|---|
| **LIFR** (violet) | < 500 ft | < 1 sm |
| **IFR** (rouge) | < 1000 ft | < 3 sm |
| **MVFR** (bleu) | < 3000 ft | < 5 sm |
| **VFR** (vert) | ≥ 3000 ft | ≥ 5 sm |

## Dépannage

- **L'entité reste à `unavailable`** : vérifie le journal HA. NOAA répond 204 si l'OACI n'a pas de METAR récent.
- **La card dit "Entité introuvable"** : vérifie le nom dans *Outils de développement → États* (ICAO en minuscules dans l'ID).
- **Pas de rendu visuel** : ressource Lovelace non déclarée, ou cache (Ctrl+Shift+R).

## Limites connues (v0.1)

- Pas de prévisions horaires graphiques (METAR courant + TAF brut uniquement).
- Sparklines limitées à l'historique en mémoire (perdu au redémarrage HA). Pour un historique long terme, utilise les sensors individuels avec le recorder HA.
- Parser TAF basique : segmentation sur FM/BECMG/TEMPO/PROB, périodes affichées en brut.
