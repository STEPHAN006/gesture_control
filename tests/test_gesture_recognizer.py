"""
Tests unitaires pour le module gesture_recognizer.py, gesture_stabilizer.py et brightness_controller.py.
Vérifie la bonne détection du nouveau clic Index + Auriculaire et du contrôle 2 mains.
"""

import unittest
import config
from core.gesture_recognizer import recognize_gesture, is_rock_click_gesture, is_pinch_gesture
from core.gesture_stabilizer import GestureStabilizer
from core.brightness_controller import BrightnessController
from core.volume_controller import VolumeController


def build_hand_with_fingers(thumb=False, index=False, middle=False, ring=False, pinky=False, pinch=False):
    """Construit un jeu de 21 repères synthétiques selon la configuration demandée."""
    landmarks = []
    for i in range(21):
        landmarks.append({
            "id": i,
            "x": 320,
            "y": 240,
            "norm_x": 0.5,
            "norm_y": 0.5
        })

    # Base du petit doigt
    landmarks[config.PINKY_MCP]["norm_x"] = 0.7
    landmarks[config.PINKY_MCP]["norm_y"] = 0.6

    # Pouce
    landmarks[config.THUMB_IP]["norm_x"] = 0.4
    landmarks[config.THUMB_IP]["norm_y"] = 0.5
    if thumb:
        landmarks[config.THUMB_TIP]["norm_x"] = 0.1
        landmarks[config.THUMB_TIP]["norm_y"] = 0.5
    else:
        landmarks[config.THUMB_TIP]["norm_x"] = 0.45
        landmarks[config.THUMB_TIP]["norm_y"] = 0.5

    # 4 doigts verticaux
    landmarks[config.INDEX_TIP]["y"] = 100 if index else 300
    landmarks[config.INDEX_PIP]["y"] = 200

    landmarks[config.MIDDLE_TIP]["y"] = 100 if middle else 300
    landmarks[config.MIDDLE_PIP]["y"] = 200

    landmarks[config.RING_TIP]["y"] = 100 if ring else 300
    landmarks[config.RING_PIP]["y"] = 200

    landmarks[config.PINKY_TIP]["y"] = 100 if pinky else 300
    landmarks[config.PINKY_PIP]["y"] = 200

    if pinch:
        landmarks[config.THUMB_TIP]["norm_x"] = 0.40
        landmarks[config.THUMB_TIP]["norm_y"] = 0.40
        landmarks[config.INDEX_TIP]["norm_x"] = 0.41
        landmarks[config.INDEX_TIP]["norm_y"] = 0.41
    else:
        landmarks[config.INDEX_TIP]["norm_x"] = 0.50
        landmarks[config.INDEX_TIP]["norm_y"] = 0.10

    return landmarks


class TestGestureRecognizer(unittest.TestCase):
    """Vérifie la reconnaissance des gestes obligatoires."""

    def test_gesture_closed_fist(self):
        """0 doigt -> Poing fermé (Pause)."""
        hand = build_hand_with_fingers(thumb=False, index=False, middle=False, ring=False, pinky=False)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_FIST)

    def test_gesture_index_pointing(self):
        """Index seul -> Déplacement souris."""
        hand = build_hand_with_fingers(thumb=False, index=True, middle=False, ring=False, pinky=False)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_INDEX_POINTING)

    def test_gesture_click_index_pinky(self):
        """Index + Auriculaire levés -> Clic gauche (arrêt du curseur et clic)."""
        hand = build_hand_with_fingers(thumb=False, index=True, middle=False, ring=False, pinky=True)
        statut = [False, True, False, False, True]
        self.assertTrue(is_rock_click_gesture(statut))
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_CLICK_INDEX_PINKY)

    def test_gesture_two_fingers(self):
        """Index + majeur -> Défilement (Scroll)."""
        hand = build_hand_with_fingers(thumb=False, index=True, middle=True, ring=False, pinky=False)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_TWO_FINGERS)

    def test_gesture_three_fingers(self):
        """3 doigts levés -> Volume 1 main."""
        hand = build_hand_with_fingers(thumb=False, index=True, middle=True, ring=True, pinky=False)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_THREE_FINGERS)

    def test_gesture_open_palm(self):
        """5 doigts levés -> Paume ouverte (Activer)."""
        hand = build_hand_with_fingers(thumb=True, index=True, middle=True, ring=True, pinky=True)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_PALM_OPEN)

    def test_two_hands_volume_and_brightness(self):
        """Vérifie le calcul du volume sur l'axe X et de la luminosité sur l'axe Y."""
        vol_ctrl = VolumeController()
        bright_ctrl = BrightnessController()

        # Écart horizontal X
        vol_min = vol_ctrl.calculate_volume_from_delta_x(0.05)
        vol_max = vol_ctrl.calculate_volume_from_delta_x(0.60)
        self.assertEqual(vol_min, 0)
        self.assertEqual(vol_max, 100)

        # Écart vertical Y
        lum_min = bright_ctrl.calculate_brightness_from_delta(0.02)
        lum_max = bright_ctrl.calculate_brightness_from_delta(0.50)
        self.assertEqual(lum_min, 10)
        self.assertEqual(lum_max, 100)

    def test_gesture_stabilizer(self):
        """Vérifie que le stabilisateur ignore les gestes trop éphémères."""
        stabilizer = GestureStabilizer(required_frames=3)

        stabilizer.update(config.GESTURE_INDEX_POINTING)
        self.assertEqual(stabilizer.get_current_gesture(), config.GESTURE_NONE)
        stabilizer.update(config.GESTURE_INDEX_POINTING)
        self.assertEqual(stabilizer.get_current_gesture(), config.GESTURE_NONE)

        stabilizer.update(config.GESTURE_FIST)
        self.assertEqual(stabilizer.get_current_gesture(), config.GESTURE_NONE)

        stabilizer.update(config.GESTURE_PALM_OPEN)
        stabilizer.update(config.GESTURE_PALM_OPEN)
        result = stabilizer.update(config.GESTURE_PALM_OPEN)
        self.assertEqual(result, config.GESTURE_PALM_OPEN)


if __name__ == "__main__":
    unittest.main()
