"""
Module de calibration géométrique et de lissage.
Transforme les coordonnées caméra en coordonnées d'écran PC.
Applique une marge active (zone morte) et une moyenne glissante pour supprimer les tremblements.
"""

from collections import deque
import config
from utils.helpers import map_range, clamp, calculate_moving_average


class ScreenCalibrator:
    """Gère la projection et le lissage des coordonnées main vers écran."""

    def __init__(self, screen_width=1920, screen_height=1080, margin_ratio=config.CAMERA_MARGIN_RATIO, buffer_size=config.SMOOTHING_BUFFER_SIZE):
        """
        Initialise le calibrateur.
        
        :param screen_width: Largeur de l'écran en pixels
        :param screen_height: Hauteur de l'écran en pixels
        :param margin_ratio: Marge relative (ex: 0.15 = 15% de marge sur chaque bord)
        :param buffer_size: Nombre de points pour le lissage
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.margin_ratio = margin_ratio
        self.history = deque(maxlen=max(1, buffer_size))

    def update_screen_size(self, width, height):
        """Met à jour les dimensions de l'écran cible."""
        self.screen_width = width
        self.screen_height = height

    def set_smoothing_buffer_size(self, size):
        """Modifie le niveau de lissage (nombre d'échantillons conservés)."""
        new_size = max(1, int(size))
        self.history = deque(self.history, maxlen=new_size)

    def normalize_with_margin(self, norm_x, norm_y):
        """
        Projette une coordonnée normalisée [0.0, 1.0] dans l'espace utile avec marge.
        Permet d'atteindre facilement les coins de l'écran sans sortir de la caméra.
        
        :param norm_x: Position X normalisée (0.0 à 1.0)
        :param norm_y: Position Y normalisée (0.0 à 1.0)
        :return: Tuple (x_projeté, y_projeté) en pixels d'écran
        """
        borne_min = self.margin_ratio
        borne_max = 1.0 - self.margin_ratio

        # Échelle linéaire avec saturation (clamp)
        ecran_x = map_range(norm_x, borne_min, borne_max, 0, self.screen_width)
        ecran_y = map_range(norm_y, borne_min, borne_max, 0, self.screen_height)

        return ecran_x, ecran_y

    def get_smoothed_screen_coordinates(self, norm_x, norm_y):
        """
        Calcule les coordonnées d'écran lissées pour le pointeur de souris.
        
        :param norm_x: Position X normalisée du bout de l'index
        :param norm_y: Position Y normalisée du bout de l'index
        :return: Tuple (pixel_x, pixel_y) prêt pour PyAutoGUI
        """
        coord_x, coord_y = self.normalize_with_margin(norm_x, norm_y)
        self.history.append((coord_x, coord_y))

        # Calcul de la moyenne des dernières positions
        lisse_x, lisse_y = calculate_moving_average(list(self.history))
        return int(clamp(lisse_x, 0, self.screen_width - 1)), int(clamp(lisse_y, 0, self.screen_height - 1))

    def reset(self):
        """Vide l'historique de lissage (lors d'un changement de geste)."""
        self.history.clear()
