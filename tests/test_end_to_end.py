"""
Test de bout en bout (End-to-End) simulant les interactions complètes
de l'application sans dépendre d'un périphérique webcam physique.
"""

import unittest
import config
from core.finger_counter import count_raised_fingers
from core.gesture_recognizer import recognize_gesture
from core.gesture_stabilizer import GestureStabilizer
from core.mouse_controller import MouseController
from core.scroll_controller import ScrollController
from core.volume_controller import VolumeController
from tests.test_gesture_recognizer import build_hand_with_fingers


class TestEndToEndPipeline(unittest.TestCase):
    """Vérifie le cycle complet de reconnaissance et de dispatching d'actions."""

    def setUp(self):
        self.stabilizer = GestureStabilizer(required_frames=3)
        self.mouse = MouseController()
        self.scroll = ScrollController()
        self.volume = VolumeController()

    def test_complete_interaction_cycle(self):
        """Simule la séquence : Paume (Activer) -> Index (Déplacer) -> Pincement (Clic) -> Poing (Pause)."""
        # 1. Activation avec la paume ouverte tenue pendant 3 frames
        hand_palm = build_hand_with_fingers(thumb=True, index=True, middle=True, ring=True, pinky=True)
        raw = recognize_gesture(hand_palm)
        self.assertEqual(raw, config.GESTURE_PALM_OPEN)

        stable_gesture = config.GESTURE_NONE
        for _ in range(3):
            stable_gesture = self.stabilizer.update(raw)
        self.assertEqual(stable_gesture, config.GESTURE_PALM_OPEN)

        # Simulation de l'activation
        self.mouse.set_active(True)
        self.scroll.set_active(True)

        # 2. Déplacement de la souris avec l'index seul
        hand_index = build_hand_with_fingers(thumb=False, index=True, middle=False, ring=False, pinky=False)
        raw_index = recognize_gesture(hand_index)
        self.assertEqual(raw_index, config.GESTURE_INDEX_POINTING)

        for _ in range(3):
            stable_gesture = self.stabilizer.update(raw_index)
        self.assertEqual(stable_gesture, config.GESTURE_INDEX_POINTING)

        target_x, target_y = self.mouse.move_to(0.5, 0.5)
        self.assertTrue(0 <= target_x <= self.mouse.screen_width)
        self.assertTrue(0 <= target_y <= self.mouse.screen_height)

        # 3. Clic par pincement
        hand_pinch = build_hand_with_fingers(thumb=True, index=True, middle=False, ring=False, pinky=False, pinch=True)
        raw_pinch = recognize_gesture(hand_pinch)
        self.assertEqual(raw_pinch, config.GESTURE_PINCH)

        # 4. Mise en pause avec le poing fermé
        hand_fist = build_hand_with_fingers(thumb=False, index=False, middle=False, ring=False, pinky=False)
        raw_fist = recognize_gesture(hand_fist)
        self.assertEqual(raw_fist, config.GESTURE_FIST)

        for _ in range(3):
            stable_gesture = self.stabilizer.update(raw_fist)
        self.assertEqual(stable_gesture, config.GESTURE_FIST)

        # Désactivation
        self.mouse.set_active(False)
        self.scroll.set_active(False)
        self.assertFalse(self.mouse.click())


if __name__ == "__main__":
    unittest.main()
