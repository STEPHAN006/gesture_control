"""
Tests unitaires pour le module finger_counter.py.
Vérifie le comptage des doigts avec des données synthétiques géométriques.
"""

import unittest
import config
from core.finger_counter import count_raised_fingers, is_finger_raised, is_thumb_raised


def create_base_hand():
    """Crée une structure de 21 repères avec des valeurs neutres."""
    landmarks = []
    for i in range(21):
        landmarks.append({
            "id": i,
            "x": 320,
            "y": 240,
            "norm_x": 0.5,
            "norm_y": 0.5
        })
    return landmarks


class TestFingerCounter(unittest.TestCase):
    """Vérifie l'exactitude des calculs de comptage de doigts."""

    def test_closed_fist(self):
        """Test du poing fermé : tous les doigts sont repliés vers le bas."""
        landmarks = create_base_hand()

        # Pour les 4 doigts, le bout (TIP) a un Y plus grand (plus bas) que l'articulation (PIP)
        landmarks[config.INDEX_TIP]["y"] = 300
        landmarks[config.INDEX_PIP]["y"] = 200

        landmarks[config.MIDDLE_TIP]["y"] = 300
        landmarks[config.MIDDLE_PIP]["y"] = 200

        landmarks[config.RING_TIP]["y"] = 300
        landmarks[config.RING_PIP]["y"] = 200

        landmarks[config.PINKY_TIP]["y"] = 300
        landmarks[config.PINKY_PIP]["y"] = 200

        # Pouce replié (bout proche de la paume)
        landmarks[config.PINKY_MCP]["norm_x"] = 0.6
        landmarks[config.PINKY_MCP]["norm_y"] = 0.6
        landmarks[config.THUMB_IP]["norm_x"] = 0.5
        landmarks[config.THUMB_IP]["norm_y"] = 0.5
        landmarks[config.THUMB_TIP]["norm_x"] = 0.55
        landmarks[config.THUMB_TIP]["norm_y"] = 0.55

        total, statut = count_raised_fingers(landmarks)
        self.assertEqual(total, 0)
        self.assertEqual(statut, [False, False, False, False, False])

    def test_index_raised(self):
        """Test avec uniquement l'index levé (1 doigt)."""
        landmarks = create_base_hand()

        # Index levé : TIP plus haut que PIP (Y plus petit)
        landmarks[config.INDEX_TIP]["y"] = 100
        landmarks[config.INDEX_PIP]["y"] = 200

        # Autres doigts repliés
        landmarks[config.MIDDLE_TIP]["y"] = 300
        landmarks[config.MIDDLE_PIP]["y"] = 200
        landmarks[config.RING_TIP]["y"] = 300
        landmarks[config.RING_PIP]["y"] = 200
        landmarks[config.PINKY_TIP]["y"] = 300
        landmarks[config.PINKY_PIP]["y"] = 200

        # Pouce replié
        landmarks[config.PINKY_MCP]["norm_x"] = 0.7
        landmarks[config.PINKY_MCP]["norm_y"] = 0.5
        landmarks[config.THUMB_IP]["norm_x"] = 0.4
        landmarks[config.THUMB_IP]["norm_y"] = 0.5
        landmarks[config.THUMB_TIP]["norm_x"] = 0.45
        landmarks[config.THUMB_TIP]["norm_y"] = 0.5

        total, statut = count_raised_fingers(landmarks)
        self.assertEqual(total, 1)
        self.assertTrue(statut[1])  # Index est True
        self.assertFalse(statut[2]) # Majeur est False

    def test_two_fingers_raised(self):
        """Test avec index et majeur levés (2 doigts)."""
        landmarks = create_base_hand()

        # Index et Majeur levés
        landmarks[config.INDEX_TIP]["y"] = 100
        landmarks[config.INDEX_PIP]["y"] = 200
        landmarks[config.MIDDLE_TIP]["y"] = 90
        landmarks[config.MIDDLE_PIP]["y"] = 200

        # Autres repliés
        landmarks[config.RING_TIP]["y"] = 300
        landmarks[config.RING_PIP]["y"] = 200
        landmarks[config.PINKY_TIP]["y"] = 300
        landmarks[config.PINKY_PIP]["y"] = 200

        # Pouce replié
        landmarks[config.PINKY_MCP]["norm_x"] = 0.7
        landmarks[config.PINKY_MCP]["norm_y"] = 0.5
        landmarks[config.THUMB_IP]["norm_x"] = 0.4
        landmarks[config.THUMB_IP]["norm_y"] = 0.5
        landmarks[config.THUMB_TIP]["norm_x"] = 0.45
        landmarks[config.THUMB_TIP]["norm_y"] = 0.5

        total, statut = count_raised_fingers(landmarks)
        self.assertEqual(total, 2)
        self.assertTrue(statut[1])
        self.assertTrue(statut[2])


if __name__ == "__main__":
    unittest.main()
