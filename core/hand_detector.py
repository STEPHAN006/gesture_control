"""
Module de détection de la main et de ses 21 repères anatomiques (Landmarks).
Utilise le modèle officiel MediaPipe Hand Landmarker.
Fournit le dessin du squelette et l'extraction des coordonnées pour chaque doigt.
"""

import os
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

import config

# Paires d'indices représentant les connexions anatomiques du squelette de la main
HAND_CONNECTIONS = [
    # Pouce
    (config.WRIST, config.THUMB_CMC),
    (config.THUMB_CMC, config.THUMB_MCP),
    (config.THUMB_MCP, config.THUMB_IP),
    (config.THUMB_IP, config.THUMB_TIP),
    # Index
    (config.WRIST, config.INDEX_MCP),
    (config.INDEX_MCP, config.INDEX_PIP),
    (config.INDEX_PIP, config.INDEX_DIP),
    (config.INDEX_DIP, config.INDEX_TIP),
    # Majeur
    (config.INDEX_MCP, config.MIDDLE_MCP),
    (config.MIDDLE_MCP, config.MIDDLE_PIP),
    (config.MIDDLE_PIP, config.MIDDLE_DIP),
    (config.MIDDLE_DIP, config.MIDDLE_TIP),
    # Annulaire
    (config.MIDDLE_MCP, config.RING_MCP),
    (config.RING_MCP, config.RING_PIP),
    (config.RING_PIP, config.RING_DIP),
    (config.RING_DIP, config.RING_TIP),
    # Auriculaire
    (config.RING_MCP, config.PINKY_MCP),
    (config.PINKY_MCP, config.PINKY_PIP),
    (config.PINKY_PIP, config.PINKY_DIP),
    (config.PINKY_DIP, config.PINKY_TIP),
    # Base de la paume
    (config.WRIST, config.PINKY_MCP)
]


class HandDetector:
    """Détecte les mains et extrait les coordonnées des 21 repères clés."""

    def __init__(self, model_path=None):
        """
        Initialise le détecteur MediaPipe avec le fichier modèle .task.
        
        :param model_path: Chemin vers le modèle. Si None, utilise le chemin par défaut.
        """
        if model_path is None:
            # Chemin absolu vers assets/models/hand_landmarker.task
            repertoire_courant = os.path.dirname(os.path.abspath(__file__))
            model_path = os.path.join(repertoire_courant, "..", "assets", "models", "hand_landmarker.task")

        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Modèle MediaPipe introuvable : {model_path}")

        # Configuration des options du modèle
        options_base = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=options_base,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=config.MAX_NUM_HANDS,
            min_hand_detection_confidence=config.DETECTION_CONFIDENCE,
            min_tracking_confidence=config.TRACKING_CONFIDENCE
        )

        self.detector = vision.HandLandmarker.create_from_options(options)
        self.last_results = None

    def find_hands(self, frame, draw=True):
        """
        Détecte les mains dans une image BGR et dessine optionnellement le squelette.
        
        :param frame: Image OpenCV (BGR)
        :param draw: Booléen pour activer le tracé du squelette
        :return: Image annotée
        """
        # Conversion en RGB requise par MediaPipe
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)

        # Inférence MediaPipe
        self.last_results = self.detector.detect(mp_image)

        if draw and self.has_hands():
            self._draw_landmarks_on_frame(frame)

        return frame

    def has_hands(self):
        """Vérifie si au moins une main est détectée dans la dernière image."""
        if self.last_results is None:
            return False
        return len(self.last_results.hand_landmarks) > 0

    def get_hands_count(self):
        """Retourne le nombre de mains détectées (0, 1 ou 2)."""
        if not self.has_hands():
            return 0
        return len(self.last_results.hand_landmarks)

    def get_landmarks(self, frame_shape, hand_index=0):
        """
        Extrait les 21 points d'une main avec leurs coordonnées en pixels et normalisées.
        
        :param frame_shape: Tuple (hauteur, largeur) de l'image
        :param hand_index: Index de la main (0 pour la première)
        :return: Liste de 21 dictionnaires avec id, x, y, norm_x, norm_y
        """
        if not self.has_hands() or hand_index >= len(self.last_results.hand_landmarks):
            return []

        hauteur, largeur = frame_shape[0], frame_shape[1]
        landmarks_raw = self.last_results.hand_landmarks[hand_index]
        landmarks_list = []

        for index, lmk in enumerate(landmarks_raw):
            pixel_x = int(lmk.x * largeur)
            pixel_y = int(lmk.y * hauteur)
            landmarks_list.append({
                "id": index,
                "x": pixel_x,
                "y": pixel_y,
                "norm_x": lmk.x,
                "norm_y": lmk.y
            })

        return landmarks_list

    def _draw_landmarks_on_frame(self, frame):
        """Dessine les os et les articulations sur l'image pour chaque main détectée."""
        hauteur, largeur = frame.shape[0], frame.shape[1]

        for hand_landmarks in self.last_results.hand_landmarks:
            # 1. Dessiner les lignes osseuses (connexions)
            for connexion in HAND_CONNECTIONS:
                depart = hand_landmarks[connexion[0]]
                arrivee = hand_landmarks[connexion[1]]
                pt1 = (int(depart.x * largeur), int(depart.y * hauteur))
                pt2 = (int(arrivee.x * largeur), int(arrivee.y * hauteur))
                cv2.line(frame, pt1, pt2, (235, 180, 50), 2)

            # 2. Dessiner les points d'articulation
            for idx, lmk in enumerate(hand_landmarks):
                point = (int(lmk.x * largeur), int(lmk.y * hauteur))
                # Les extrémités des doigts sont mises en évidence en rouge
                if idx in (config.THUMB_TIP, config.INDEX_TIP, config.MIDDLE_TIP, config.RING_TIP, config.PINKY_TIP):
                    cv2.circle(frame, point, 6, (60, 60, 230), -1)
                else:
                    cv2.circle(frame, point, 4, (50, 210, 50), -1)

    def close(self):
        """Libère les ressources du détecteur."""
        if self.detector is not None:
            self.detector.close()
            self.detector = None
