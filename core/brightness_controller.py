"""
Module de contrôle de la luminosité de l'écran pour Linux.
Prend en charge nativement COSMIC Desktop via son service D-Bus com.system76.CosmicSettingsDaemon,
ainsi que brightnessctl et l'interface standard Linux backlight.
Convertit l'écart vertical (axe Y) entre les deux index en niveau de luminosité (10% à 100%).
"""

import shutil
import subprocess
import time
import config
from utils.helpers import map_range


class BrightnessController:
    """Gère le réglage de la luminosité de l'écran sous Linux."""

    def __init__(self):
        """Détecte l'utilitaire ou le service D-Bus disponible pour la luminosité."""
        self.backend = None
        self.status_message = ""
        self.max_brightness = 100
        self.current_brightness_pct = 50
        self.last_update_time = 0.0
        self.min_update_interval = 0.08

        self._detect_backend()

    def _detect_backend(self):
        """Vérifie les mécanismes de luminosité disponibles."""
        # 1. Vérification du service D-Bus natif de COSMIC Desktop (Pop!_OS)
        try:
            res = subprocess.run(
                ["busctl", "--user", "get-property", "com.system76.CosmicSettingsDaemon",
                 "/com/system76/CosmicSettingsDaemon", "com.system76.CosmicSettingsDaemon", "MaxDisplayBrightness"],
                capture_output=True, text=True, check=True, timeout=1.0
            )
            morceaux = res.stdout.strip().split()
            if len(morceaux) >= 2 and morceaux[0] == "i":
                self.max_brightness = int(morceaux[1])
                self.backend = "cosmic"
                self.status_message = "Luminosité connectée via COSMIC D-Bus"
                return
        except Exception:
            pass

        # 2. Vérification de l'utilitaire brightnessctl
        if shutil.which("brightnessctl") is not None:
            self.backend = "brightnessctl"
            self.status_message = "Luminosité connectée via brightnessctl"
            return

        self.backend = "simulation"
        self.status_message = "Luminosité en mode simulation visuelle"

    def is_available(self):
        """Indique si un gestionnaire de luminosité est utilisable."""
        return self.backend is not None

    def get_status_message(self):
        """Retourne le message d'état du module de luminosité."""
        return self.status_message

    def calculate_brightness_from_delta(self, delta_y):
        """
        Calcule le pourcentage de luminosité à partir de l'écart vertical (axe Y) des deux index.
        
        :param delta_y: Écart vertical absolu normalisé |y1 - y2|
        :return: Pourcentage entier entre 10% et 100%
        """
        pct = map_range(
            delta_y,
            config.TWO_HANDS_Y_MIN,
            config.TWO_HANDS_Y_MAX,
            config.BRIGHTNESS_MIN_PERCENT,
            config.BRIGHTNESS_MAX_PERCENT
        )
        return int(pct)

    def set_system_brightness(self, brightness_percent):
        """
        Applique le niveau de luminosité au système.
        
        :param brightness_percent: Entier entre 10 et 100
        :return: True si appliqué avec succès, False sinon
        """
        maintenant = time.time()
        if (maintenant - self.last_update_time) < self.min_update_interval:
            return False

        if abs(brightness_percent - self.current_brightness_pct) < 2:
            return False

        valeur = max(config.BRIGHTNESS_MIN_PERCENT, min(config.BRIGHTNESS_MAX_PERCENT, int(brightness_percent)))

        if self.backend == "cosmic":
            valeur_reelle = int((valeur / 100.0) * self.max_brightness)
            try:
                subprocess.run(
                    ["busctl", "--user", "set-property", "com.system76.CosmicSettingsDaemon",
                     "/com/system76/CosmicSettingsDaemon", "com.system76.CosmicSettingsDaemon",
                     "DisplayBrightness", "i", str(valeur_reelle)],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                self.current_brightness_pct = valeur
                self.last_update_time = maintenant
                return True
            except Exception:
                return False

        elif self.backend == "brightnessctl":
            try:
                subprocess.run(
                    ["brightnessctl", "set", f"{valeur}%"],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                self.current_brightness_pct = valeur
                self.last_update_time = maintenant
                return True
            except Exception:
                return False

        self.current_brightness_pct = valeur
        self.last_update_time = maintenant
        return True
