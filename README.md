# metar-taf — intégration Home Assistant + custom Lovelace card

Reproduit l'affichage du site [metar-taf.com](https://metar-taf.com) directement dans Home Assistant : badge VFR/MVFR/IFR/LIFR, rose des vents avec piste orientée, anémomètre, graphique des couches nuageuses, sparklines historiques, METAR brut, TAF.

Données depuis l'API publique **NOAA Aviation Weather** (`aviationweather.gov`) — gratuite, sans clé.

Stations testées : **LFRM** (Le Mans-Arnage), **LFRK** (Caen-Carpiquet), **LFRD** (Dinard-Pleurtuit). Toute station OACI à 4 lettres fonctionne.

## Aperçu de la structure

```
custom_components/metar_taf/   ← intégration Python (sensors)
www/metar-taf-card/            ← custom card Lovelace (un seul fichier JS)
examples/lovelace.yaml         ← cartes prêtes à coller pour LFRM/LFRK/LFRD
```

## Installation (HA en Docker via Portainer)

> Pré-requis : tu dois pouvoir accéder au volume `/config` de ton conteneur Home Assistant (par exemple via un partage SMB, un montage bind sur l'hôte, ou la console du conteneur dans Portainer).

### Option A — via HACS (recommandé)

> Pré-requis : [HACS](https://hacs.xyz) installé sur ton instance HA.

Le repo `ticranou/ha-metar-taf` héberge à la fois l'intégration Python et la card Lovelace. HACS demande de l'ajouter **deux fois**, en deux catégories différentes :

1. HACS → **Intégrations** → ⋮ (en haut à droite) → *Dépôts personnalisés*.
   - URL : `https://github.com/ticranou/ha-metar-taf`
   - Catégorie : **Integration**
   - Cliquer *Ajouter*, puis chercher **METAR/TAF** dans HACS et installer.
2. HACS → **Frontend** → ⋮ → *Dépôts personnalisés*.
   - URL : `https://github.com/ticranou/ha-metar-taf` (la même)
   - Catégorie : **Lovelace**
   - Cliquer *Ajouter*, chercher **metar-taf-card** et installer.
3. Redémarrer Home Assistant.
4. Continuer à l'étape **4. Ajouter l'intégration** ci-dessous.

> HACS expose la card sous `/hacsfiles/ha-metar-taf/metar-taf-card.js` et ajoute la ressource Lovelace automatiquement — tu peux sauter l'étape 5 (déclaration manuelle de la ressource) si tu installes via HACS.

### Option B — copie manuelle

#### 1. Localiser le dossier `/config`

Dans Portainer → ton conteneur HA → onglet **Inspect** ou **Volumes**, repère où `/config` est monté côté hôte (souvent `/var/lib/docker/volumes/...` ou un dossier de ton NUC type `/home/youruser/homeassistant`).

### 2. Copier les fichiers

Sur l'hôte (ou via un partage), copie :

```
custom_components/metar_taf/   →  <chemin>/config/custom_components/metar_taf/
www/metar-taf-card/            →  <chemin>/config/www/metar-taf-card/
```

Si le dossier `custom_components/` ou `www/` n'existe pas dans `/config`, crée-le.

### 3. Redémarrer Home Assistant

Paramètres → **Système** → **Redémarrer**.

> Au premier démarrage, HA installe automatiquement la dépendance Python `metar==1.11.0` (déclarée dans `manifest.json`). Cela peut ajouter ~30 s au boot.

## Étapes communes (HACS ou copie manuelle)

### 4. Ajouter l'intégration

Paramètres → **Appareils & services** → **+ Ajouter une intégration** → tape **METAR/TAF**.

Saisis tes codes OACI séparés par des virgules, par défaut :

```
LFRM,LFRK,LFRD
```

L'intégration crée 10 entités par station :

- `sensor.metar_<icao>_raw` — METAR brut, **avec tous les attributs riches** (utilisé par la card)
- `sensor.metar_<icao>_flight_category`
- `sensor.metar_<icao>_wind_direction` / `_wind_speed` / `_wind_gust`
- `sensor.metar_<icao>_visibility`, `_ceiling`
- `sensor.metar_<icao>_temperature`, `_dewpoint`, `_qnh`

### 5. Déclarer la ressource frontend

> Si tu as installé via HACS (Option A), HACS a normalement déjà ajouté la ressource pour toi sous `/hacsfiles/ha-metar-taf/metar-taf-card.js`. Vérifie dans *Tableaux de bord → Ressources* qu'elle est présente, sinon ajoute-la avec cette URL. Sinon (copie manuelle), suis les indications ci-dessous.

Paramètres → **Tableaux de bord** → menu ⋮ en haut à droite → **Ressources** → **+ Ajouter une ressource**.

- URL : `/local/metar-taf-card/metar-taf-card.js`
- Type : **Module JavaScript**

(Le dossier `www/` est exposé sous `/local/` par Home Assistant.)

### 6. Ajouter les cartes au tableau de bord

Édite ton tableau de bord et colle le contenu de [`examples/lovelace.yaml`](examples/lovelace.yaml), ou ajoute une carte manuelle :

```yaml
type: custom:metar-taf-card
entity: sensor.metar_lfrk_raw
runways:
  - { name: "13/31", heading: 130 }
  - { name: "13L/31R", heading: 130 }
default_runway: 0
show_taf: true
show_history: true
```

## Options de configuration de la card

| Option | Type | Défaut | Description |
|---|---|---|---|
| `entity` | string | — | **Obligatoire.** Doit pointer sur un `sensor.metar_<icao>_raw`. |
| `runways` | list | `[]` | Liste de pistes : `name` (label affiché) + `heading` (cap magnétique en degrés, 0–359). |
| `default_runway` | int | `0` | Index de la piste sélectionnée par défaut. |
| `show_taf` | bool | `true` | Affiche le bloc TAF sous le METAR. |
| `show_history` | bool | `true` | Affiche les 4 sparklines historiques (24 h glissantes max). |
| `theme` | `dark` \| `light` \| `auto` | `auto` | Force le thème ou suit celui de Home Assistant (`auto`). |
| `combined_dial` | bool | `true` | Fusionne rose des vents + anémomètre dans un cadran unique (anneau extérieur = vitesse, disque interne = direction & piste). Mettre `false` pour revenir aux deux cadrans séparés. |

## Calcul de la catégorie de vol

Standard FAA, calculé à partir de la visibilité et du plafond (couche BKN/OVC la plus basse) :

| Catégorie | Plafond | Visibilité |
|---|---|---|
| **LIFR** (violet) | < 500 ft | < 1 sm |
| **IFR** (rouge) | < 1000 ft | < 3 sm |
| **MVFR** (bleu) | < 3000 ft | < 5 sm |
| **VFR** (vert) | ≥ 3000 ft | ≥ 5 sm |

## Dépannage

- **L'entité reste à `unavailable`** : vérifie le journal HA (`Paramètres → Système → Journaux`). NOAA répond avec une 204 si le code OACI n'a pas de METAR récent.
- **La card affiche "Entité introuvable"** : vérifie le nom exact dans **Outils de développement → États**, l'ICAO est en minuscules dans l'ID d'entité.
- **Pas de rendu visuel** : ressource Lovelace probablement non déclarée, ou cache navigateur (Ctrl+Shift+R).
- **Pistes mal orientées** : `heading` est le cap magnétique de la piste basse (ex. piste 13/31 → 130 ; piste 04/22 → 40).

## Limites connues (v0.1)

- Pas de prévisions horaires graphiques (seulement le METAR courant + le TAF en texte).
- Sparklines limitées à l'historique en mémoire de l'intégration (perdu au redémarrage HA). Pour un historique long terme, utilise les sensors individuels avec le recorder HA.
- Le parser TAF ne fait que segmenter sur FM/BECMG/TEMPO/PROB ; les périodes sont affichées en brut.
