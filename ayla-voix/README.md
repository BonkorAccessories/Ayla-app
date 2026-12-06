# Ayla-voix

Lecteur vocal de l'assistant A.Y.L.A. : un petit programme à part, sous
licence **GNU GPL v3 ou ultérieure** (fichier `LICENSE`). Il lit du texte à
voix haute avec Kokoro (local), la voix de Windows, ou en ligne (Google,
Edge).

Ce dossier est la seule partie d'Ayla dont le code est publié. Le reste de
l'assistant est un programme distinct : il lance Ayla-voix et lui parle
uniquement par l'entrée et la sortie standard (une ligne JSON par message).

## Lancement

```
python lecteur_voix.py <moteur_préchargé> '<réglages JSON>'
```

- `moteur_préchargé` : `kokoro`, `edge`, `google`, `piper` ou `windows`.
- réglages : `{"par_langue": {"fr": {"kokoro": "ff_siwis", "google": "fr", ...}},
  "kokoro_vitesse": 1.0, "cultures": {"fr": "fr-FR"}, "dossier_modeles": "..."}`.

## Protocole

- Entrée : `{"texte": "...", "moteur": "kokoro", "langue": "fr", "volume": 100, "sortie": ""}`
- Sortie : `{"evenement": "pret"}`, puis pour chaque lecture `{"evenement": "debut"}`,
  des `{"evenement": "niveau", "rms": 0..1}` et `{"evenement": "fin", "moteurs": [...],
  "repli": false, "erreurs": []}`.

Le programme s'arrête quand son entrée standard se ferme.

## Dépendances

numpy, pyaudio, kokoro-onnx (+ phonemizer, espeak-ng), pyttsx3, gTTS,
edge-tts, miniaudio ; piper-tts en option.
