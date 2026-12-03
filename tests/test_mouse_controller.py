"""
Tests unitaires pour le contrôleur souris (core/mouse_controller.py).
Vérifie le positionnement absolu uinput (EV_ABS), la zone morte anti-tremblement,
l'absence d'appel PyAutoGUI parasite lors du clic uinput, et le repli PyAutoGUI.
"""

import unittest
from unittest.mock import MagicMock, patch
from evdev import ecodes as e

from core.mouse_controller import MouseController


class TestMouseController(unittest.TestCase):
    """Vérifie le comportement du contrôleur souris sans perturber le bureau réel."""

    @patch("core.mouse_controller.pyautogui.size")
    @patch("core.mouse_controller.UInput")
    def test_uinput_abs_move_and_no_pyautogui_fallback(self, mock_uinput_cls, mock_size):
        """Sur Wayland/uinput, move_to doit envoyer EV_ABS dès la première frame sans appeler PyAutoGUI."""
        mock_size.return_value = MagicMock(width=1920, height=1080)
        mock_uinput = MagicMock()
        mock_uinput_cls.return_value = mock_uinput

        ctrl = MouseController()
        ctrl.set_active(True)

        with patch("core.mouse_controller.pyautogui.moveTo") as mock_move:
            x, y = ctrl.move_to(0.5, 0.5)
            self.assertEqual((x, y), (960, 540))
            mock_move.assert_not_called()

        mock_uinput.write.assert_any_call(e.EV_ABS, e.ABS_X, 960)
        mock_uinput.write.assert_any_call(e.EV_ABS, e.ABS_Y, 540)
        mock_uinput.syn.assert_called_once()

    @patch("core.mouse_controller.pyautogui.size")
    @patch("core.mouse_controller.UInput")
    def test_uinput_click_does_not_call_pyautogui(self, mock_uinput_cls, mock_size):
        """Le clic uinput ne doit pas appeler pyautogui.click() (qui recentre sous Xwayland)."""
        mock_size.return_value = MagicMock(width=1920, height=1080)
        mock_uinput = MagicMock()
        mock_uinput_cls.return_value = mock_uinput

        ctrl = MouseController()
        ctrl.set_active(True)
        ctrl.move_to(0.8, 0.2)
        mock_uinput.reset_mock()

        with patch("core.mouse_controller.pyautogui.click") as mock_py_click:
            clicked = ctrl.click()
            self.assertTrue(clicked)
            mock_py_click.assert_not_called()

        calls = mock_uinput.write.call_args_list
        self.assertEqual(calls[0].args, (e.EV_KEY, e.BTN_LEFT, 1))
        self.assertEqual(calls[1].args, (e.EV_KEY, e.BTN_LEFT, 0))

    @patch("core.mouse_controller.pyautogui.size")
    @patch("core.mouse_controller.UInput")
    def test_deadzone_prevents_micro_jitter(self, mock_uinput_cls, mock_size):
        """Un micro-déplacement inférieur ou égal à la zone morte ne réémet pas d'événement."""
        mock_size.return_value = MagicMock(width=1920, height=1080)
        mock_uinput = MagicMock()
        mock_uinput_cls.return_value = mock_uinput

        ctrl = MouseController()
        ctrl.set_active(True)
        ctrl.move_to(0.5, 0.5)
        mock_uinput.reset_mock()

        # Déplacement minuscule (< 2 px)
        x, y = ctrl.move_to(0.5003, 0.5003)
        self.assertEqual((x, y), (960, 540))
        mock_uinput.write.assert_not_called()

    @patch("core.mouse_controller.pyautogui.size")
    @patch("core.mouse_controller.UInput", side_effect=OSError("no uinput"))
    def test_fallback_to_pyautogui_when_uinput_unavailable(self, mock_uinput_cls, mock_size):
        """Si uinput est indisponible, PyAutoGUI est utilisé en repli."""
        mock_size.return_value = MagicMock(width=1920, height=1080)

        ctrl = MouseController()
        self.assertIsNone(ctrl.uinput)
        ctrl.set_active(True)

        with patch("core.mouse_controller.pyautogui.moveTo") as mock_move, \
             patch("core.mouse_controller.pyautogui.click") as mock_click:
            x, y = ctrl.move_to(0.5, 0.5)
            self.assertEqual((x, y), (960, 540))
            mock_move.assert_called_once_with(960, 540)

            self.assertTrue(ctrl.click())
            mock_click.assert_called_once()


if __name__ == "__main__":
    unittest.main()
