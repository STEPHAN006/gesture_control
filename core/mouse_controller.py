"""
Module de contrôle de la souris PC.
Prend en charge nativement Linux Wayland (COSMIC, GNOME, Sway) via le sous-système kernel uinput,
avec repli automatique sur PyAutoGUI pour les environnements X11/Xwayland.
Permet de déplacer le curseur et de cliquer n'importe où sur l'écran (y compris Chrome et bureau).
"""

import time
from pathlib import Path
import pyautogui

import config
from core.calibration import ScreenCalibrator

# Tentative d'importation d'evdev pour le support natif Wayland / uinput
try:
    import evdev
    from evdev import UInput, ecodes as e
    HAS_UINPUT = True
except ImportError:
    HAS_UINPUT = False


def ensure_xauthority_exists():
    """Crée un fichier ~/.Xauthority vide s'il n'existe pas pour Xlib."""
    xauth_file = Path.home() / ".Xauthority"
    if not xauth_file.exists():
        try:
            xauth_file.touch()
        except OSError:
            pass


class MouseController:
    """Gère le déplacement du curseur et les clics sur l'ensemble du système."""

    def __init__(self):
        """Initialise le contrôleur souris avec support multi-écrans et multi-environnements."""
        ensure_xauthority_exists()

        # Sécurité PyAutoGUI
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.001

        taille = pyautogui.size()
        self.screen_width = taille.width
        self.screen_height = taille.height

        self.calibrator = ScreenCalibrator(self.screen_width, self.screen_height)
        self.last_click_time = 0.0
        self.click_cooldown = config.CLICK_COOLDOWN_SECONDS
        self.is_active = False

        # Position virtuelle courante pour le calcul des déplacements relatifs uinput
        self.curr_x = None
        self.curr_y = None

        # Périphérique virtuel Linux uinput (pour Wayland / COSMIC)
        self.uinput = None
        self._init_uinput()

    def _init_uinput(self):
        """Initialise le périphérique virtuel souris au niveau noyau si accessible."""
        if not HAS_UINPUT:
            return

        try:
            cap = {
                e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL],
                e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE]
            }
            self.uinput = UInput(cap, name="visioncontrol-virtual-mouse")
        except Exception:
            self.uinput = None

    def set_active(self, active):
        """Active ou désactive le contrôle effectif de la souris."""
        self.is_active = active
        if not active:
            self.reset()

    def move_to(self, norm_x, norm_y):
        """
        Déplace le pointeur de souris vers les coordonnées d'écran cibles.
        Fonctionne sur toutes les fenêtres (Chrome, explorateur, bureau).
        
        :param norm_x: Position X normalisée (0.0 à 1.0)
        :param norm_y: Position Y normalisée (0.0 à 1.0)
        :return: Tuple (target_x, target_y)
        """
        if not self.is_active:
            return 0, 0

        target_x, target_y = self.calibrator.get_smoothed_screen_coordinates(norm_x, norm_y)

        # 1. Envoi via uinput pour Linux Wayland (COSMIC Desktop, GNOME Wayland)
        if self.uinput is not None:
            if self.curr_x is None or self.curr_y is None:
                self.curr_x = target_x
                self.curr_y = target_y
            else:
                dx = int(target_x - self.curr_x)
                dy = int(target_y - self.curr_y)
                if dx != 0 or dy != 0:
                    try:
                        self.uinput.write(e.EV_REL, e.REL_X, dx)
                        self.uinput.write(e.EV_REL, e.REL_Y, dy)
                        self.uinput.syn()
                        self.curr_x = target_x
                        self.curr_y = target_y
                    except Exception:
                        pass

        # 2. Envoi via PyAutoGUI (pour X11 / fallback)
        try:
            pyautogui.moveTo(target_x, target_y)
        except Exception:
            pass

        return target_x, target_y

    def click(self):
        """
        Effectue un clic gauche immédiat si le temps d'anti-rebond est respecté.
        
        :return: True si le clic a été émis, False sinon
        """
        if not self.is_active:
            return False

        temps_actuel = time.time()
        if (temps_actuel - self.last_click_time) < self.click_cooldown:
            return False

        clic_reussi = False

        # 1. Clic matériel via uinput (compatible Wayland)
        if self.uinput is not None:
            try:
                self.uinput.write(e.EV_KEY, e.BTN_LEFT, 1)
                self.uinput.syn()
                time.sleep(0.015)
                self.uinput.write(e.EV_KEY, e.BTN_LEFT, 0)
                self.uinput.syn()
                clic_reussi = True
            except Exception:
                pass

        # 2. Clic via PyAutoGUI (fallback)
        try:
            pyautogui.click()
            clic_reussi = True
        except Exception:
            pass

        if clic_reussi:
            self.last_click_time = temps_actuel
            return True

        return False

    def reset(self):
        """Réinitialise la calibration et la référence de position."""
        self.curr_x = None
        self.curr_y = None
        self.calibrator.reset()

    def close(self):
        """Ferme proprement le périphérique uinput."""
        if self.uinput is not None:
            try:
                self.uinput.close()
            except Exception:
                pass
            self.uinput = None
