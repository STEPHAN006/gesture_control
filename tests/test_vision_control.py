"""Tests unitaires et de bout en bout pour VisionControl."""

import unittest
from unittest.mock import MagicMock, patch
import numpy as np
from evdev import ecodes as e

from dependance.detection_main import MainDetectee, Stabilisateur
from dependance.pilote_souris import Souris
from gestes import (
    calculer_luminosite_deux_mains,
    calculer_volume_deux_mains,
    compter_doigts,
    est_clic_rock,
    reconnaitre_geste,
)
from main import Application


def creer_main(pouce=False, index=False, majeur=False, annulaire=False, auriculaire=False, pincement=False):
    """Construit une MainDetectee synthétique selon les doigts demandés."""
    points = [{"id": i, "x": 320, "y": 240, "norm_x": 0.5, "norm_y": 0.5} for i in range(21)]
    points[17]["norm_x"], points[17]["norm_y"] = 0.7, 0.6
    points[3]["norm_x"], points[3]["norm_y"] = 0.4, 0.5
    points[4]["norm_x"], points[4]["norm_y"] = (0.1, 0.5) if pouce else (0.45, 0.5)

    for bout, art, leve in ((8, 6, index), (12, 10, majeur), (16, 14, annulaire), (20, 18, auriculaire)):
        points[bout]["y"] = 100 if leve else 300
        points[art]["y"] = 200

    if pincement:
        points[4]["norm_x"], points[4]["norm_y"] = 0.40, 0.40
        points[8]["norm_x"], points[8]["norm_y"] = 0.41, 0.41
    else:
        points[8]["norm_x"], points[8]["norm_y"] = 0.50, 0.10
    return MainDetectee(points)


class TestGestes(unittest.TestCase):
    def test_comptage_doigts(self):
        total, etat = compter_doigts(creer_main())
        self.assertEqual(total, 0)
        self.assertFalse(any(etat.values()))

        total, etat = compter_doigts(creer_main(index=True))
        self.assertEqual((total, etat["index"], etat["majeur"]), (1, True, False))

        total, etat = compter_doigts(creer_main(index=True, majeur=True))
        self.assertEqual((total, etat["index"], etat["majeur"]), (2, True, True))

    def test_reconnaissance_gestes(self):
        self.assertEqual(reconnaitre_geste(creer_main()), "Poing fermé (Pause)")
        self.assertEqual(reconnaitre_geste(creer_main(index=True)), "Index pointé (Souris)")
        self.assertEqual(reconnaitre_geste(creer_main(index=True, auriculaire=True)), "Index + Auriculaire (Clic gauche)")
        self.assertTrue(est_clic_rock({"pouce": False, "index": True, "majeur": False, "annulaire": False, "auriculaire": True}))
        self.assertEqual(reconnaitre_geste(creer_main(index=True, majeur=True)), "Deux doigts (Défilement)")
        self.assertEqual(reconnaitre_geste(creer_main(index=True, majeur=True, annulaire=True)), "Trois doigts (Volume 1 main)")
        self.assertEqual(reconnaitre_geste(creer_main(True, True, True, True, True)), "Paume ouverte (Activer)")

    def test_stabilisateur(self):
        stab = Stabilisateur(images_requises=3)
        stab.mettre_a_jour("Index pointé (Souris)")
        stab.mettre_a_jour("Index pointé (Souris)")
        self.assertEqual(stab.courant, "Aucun")
        stab.mettre_a_jour("Poing fermé (Pause)")
        self.assertEqual(stab.courant, "Aucun")
        stab.mettre_a_jour("Paume ouverte (Activer)")
        stab.mettre_a_jour("Paume ouverte (Activer)")
        self.assertEqual(stab.mettre_a_jour("Paume ouverte (Activer)"), "Paume ouverte (Activer)")


class TestPiloteSouris(unittest.TestCase):
    @patch("dependance.pilote_souris.pyautogui.size", return_value=MagicMock(width=1920, height=1080))
    @patch("dependance.pilote_souris.UInput")
    def test_deplacement_absolu_et_zone_morte(self, mock_uinput_cls, _mock_size):
        mock_ui = MagicMock()
        mock_uinput_cls.return_value = mock_ui
        souris = Souris()
        souris.definir_actif(True)

        with patch("dependance.pilote_souris.pyautogui.moveTo") as mock_move:
            self.assertEqual(souris.aller_vers((0.5, 0.5)), (960, 540))
            mock_move.assert_not_called()

        mock_ui.write.assert_any_call(e.EV_ABS, e.ABS_X, 960)
        mock_ui.write.assert_any_call(e.EV_ABS, e.ABS_Y, 540)
        mock_ui.reset_mock()

        self.assertEqual(souris.aller_vers((0.5003, 0.5003)), (960, 540))
        mock_ui.write.assert_not_called()

    @patch("dependance.pilote_souris.pyautogui.size", return_value=MagicMock(width=1920, height=1080))
    @patch("dependance.pilote_souris.UInput")
    def test_clic_uinput_sans_pyautogui(self, mock_uinput_cls, _mock_size):
        mock_ui = MagicMock()
        mock_uinput_cls.return_value = mock_ui
        souris = Souris()
        souris.definir_actif(True)

        with patch("dependance.pilote_souris.pyautogui.click") as mock_click:
            self.assertTrue(souris.cliquer())
            mock_click.assert_not_called()

        self.assertEqual(mock_ui.write.call_args_list[0].args, (e.EV_KEY, e.BTN_LEFT, 1))
        self.assertEqual(mock_ui.write.call_args_list[1].args, (e.EV_KEY, e.BTN_LEFT, 0))

    @patch("dependance.pilote_souris.pyautogui.size", return_value=MagicMock(width=1920, height=1080))
    @patch("dependance.pilote_souris.UInput", side_effect=OSError("no uinput"))
    def test_repli_pyautogui(self, _mock_ui, _mock_size):
        souris = Souris()
        self.assertIsNone(souris.uinput)
        souris.definir_actif(True)
        with patch("dependance.pilote_souris.pyautogui.moveTo") as mock_move, \
             patch("dependance.pilote_souris.pyautogui.click") as mock_click:
            self.assertEqual(souris.aller_vers((0.5, 0.5)), (960, 540))
            mock_move.assert_called_once_with(960, 540)
            self.assertTrue(souris.cliquer())
            mock_click.assert_called_once()

    def test_calculs_deux_mains(self):
        self.assertEqual(calculer_volume_deux_mains(0.05), 0)
        self.assertEqual(calculer_volume_deux_mains(0.60), 100)
        self.assertEqual(calculer_luminosite_deux_mains(0.02), 10)
        self.assertEqual(calculer_luminosite_deux_mains(0.50), 100)


class TestApplication(unittest.TestCase):
    def setUp(self):
        self.app = Application()
        self.app.fenetre.construire()
        self.app.definir_mode("ACTIF")

    def tearDown(self):
        self.app.quitter()

    def test_clic_rock_une_main(self):
        main_test = creer_main(index=True, auriculaire=True)
        self.app.souris.cliquer = MagicMock(return_value=True)
        _, etat = compter_doigts(main_test)
        action = self.app.gerer_une_main("Index + Auriculaire (Clic gauche)", etat, main_test)
        self.assertIn("CLIC GAUCHE", action)

    def test_exclusion_mutuelle_deux_mains(self):
        image = np.zeros((480, 640, 3), dtype=np.uint8)
        m1, m2 = creer_main(index=True), creer_main(index=True)

        m1.points[8].update({"norm_x": 0.3, "norm_y": 0.5, "x": 192, "y": 240})
        m2.points[8].update({"norm_x": 0.7, "norm_y": 0.5, "x": 448, "y": 240})
        action, _ = self.app.gerer_deux_mains(image, m1, m2)
        self.assertEqual(self.app.mode_deux_mains, "VOLUME")
        self.assertIn("Luminosité figée", action)

        self.app.mode_deux_mains = None
        m1.points[8].update({"norm_x": 0.5, "norm_y": 0.2, "x": 320, "y": 96})
        m2.points[8].update({"norm_x": 0.55, "norm_y": 0.7, "x": 352, "y": 336})
        action, _ = self.app.gerer_deux_mains(image, m1, m2)
        self.assertEqual(self.app.mode_deux_mains, "LUMINOSITE")
        self.assertIn("Volume figé", action)


if __name__ == "__main__":
    unittest.main()
