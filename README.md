# Mon Logiciel MIDI

Enregistreur MIDI simple pour Yamaha PSR-540 (et tout clavier MIDI-USB).

## Fonctionnalités V1
- Détection des sources MIDI
- Connexion au PSR-540 via câble MIDI-USB
- Enregistrement des notes : note, vélocité, durée
- Affichage timeline
- Export .mid

## Lancer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/main.py

## Objectif
Logiciel propre, simple, fini avant fin 2026. Pas de montage, juste l'enregistrement.