"""
Tests unitaires pour le module gesture_recognizer.py et gesture_stabilizer.py.
Vérifie la bonne détection de chaque geste et le filtrage anti-rebond.
"""

import unittest
import config
from core.gesture_recognizer import recognize_gesture, is_pinch_gesture
from core.gesture_stabilizer import GestureStabilizer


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
        # Pouce écarté vers l'extérieur (distance plus grande vers 17)
        landmarks[config.THUMB_TIP]["norm_x"] = 0.1
        landmarks[config.THUMB_TIP]["norm_y"] = 0.5
    else:
        # Pouce replié vers l'intérieur
        landmarks[config.THUMB_TIP]["norm_x"] = 0.45
        landmarks[config.THUMB_TIP]["norm_y"] = 0.5

    # 4 doigts verticaux : levé = Y faible (100), plié = Y fort (300)
    landmarks[config.INDEX_TIP]["y"] = 100 if index else 300
    landmarks[config.INDEX_PIP]["y"] = 200

    landmarks[config.MIDDLE_TIP]["y"] = 100 if middle else 300
    landmarks[config.MIDDLE_PIP]["y"] = 200

    landmarks[config.RING_TIP]["y"] = 100 if ring else 300
    landmarks[config.RING_PIP]["y"] = 200

    landmarks[config.PINKY_TIP]["y"] = 100 if pinky else 300
    landmarks[config.PINKY_PIP]["y"] = 200

    if pinch:
        # Pincement : pouce et index superposés
        landmarks[config.THUMB_TIP]["norm_x"] = 0.40
        landmarks[config.THUMB_TIP]["norm_y"] = 0.40
        landmarks[config.INDEX_TIP]["norm_x"] = 0.41
        landmarks[config.INDEX_TIP]["norm_y"] = 0.41
    else:
        # Index éloigné du pouce
        landmarks[config.INDEX_TIP]["norm_x"] = 0.50
        landmarks[config.INDEX_TIP]["norm_y"] = 0.10

    return landmarks


class TestGestureRecognizer(unittest.TestCase):
    """Vérifie la reconnaissance des 6 gestes obligatoires."""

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

    def test_gesture_two_fingers(self):
        """Index + majeur -> Défilement (Scroll)."""
        hand = build_hand_with_fingers(thumb=False, index=True, middle=True, ring=False, pinky=False)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_TWO_FINGERS)

    def test_gesture_three_fingers(self):
        """3 doigts levés -> Volume."""
        hand = build_hand_with_fingers(thumb=False, index=True, middle=True, ring=True, pinky=False)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_THREE_FINGERS)

    def test_gesture_open_palm(self):
        """5 doigts levés -> Paume ouverte (Activer)."""
        hand = build_hand_with_fingers(thumb=True, index=True, middle=True, ring=True, pinky=True)
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_PALM_OPEN)

    def test_gesture_pinch(self):
        """Pincement pouce-index -> Clic gauche."""
        hand = build_hand_with_fingers(thumb=True, index=True, middle=False, ring=False, pinky=False, pinch=True)
        self.assertTrue(is_pinch_gesture(hand))
        gesture = recognize_gesture(hand)
        self.assertEqual(gesture, config.GESTURE_PINCH)

    def test_gesture_stabilizer(self):
        """Vérifie que le stabilisateur ignore les gestes trop éphémères."""
        stabilizer = GestureStabilizer(required_frames=3)

        # Geste 1 : reçu pendant 2 frames seulement (ne doit pas être validé)
        stabilizer.update(config.GESTURE_INDEX_POINTING)
        self.assertEqual(stabilizer.get_current_gesture(), config.GESTURE_NONE)
        stabilizer.update(config.GESTURE_INDEX_POINTING)
        self.assertEqual(stabilizer.get_current_gesture(), config.GESTURE_NONE)

        # Changement brusque de geste (micro-saccade)
        stabilizer.update(config.GESTURE_FIST)
        self.assertEqual(stabilizer.get_current_gesture(), config.GESTURE_NONE)

        # Geste tenu pendant 3 frames consécutives
        stabilizer.update(config.GESTURE_PALM_OPEN)
        stabilizer.update(config.GESTURE_PALM_OPEN)
        result = stabilizer.update(config.GESTURE_PALM_OPEN)
        self.assertEqual(result, config.GESTURE_PALM_OPEN)


if __name__ == "__main__":
    unittest.main()
