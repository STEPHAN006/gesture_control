"""
Test de bout en bout (End-to-End) simulant les interactions complètes
de l'application sans dépendre d'un périphérique webcam physique.
Vérifie également l'exclusion mutuelle à 2 mains (Volume vs Luminosité).
"""

import unittest
import numpy as np
import config
from main import VisionControlApp
from tests.test_gesture_recognizer import build_hand_with_fingers


class TestEndToEndPipeline(unittest.TestCase):
    """Vérifie le cycle complet d'interaction et d'exclusion mutuelle."""

    def setUp(self):
        self.app = VisionControlApp()
        self.app.control_mode = config.STATE_ACTIVE
        self.app.mouse.set_active(True)
        self.app.scroll.set_active(True)

    def test_single_hand_rock_click(self):
        """Vérifie que le geste Index + Auriculaire déclenche un clic gauche sans déplacer le curseur."""
        hand = build_hand_with_fingers(thumb=False, index=True, middle=False, ring=False, pinky=True)
        statut = [False, True, False, False, True]

        # Simulation de l'appel _process_single_hand
        action_text = self.app._process_single_hand(
            raw_gesture=config.GESTURE_CLICK_INDEX_PINKY,
            stable_gesture=config.GESTURE_CLICK_INDEX_PINKY,
            statut_doigts=statut,
            landmarks=hand
        )
        self.assertIn("CLIC GAUCHE", action_text)

    def test_two_hands_mutual_exclusion(self):
        """Vérifie l'exclusion mutuelle : soit Volume (axe X), soit Luminosité (axe Y), jamais les deux."""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)

        # 1. Cas Même Hauteur (delta_x > delta_y) : doit verrouiller le mode VOLUME
        landmarks0 = build_hand_with_fingers(index=True)
        landmarks1 = build_hand_with_fingers(index=True)

        # Main 0 à gauche, Main 1 à droite, même hauteur Y = 0.5
        landmarks0[config.INDEX_TIP]["norm_x"] = 0.3
        landmarks0[config.INDEX_TIP]["norm_y"] = 0.5
        landmarks0[config.INDEX_TIP]["x"] = 192
        landmarks0[config.INDEX_TIP]["y"] = 240

        landmarks1[config.INDEX_TIP]["norm_x"] = 0.7
        landmarks1[config.INDEX_TIP]["norm_y"] = 0.5
        landmarks1[config.INDEX_TIP]["x"] = 448
        landmarks1[config.INDEX_TIP]["y"] = 240

        # Remplacement temporaire de get_landmarks pour le test
        self.app.detector.get_landmarks = lambda shape, hand_index: landmarks0 if hand_index == 0 else landmarks1

        action_text, gesture_name = self.app._process_two_hands(frame, frame.shape)
        self.assertEqual(self.app.two_hands_mode, "VOLUME")
        self.assertIn("VOLUME", action_text)
        self.assertIn("Luminosité figée", action_text)

        # 2. Réinitialisation
        self.app.two_hands_mode = None

        # 3. Cas Décalage Vertical (delta_y > delta_x) : doit verrouiller le mode LUMINOSITE
        landmarks0[config.INDEX_TIP]["norm_x"] = 0.5
        landmarks0[config.INDEX_TIP]["norm_y"] = 0.2  # Main haute
        landmarks0[config.INDEX_TIP]["x"] = 320
        landmarks0[config.INDEX_TIP]["y"] = 96

        landmarks1[config.INDEX_TIP]["norm_x"] = 0.55
        landmarks1[config.INDEX_TIP]["norm_y"] = 0.7  # Main basse
        landmarks1[config.INDEX_TIP]["x"] = 352
        landmarks1[config.INDEX_TIP]["y"] = 336

        action_text, gesture_name = self.app._process_two_hands(frame, frame.shape)
        self.assertEqual(self.app.two_hands_mode, "LUMINOSITE")
        self.assertIn("LUMINOSITÉ", action_text)
        self.assertIn("Volume figé", action_text)

    def tearDown(self):
        self.app.on_stop()


if __name__ == "__main__":
    unittest.main()
