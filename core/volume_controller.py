"""
Module de contrôle du volume système pour Linux (compatible Pop!_OS, Ubuntu, Debian).
Convertit la distance entre le pouce et l'index en niveau sonore (0% à 100%).
Détecte automatiquement l'outil audio disponible (pactl pour PulseAudio/PipeWire ou amixer pour ALSA).
Affiche un message clair en cas d'indisponibilité au lieu de planter.
"""

import shutil
import subprocess
import time
import config
from utils.helpers import calculate_distance_2d, map_range


class VolumeController:
    """Gère le réglage du volume système via les utilitaires audio Linux."""

    def __init__(self):
        """Détecte l'utilitaire audio disponible sur la machine."""
        self.backend = None
        self.status_message = ""
        self.current_volume_percent = 50
        self.last_update_time = 0.0
        self.min_update_interval = 0.08  # Limite le nombre d'appels système par seconde

        self._detect_audio_backend()

    def _detect_audio_backend(self):
        """Vérifie la présence de pactl ou amixer sur le système Linux."""
        if shutil.which("pactl") is not None:
            self.backend = "pactl"
            self.status_message = "Audio connecté via pactl (PulseAudio/PipeWire)"
        elif shutil.which("amixer") is not None:
            self.backend = "amixer"
            self.status_message = "Audio connecté via amixer (ALSA)"
        else:
            self.backend = None
            self.status_message = "Aucun outil audio trouvé (pactl ou amixer requis)."

    def is_available(self):
        """Indique si un gestionnaire de son est utilisable."""
        return self.backend is not None

    def get_status_message(self):
        """Retourne le message d'état du module audio."""
        return self.status_message

    def calculate_volume_from_delta_x(self, delta_x):
        """
        Calcule le volume sonore à partir de l'écart horizontal (axe X) entre les deux index.
        
        :param delta_x: Écart horizontal absolu normalisé |x1 - x2|
        :return: Pourcentage entier entre 0% et 100%
        """
        volume_pct = map_range(
            delta_x,
            config.TWO_HANDS_X_MIN,
            config.TWO_HANDS_X_MAX,
            0,
            100
        )
        return int(volume_pct)

    def calculate_volume_from_landmarks(self, landmarks):
        """
        Calcule le pourcentage de volume (0 à 100%) à partir de l'écart pouce-index.
        
        :param landmarks: Liste des 21 repères de la main
        :return: Pourcentage entier entre 0 et 100
        """
        bout_pouce = (landmarks[config.THUMB_TIP]["norm_x"], landmarks[config.THUMB_TIP]["norm_y"])
        bout_index = (landmarks[config.INDEX_TIP]["norm_x"], landmarks[config.INDEX_TIP]["norm_y"])

        distance = calculate_distance_2d(bout_pouce, bout_index)

        # Projection de la distance physique sur l'intervalle 0% à 100%
        volume_pct = map_range(
            distance,
            config.VOLUME_MIN_DISTANCE,
            config.VOLUME_MAX_DISTANCE,
            0,
            100
        )
        return int(volume_pct)

    def set_system_volume(self, volume_percent):
        """
        Applique le niveau sonore au système d'exploitation Linux.
        
        :param volume_percent: Entier entre 0 et 100
        :return: True si appliqué avec succès, False sinon
        """
        if not self.is_available():
            return False

        # Limitation de la fréquence des appels système pour garder l'application fluide
        maintenant = time.time()
        if (maintenant - self.last_update_time) < self.min_update_interval:
            return False

        # Vérification si le volume a changé d'au moins 2%
        if abs(volume_percent - self.current_volume_percent) < 2:
            return False

        valeur = max(0, min(100, int(volume_percent)))

        try:
            if self.backend == "pactl":
                # Commande standard pour PipeWire / PulseAudio sur Pop!_OS / Ubuntu
                subprocess.run(
                    ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{valeur}%"],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            elif self.backend == "amixer":
                # Commande standard ALSA
                subprocess.run(
                    ["amixer", "-D", "pulse", "sset", "Master", f"{valeur}%"],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )

            self.current_volume_percent = valeur
            self.last_update_time = maintenant
            return True
        except Exception as erreur:
            self.status_message = f"Erreur audio: {erreur}"
            return False
