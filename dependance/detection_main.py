"""Détection MediaPipe des mains et stabilisation temporelle des gestes."""

import os
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

LIAISONS = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
)
BOUTS = {"pouce": 4, "index": 8, "majeur": 12, "annulaire": 16, "auriculaire": 20}
ARTICULATIONS = {"pouce": 3, "index": 6, "majeur": 10, "annulaire": 14, "auriculaire": 18}
BASES = {"pouce": 2, "index": 5, "majeur": 9, "annulaire": 13, "auriculaire": 17}


class MainDetectee:
    """Représente une main détectée avec des noms de doigts simples en français."""

    def __init__(self, points):
        self.points = points

    def bout(self, doigt):
        p = self.points[BOUTS[doigt]]
        return p["norm_x"], p["norm_y"], p["y"]

    def articulation(self, doigt):
        p = self.points[ARTICULATIONS[doigt]]
        return p["norm_x"], p["norm_y"], p["y"]

    def base(self, doigt):
        p = self.points[BASES[doigt]]
        return p["norm_x"], p["norm_y"], p["y"]

    def position(self, doigt="index"):
        """Position normalisée (x, y) entre 0 et 1 du bout du doigt."""
        p = self.points[BOUTS[doigt]]
        return p["norm_x"], p["norm_y"]

    def pixel(self, doigt="index"):
        """Position en pixels (x, y) sur l'image webcam."""
        p = self.points[BOUTS[doigt]]
        return p["x"], p["y"]


class DetecteurMains:
    """Charge le modèle MediaPipe HandLandmarker et extrait les mains."""

    def __init__(self, chemin_modele=None):
        if chemin_modele is None:
            racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            chemin_modele = os.path.join(racine, "assets", "models", "hand_landmarker.task")
        if not os.path.exists(chemin_modele):
            raise FileNotFoundError(f"Modèle MediaPipe introuvable : {chemin_modele}")

        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=chemin_modele),
            running_mode=vision.RunningMode.IMAGE,
            num_hands=2,
            min_hand_detection_confidence=0.7,
            min_tracking_confidence=0.5,
        )
        self.detecteur = vision.HandLandmarker.create_from_options(options)

    def trouver_mains(self, image, dessiner=True):
        """Retourne la liste des MainDetectee trouvées sur l'image BGR."""
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        resultat = self.detecteur.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        hauteur, largeur = image.shape[:2]
        mains = []

        for rep in resultat.hand_landmarks:
            if dessiner:
                for a, b in LIAISONS:
                    p1 = (int(rep[a].x * largeur), int(rep[a].y * hauteur))
                    p2 = (int(rep[b].x * largeur), int(rep[b].y * hauteur))
                    cv2.line(image, p1, p2, (235, 180, 50), 2)
                for idx, pt in enumerate(rep):
                    est_bout = idx in BOUTS.values()
                    cv2.circle(image, (int(pt.x * largeur), int(pt.y * hauteur)),
                               6 if est_bout else 4, (60, 60, 230) if est_bout else (50, 210, 50), -1)

            points = [
                {"id": i, "x": int(pt.x * largeur), "y": int(pt.y * hauteur), "norm_x": pt.x, "norm_y": pt.y}
                for i, pt in enumerate(rep)
            ]
            mains.append(MainDetectee(points))

        return mains

    def fermer(self):
        if self.detecteur is not None:
            self.detecteur.close()
            self.detecteur = None


class Stabilisateur:
    """Confirme un geste uniquement après plusieurs images identiques."""

    def __init__(self, images_requises=5):
        self.images_requises = images_requises
        self.reinitialiser()

    def mettre_a_jour(self, geste):
        if geste == self.candidat:
            self.compteur += 1
        else:
            self.candidat = geste
            self.compteur = 1
        if self.compteur >= self.images_requises:
            self.courant = self.candidat
        return self.courant

    def reinitialiser(self):
        self.candidat = "Aucun"
        self.compteur = 0
        self.courant = "Aucun"
