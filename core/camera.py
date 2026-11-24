"""
Module de gestion de la Webcam pour VisionControl.
Permet d'initialiser, lire et libérer la caméra via OpenCV de manière sécurisée.
Affiche un message d'erreur clair si la caméra est indisponible.
"""

import cv2
import config


class CameraManager:
    """Gère l'accès au flux vidéo de la caméra locale."""

    def __init__(self, camera_index=config.CAMERA_INDEX, width=config.CAMERA_WIDTH, height=config.CAMERA_HEIGHT):
        """
        Initialise les paramètres de la caméra sans l'ouvrir immédiatement.
        
        :param camera_index: Numéro du périphérique (0 par défaut)
        :param width: Largeur souhaitée de l'image (en pixels)
        :param height: Hauteur souhaitée de l'image (en pixels)
        """
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.capture = None
        self.last_error = ""

    def start(self):
        """
        Démarre la capture vidéo en ouvrant la caméra OpenCV.
        Configure la résolution souhaitée.
        
        :return: True si la caméra a pu être ouverte, False sinon
        """
        # Fermer une éventuelle capture existante avant d'en créer une nouvelle
        if self.is_opened():
            self.stop()

        self.capture = cv2.VideoCapture(self.camera_index)

        # Vérification de l'ouverture
        if not self.capture.isOpened():
            self.last_error = f"Impossible d'ouvrir la caméra (index {self.camera_index}). Vérifiez le branchement."
            self.capture = None
            return False

        # Configuration de la résolution d'image
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.last_error = ""
        return True

    def read_frame(self):
        """
        Lit une image (frame) depuis le flux vidéo actif.
        Inverse l'image horizontalement pour créer un effet miroir naturel.
        
        :return: Tuple (succes: bool, frame: np.ndarray ou None)
        """
        if not self.is_opened():
            return False, None

        success, frame = self.capture.read()
        if not success or frame is None:
            self.last_error = "Échec de lecture de la frame vidéo."
            return False, None

        # Effet miroir horizontal (flip 1) pour un contrôle gestuel intuitif
        frame = cv2.flip(frame, 1)
        return True, frame

    def stop(self):
        """Libère proprement les ressources de la caméra."""
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def is_opened(self):
        """
        Vérifie si la caméra est actuellement ouverte et prête.
        
        :return: True si active, False sinon
        """
        if self.capture is None:
            return False
        return self.capture.isOpened()

    def get_last_error(self):
        """Retourne le dernier message d'erreur rencontré."""
        return self.last_error
