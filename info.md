# metar-taf

Affiche les METAR/TAF NOAA dans Home Assistant avec un rendu inspiré de [metar-taf.com](https://metar-taf.com) : badge VFR/MVFR/IFR/LIFR, cadran combiné rose des vents + anémomètre avec piste orientée, graphique des couches nuageuses, sparklines historiques.

Ce dépôt fournit deux composants distincts à installer via HACS :

- **Integration** `metar_taf` — sensors HA alimentés par l'API NOAA Aviation Weather (gratuite, sans clé).
- **Lovelace plugin** `metar-taf-card` — la carte qui exploite les attributs riches du sensor `*_raw`.

## Installation rapide

1. HACS → **Intégrations** → menu ⋮ → *Dépôts personnalisés* → ajouter `https://github.com/ticranou/ha-metar-taf` en catégorie **Integration**, installer **METAR/TAF**.
2. Recommencer en catégorie **Lovelace** sur la même URL pour récupérer la card.
3. Redémarrer Home Assistant, puis ajouter l'intégration via *Paramètres → Appareils & services* avec tes codes OACI (ex. `LFRM,LFRK,LFRD`).
4. Ajouter la ressource `/hacsfiles/ha-metar-taf/metar-taf-card.js` (HACS l'ajoute automatiquement) et coller une carte d'exemple.

Voir le [README complet](https://github.com/ticranou/ha-metar-taf) pour la configuration détaillée des pistes, options de la card, et la procédure d'installation manuelle.
