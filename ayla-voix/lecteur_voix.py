"""Ayla-voix : lecteur vocal, programme séparé et persistant, piloté par
A.Y.L.A. (core/vocal.py) uniquement par son entrée et sa sortie standard.

Copyright (C) 2026 BonkorAccessories
Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le
modifier selon les termes de la GNU General Public License version 3, ou
(à votre choix) toute version ultérieure, publiée par la Free Software
Foundation. Il est distribué SANS AUCUNE GARANTIE. Voir le fichier LICENSE.

Ce fichier ne doit JAMAIS importer le code d'Ayla (`core`, `modules`) :
c'est ce qui en fait un programme à part (il utilise Kokoro, phonemizer et
espeak-ng, sous GPL). Tout ce qu'il lui faut arrive au lancement :

    python lecteur_voix.py <moteur_prechargé> '<réglages JSON>'

réglages = {"par_langue": {...}, "kokoro_vitesse": 1.0 (section voix de la
config d'Ayla), "cultures": {"fr": "fr-FR", ...} (voix Windows),
"dossier_modeles": "chemin des modèles de voix"}.

Garde les
modèles de voix chargés en mémoire entre deux lectures (Kokoro met ~2 s
à se charger : impossible de le recharger à chaque phrase). Pour couper
la voix, core/vocal.py tue ce processus et en relance un neuf : c'est le
seul arrêt fiable (pas de coopération à attendre d'une bibliothèque
audio en pleine lecture).

Protocole (une ligne JSON par message, UTF-8) :
- stdin  : {"texte": "...", "moteur": "kokoro"|"edge"|"google"|"piper"|"windows",
            "langue": "fr"|"en"|"tr"|"es"|"de"}
- stdout : {"evenement": "pret"} au démarrage,
           {"evenement": "debut", "delai_s": ...} au premier son,
           {"evenement": "niveau", "rms": 0..1} par bloc de ~60 ms joué
           (anime la sphère vocale de l'interface),
           {"evenement": "fin", "moteurs": [...], "repli": bool, "erreurs": [...]}
           après chaque lecture.
Fin du processus quand stdin se ferme (serveur arrêté).

Le texte reçu est déjà nettoyé (vocal.nettoyer_pour_voix). Il est découpé
en phrases : la phrase N joue pendant que la N+1 est calculée, pour que
la voix démarre vite même sur une longue réponse.

Chaîne de repli par moteur choisi (premier moteur qui fonctionne, phrase
par phrase) :
- kokoro : kokoro -> piper -> windows   (local, rien ne sort du PC)
- edge   : edge -> kokoro -> piper -> windows
- google : google -> kokoro -> piper -> windows
- piper  : piper -> windows
- windows: windows
Edge (serveurs Microsoft) et Google (gTTS, service de Google Traduction)
sont les SEULS moteurs qui envoient du texte hors du PC : ils ne sont
utilisés que s'ils sont explicitement choisis, jamais en repli d'un autre
moteur. Google donne notamment une voix féminine turque (Piper n'en a
qu'une masculine, Edge est bloqué en 403 depuis le 2026-10-11).

Langue : chaque moteur prend la voix de la langue demandée
(réglages reçus au lancement, par_langue ; Windows : voix de cette culture).
Un moteur sans voix pour cette langue est simplement sauté, sans être
marqué en échec (ex. turc avec Kokoro -> Piper turc).
"""
from __future__ import annotations

import asyncio
import json
import os
import queue
import re
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

import numpy as np

LANGUE_PAR_DEFAUT = "fr"
_MME = 0  # pilote audio de base de Windows : chaque appareil une seule fois
_EXCLUS_AUDIO = ("Mappeur de sons Microsoft", "Microsoft Sound Mapper")


def _reglages_lancement() -> dict:
    try:
        return json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    except ValueError:
        return {}


REGLAGES = _reglages_lancement()
DOSSIER_MODELES = Path(REGLAGES.get("dossier_modeles") or Path(__file__).resolve().parent.parent / "modeles_voix")

CHAINES_REPLI = {
    "kokoro": ["kokoro", "piper", "windows"],
    "edge": ["edge", "kokoro", "piper", "windows"],
    "google": ["google", "kokoro", "piper", "windows"],
    "piper": ["piper", "windows"],
    "windows": ["windows"],
}
# Un moteur en échec (réseau coupé, fichier manquant...) est sauté pendant
# ce délai avant d'être retenté.
_DELAI_APRES_ECHEC_S = 60
# Kokoro est jugé "trop lent" pour cette machine s'il calcule moins vite
# que le temps réel sur 2 phrases d'affilée : on passe alors au moteur
# suivant pour le reste de la vie du processus.
_PHRASES_LENTES_MAX = 2
_TAILLE_MORCEAU_MAX = 220
_TAILLE_PIECE_MAX = 110


def _emettre(message: dict) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _index_sortie(nom: str, pa) -> int | None:
    """Numéro PyAudio de la sortie son `nom` ; None = celle par défaut de
    Windows (aucun choix, ou appareil débranché)."""
    if not nom:
        return None
    for i in range(pa.get_device_count()):
        info = pa.get_device_info_by_index(i)
        if (info["hostApi"] == _MME and info["maxOutputChannels"] > 0
                and info["name"] == nom and not nom.startswith(_EXCLUS_AUDIO)):
            return i
    return None


def decouper_en_morceaux(texte: str) -> list[str]:
    """Découpe le texte en morceaux de taille CROISSANTE : le premier est
    une seule phrase (la voix démarre vite), puis chaque morceau fait au
    plus le double du précédent. Comme Kokoro calcule ~2,5x plus vite que
    le temps réel sur ce PC, le morceau N+1 est prêt avant la fin de la
    lecture du morceau N : pas de blanc entre deux morceaux. Les phrases
    trop longues sont d'abord recoupées aux virgules."""
    phrases = [p.strip() for p in re.split(r"(?<=[.!?…;:])\s+", texte) if p.strip()]
    pieces: list[str] = []
    for phrase in phrases:
        while len(phrase) > _TAILLE_PIECE_MAX:
            coupure = phrase.rfind(", ", 0, _TAILLE_PIECE_MAX)
            if coupure <= 0:
                coupure = phrase.rfind(" ", 0, _TAILLE_PIECE_MAX)
            if coupure <= 0:
                coupure = _TAILLE_PIECE_MAX
            pieces.append(phrase[:coupure + 1].strip())
            phrase = phrase[coupure + 1:].strip()
        if phrase:
            pieces.append(phrase)

    morceaux: list[str] = []
    for piece in pieces:
        if len(morceaux) >= 2:
            limite = min(_TAILLE_MORCEAU_MAX, 2 * len(morceaux[-2]) + 10)
            if len(morceaux[-1]) + 1 + len(piece) <= limite:
                morceaux[-1] += " " + piece
                continue
        morceaux.append(piece)
    return morceaux


class Moteurs:
    """Synthèse d'un morceau de texte -> (audio int16 mono, fréquence)."""

    def __init__(self):
        self.reglages = REGLAGES
        self._modele_kokoro = None
        self._modeles_piper: dict = {}
        self._voix_windows: list | None = None
        self._echecs: dict[str, float] = {}
        self._phrases_lentes = 0
        self.kokoro_trop_lent = False

    def disponible(self, moteur: str) -> bool:
        if moteur == "kokoro" and self.kokoro_trop_lent:
            return False
        return time.monotonic() - self._echecs.get(moteur, -1e9) > _DELAI_APRES_ECHEC_S

    def _voix(self, langue: str) -> dict:
        return (self.reglages.get("par_langue") or {}).get(langue) or {}

    def a_une_voix(self, moteur: str, langue: str) -> bool:
        """Le moteur a-t-il une voix pour cette langue ? Sinon il est sauté
        (pas un échec : il reste disponible pour les autres langues)."""
        voix = self._voix(langue)
        if moteur == "piper":
            return bool(voix.get("piper")) and (DOSSIER_MODELES / f"{voix['piper']}.onnx").exists()
        if moteur == "windows":
            return self._id_voix_windows(langue) is not None
        return bool(voix.get(moteur))

    def synthetiser(self, moteur: str, texte: str, langue: str = LANGUE_PAR_DEFAUT) -> tuple[np.ndarray, int]:
        try:
            return getattr(self, f"_{moteur}")(texte, langue)
        except Exception:
            self._echecs[moteur] = time.monotonic()
            raise

    def precharger(self, moteur: str) -> None:
        try:
            if moteur == "kokoro":
                self._charger_kokoro()
            elif moteur == "piper":
                self._charger_piper(self._voix(LANGUE_PAR_DEFAUT).get("piper", "fr_FR-siwis-medium"))
        except Exception:
            self._echecs[moteur] = time.monotonic()

    # -- Kokoro (local) ----------------------------------------------------

    def _charger_kokoro(self):
        if self._modele_kokoro is None:
            from kokoro_onnx import Kokoro
            self._modele_kokoro = Kokoro(
                str(DOSSIER_MODELES / "kokoro-v1.0.onnx"),
                str(DOSSIER_MODELES / "voices-v1.0.bin"),
            )
            self._modele_kokoro.create("Bonjour.", voice="ff_siwis", lang="fr-fr")
        return self._modele_kokoro

    def _kokoro(self, texte: str, langue: str) -> tuple[np.ndarray, int]:
        kokoro = self._charger_kokoro()
        voix = self._voix(langue)
        debut = time.perf_counter()
        audio, frequence = kokoro.create(
            texte, voice=voix["kokoro"],
            speed=float(self.reglages.get("kokoro_vitesse", 1.0)), lang=voix.get("kokoro_langue", "fr-fr"),
        )
        calcul, duree = time.perf_counter() - debut, len(audio) / frequence
        self._phrases_lentes = self._phrases_lentes + 1 if calcul > duree else 0
        if self._phrases_lentes >= _PHRASES_LENTES_MAX:
            self.kokoro_trop_lent = True
        return _en_int16(audio), frequence

    # -- Piper (local) -----------------------------------------------------

    def _charger_piper(self, nom: str):
        if nom not in self._modeles_piper:
            from piper import PiperVoice
            self._modeles_piper[nom] = PiperVoice.load(str(DOSSIER_MODELES / f"{nom}.onnx"))
        return self._modeles_piper[nom]

    def _piper(self, texte: str, langue: str) -> tuple[np.ndarray, int]:
        morceaux = list(self._charger_piper(self._voix(langue)["piper"]).synthesize(texte))
        if not morceaux:
            raise RuntimeError("Piper n'a produit aucun son.")
        return np.concatenate([m.audio_int16_array for m in morceaux]), morceaux[0].sample_rate

    # -- Edge (en ligne, Microsoft) ----------------------------------------

    def _edge(self, texte: str, langue: str) -> tuple[np.ndarray, int]:
        import edge_tts
        import miniaudio

        async def recevoir() -> bytes:
            communication = edge_tts.Communicate(
                texte, self._voix(langue)["edge"],
                connect_timeout=5, receive_timeout=15,
            )
            mp3 = bytearray()
            async for bloc in communication.stream():
                if bloc["type"] == "audio":
                    mp3.extend(bloc["data"])
            return bytes(mp3)

        mp3 = asyncio.run(recevoir())
        if not mp3:
            raise RuntimeError("Edge n'a renvoyé aucun son.")
        decode = miniaudio.decode(mp3, nchannels=1, sample_rate=24000)
        return np.frombuffer(decode.samples.tobytes(), dtype=np.int16), 24000

    # -- Google (en ligne, gTTS : texte envoyé à Google) --------------------

    def _google(self, texte: str, langue: str) -> tuple[np.ndarray, int]:
        import io
        import miniaudio
        from gtts import gTTS

        mp3 = io.BytesIO()
        gTTS(texte, lang=self._voix(langue)["google"], timeout=10).write_to_fp(mp3)
        decode = miniaudio.decode(mp3.getvalue(), nchannels=1, sample_rate=24000)
        return np.frombuffer(decode.samples.tobytes(), dtype=np.int16), 24000

    # -- Voix Windows SAPI (local, dernier recours) --------------------------

    def _id_voix_windows(self, langue: str) -> str | None:
        """Voix SAPI installée pour cette langue : son identifiant contient
        la culture (ex. ...\\TTS_MS_FR-FR_HORTENSE_11.0)."""
        if self._voix_windows is None:
            try:
                import pyttsx3
                self._voix_windows = [v.id for v in pyttsx3.init().getProperty("voices")]
            except Exception as erreur:   # sinon la voix Windows est sautée sans aucune trace
                print(f"[voix] voix Windows illisibles : {erreur!r}", file=sys.stderr, flush=True)
                self._voix_windows = []
        cultures = self.reglages.get("cultures") or {}
        culture = (cultures.get(langue) or cultures.get(LANGUE_PAR_DEFAUT) or "fr-FR").upper()
        return next((v for v in self._voix_windows if culture in v.upper()), None)

    def _windows(self, texte: str, langue: str) -> tuple[np.ndarray, int]:
        import pyttsx3
        descripteur, chemin = tempfile.mkstemp(suffix=".wav")
        os.close(descripteur)
        try:
            moteur = pyttsx3.init()
            moteur.setProperty("voice", self._id_voix_windows(langue))
            moteur.save_to_file(texte, chemin)
            moteur.runAndWait()
            with wave.open(chemin, "rb") as w:
                donnees = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
                if w.getnchannels() == 2:
                    donnees = donnees[::2]
                return donnees, w.getframerate()
        finally:
            os.remove(chemin)


def _rms(bloc: np.ndarray) -> float:
    """Volume efficace d'un bloc int16, ramené entre 0 et 1."""
    if not len(bloc):
        return 0.0
    return round(float(np.sqrt(np.mean((bloc.astype(np.float32) / 32768.0) ** 2))), 4)


def _en_int16(audio: np.ndarray) -> np.ndarray:
    return (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)


def lire(moteurs: Moteurs, texte: str, moteur_choisi: str, langue: str = LANGUE_PAR_DEFAUT,
         volume: int = 100, sortie: str = "") -> dict:
    gain = min(max(volume, 0), 100) / 100
    chaine = CHAINES_REPLI.get(moteur_choisi, CHAINES_REPLI["kokoro"])
    debut = time.perf_counter()
    file_audio: queue.Queue = queue.Queue(maxsize=3)
    utilises: list[str] = []
    erreurs: list[str] = []

    def producteur() -> None:
        for morceau in decouper_en_morceaux(texte):
            for moteur in chaine:
                if not moteurs.disponible(moteur) or not moteurs.a_une_voix(moteur, langue):
                    continue
                try:
                    file_audio.put(moteurs.synthetiser(moteur, morceau, langue))
                    if moteur not in utilises:
                        utilises.append(moteur)
                    break
                except Exception as e:
                    erreurs.append(f"{moteur} : {e}")
            else:
                erreurs.append(f"aucun moteur disponible pour un morceau (langue {langue})")
        file_audio.put(None)

    threading.Thread(target=producteur, daemon=True).start()

    import pyaudio
    audio_sortie = pyaudio.PyAudio()
    try:
        index_sortie = _index_sortie(sortie, audio_sortie)  # None = sortie par défaut
    except Exception:
        index_sortie = None
    flux, frequence_flux = None, None
    try:
        while (element := file_audio.get()) is not None:
            donnees, frequence = element
            if gain < 1:
                donnees = (donnees.astype(np.float32) * gain).astype(np.int16)
            if flux is None:
                _emettre({"evenement": "debut", "delai_s": round(time.perf_counter() - debut, 2)})
            if flux is None or frequence != frequence_flux:
                if flux is not None:
                    flux.stop_stream()
                    flux.close()
                flux = audio_sortie.open(format=pyaudio.paInt16, channels=1, rate=frequence, output=True,
                                         output_device_index=index_sortie)
                frequence_flux = frequence
            # Écrit par blocs de ~60 ms pour publier le volume de chacun
            # (sphère vocale de l'interface, via core/vocal.py).
            pas = max(1, int(frequence * 0.06))
            for i in range(0, len(donnees), pas):
                bloc = donnees[i:i + pas]
                _emettre({"evenement": "niveau", "rms": _rms(bloc)})
                flux.write(bloc.tobytes())
            # Petit silence entre deux morceaux, comme une respiration.
            _emettre({"evenement": "niveau", "rms": 0.0})
            flux.write(b"\x00\x00" * int(frequence * 0.12))
    finally:
        if flux is not None:
            flux.stop_stream()
            flux.close()
        audio_sortie.terminate()
    return {
        "moteurs": utilises,
        "repli": bool(utilises) and utilises != [moteur_choisi],
        "erreurs": erreurs,
    }


def main() -> None:
    moteurs = Moteurs()
    if len(sys.argv) > 1:
        # Le moteur de repli local est préchargé aussi quand Kokoro/Edge est
        # choisi : sinon un repli coûterait un chargement en pleine phrase.
        for moteur in CHAINES_REPLI.get(sys.argv[1], [])[:2]:
            moteurs.precharger(moteur)
    _emettre({"evenement": "pret"})
    for ligne in sys.stdin.buffer:
        try:
            demande = json.loads(ligne.decode("utf-8"))
            resultat = lire(moteurs, demande.get("texte", ""), demande.get("moteur", "kokoro"),
                            demande.get("langue", LANGUE_PAR_DEFAUT), int(demande.get("volume", 100)),
                            str(demande.get("sortie", "")))
        except Exception as e:
            resultat = {"moteurs": [], "repli": False, "erreurs": [str(e)]}
        _emettre({"evenement": "fin", **resultat})


if __name__ == "__main__":
    main()
