"""
Module de défilement (Scroll) pour VisionControl.
Détecte le mouvement vertical de la main lorsque deux doigts sont levés.
Compatible nativement avec Wayland (via uinput) et X11 (via PyAutoGUI).
"""

import pyautogui
import config

try:
    import evdev
    from evdev import UInput, ecodes as e
    HAS_UINPUT = True
except ImportError:
    HAS_UINPUT = False


class ScrollController:
    """Contrôle le défilement vertical de l'écran."""

    def __init__(self, sensitivity=config.SCROLL_SENSITIVITY, deadzone=config.SCROLL_DEADZONE):
        """
        Initialise le contrôleur de défilement.
        
        :param sensitivity: Multiplicateur d'intensité de défilement
        :param deadzone: Mouvement minimal requis pour déclencher le défilement
        """
        self.sensitivity = sensitivity
        self.deadzone = deadzone
        self.previous_y = None
        self.is_active = False

        self.uinput = None
        self._init_uinput()

    def _init_uinput(self):
        """Initialise uinput pour le défilement Wayland natif."""
        if not HAS_UINPUT:
            return
        try:
            cap = {e.EV_REL: [e.REL_WHEEL]}
            self.uinput = UInput(cap, name="visioncontrol-virtual-wheel")
        except Exception:
            self.uinput = None

    def set_active(self, active):
        """Active ou désactive le défilement."""
        self.is_active = active
        if not active:
            self.reset()

    def process_movement(self, current_norm_y):
        """
        Analyse la position Y actuelle et exécute le défilement si le mouvement est significatif.
        
        :param current_norm_y: Coordonnée Y normalisée (entre 0.0 et 1.0)
        :return: Valeur entière du défilement (+haut, -bas, ou 0)
        """
        if not self.is_active:
            return 0

        if self.previous_y is None:
            self.previous_y = current_norm_y
            return 0

        delta_y = current_norm_y - self.previous_y
        scroll_amount = 0

        if abs(delta_y) > self.deadzone:
            if delta_y < 0:
                # Main vers le haut -> défilement vers le haut
                scroll_amount = int(self.sensitivity)
            else:
                # Main vers le bas -> défilement vers le bas
                scroll_amount = -int(self.sensitivity)

            # 1. Envoi uinput pour Wayland
            if self.uinput is not None:
                try:
                    self.uinput.write(e.EV_REL, e.REL_WHEEL, scroll_amount)
                    self.uinput.syn()
                    self.previous_y = current_norm_y
                    return scroll_amount
                except Exception:
                    pass

            # 2. Envoi PyAutoGUI uniquement en repli (X11 / si uinput indisponible)
            try:
                pyautogui.scroll(scroll_amount)
            except Exception:
                pass

            self.previous_y = current_norm_y

        return scroll_amount

    def reset(self):
        """Réinitialise la mémoire du point précédent."""
        self.previous_y = None

    def close(self):
        """Ferme proprement le périphérique uinput."""
        if self.uinput is not None:
            try:
                self.uinput.close()
            except Exception:
                pass
            self.uinput = None
