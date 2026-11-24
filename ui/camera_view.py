"""
Composant d'affichage du flux vidéo OpenCV dans l'interface Kivy.
Convertit les images OpenCV (tableaux NumPy BGR) en textures Kivy.
Fournit également un écran d'attente (placeholder) lorsque la caméra est arrêtée.
"""

import cv2
import numpy as np
from kivy.graphics.texture import Texture
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
import config


class CameraWidget(BoxLayout):
    """Affiche le retour visuel de la caméra avec les annotations de détection."""

    def __init__(self, **kwargs):
        """Initialise le widget vidéo et les étiquettes de statut."""
        super().__init__(orientation="vertical", spacing=5, **kwargs)

        # Image Kivy affichant la texture vidéo
        self.image_widget = Image(
            fit_mode="contain",
            size_hint=(1.0, 0.9)
        )
        self.add_widget(self.image_widget)

        # Étiquette de description sous la vidéo
        self.status_label = Label(
            text="Caméra arrêtée",
            size_hint=(1.0, 0.1),
            color=config.COLOR_TEXT_SECONDARY,
            font_size="13sp"
        )
        self.add_widget(self.status_label)

        # Affichage d'une image noire par défaut
        self.show_placeholder("Cliquez sur 'Démarrer Caméra'")

    def update_frame(self, frame):
        """
        Met à jour l'image affichée avec une nouvelle frame OpenCV.
        
        :param frame: Image OpenCV au format BGR
        """
        if frame is None:
            return

        hauteur, largeur = frame.shape[0], frame.shape[1]

        # Kivy positionne l'origine (0,0) en bas à gauche, alors qu'OpenCV
        # utilise le coin supérieur gauche. Une inversion verticale (flip 0)
        # est indispensable pour afficher l'image à l'endroit.
        frame_inversee = cv2.flip(frame, 0)
        donnees_brutes = frame_inversee.tobytes()

        # Création ou mise à jour de la texture Kivy
        texture = Texture.create(size=(largeur, hauteur), colorfmt="bgr")
        texture.blit_buffer(donnees_brutes, colorfmt="bgr", bufferfmt="ubyte")

        self.image_widget.texture = texture
        self.status_label.text = f"Flux direct : {largeur}x{hauteur} px"

    def show_placeholder(self, message):
        """
        Affiche un rectangle sombre avec un message explicatif.
        
        :param message: Texte explicatif à afficher
        """
        largeur = config.CAMERA_WIDTH
        hauteur = config.CAMERA_HEIGHT

        # Création d'une image grise unie avec OpenCV
        placeholder = np.full((hauteur, largeur, 3), 35, dtype=np.uint8)
        
        # Inversion pour la texture Kivy
        placeholder = cv2.flip(placeholder, 0)
        donnees = placeholder.tobytes()

        texture = Texture.create(size=(largeur, hauteur), colorfmt="bgr")
        texture.blit_buffer(donnees, colorfmt="bgr", bufferfmt="ubyte")

        self.image_widget.texture = texture
        self.status_label.text = message
