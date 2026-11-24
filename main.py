"""
VisionControl - Application principale de contrôle PC par gestes de la main.
Conçue en format incrustation (Picture-in-Picture) compact en bas à gauche de l'écran,
toujours visible au-dessus de vos applications (navigateur Chrome, bureau, etc.).
"""

from kivy.config import Config

# Configuration de la fenêtre compacte (PiP) et placement par défaut
Config.set("graphics", "width", "440")
Config.set("graphics", "height", "360")
Config.set("graphics", "resizable", "1")
Config.set("graphics", "position", "custom")
Config.set("graphics", "left", "20")
Config.set("graphics", "top", "660")
Config.set("graphics", "always_on_top", "1")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window

import config
from core.camera import CameraManager
from core.hand_detector import HandDetector
from core.finger_counter import count_raised_fingers
from core.gesture_recognizer import recognize_gesture, is_pinch_gesture
from core.gesture_stabilizer import GestureStabilizer
from core.mouse_controller import MouseController
from core.scroll_controller import ScrollController
from core.volume_controller import VolumeController
from ui.dashboard import Dashboard


class VisionControlApp(App):
    """Application principale orchestrant la vision par ordinateur et l'interface."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title = "VisionControl"

        # Initialisation du noyau
        self.camera = CameraManager()
        self.detector = HandDetector()
        self.stabilizer = GestureStabilizer()
        self.mouse = MouseController()
        self.scroll = ScrollController()
        self.volume = VolumeController()

        # États internes
        self.is_camera_running = False
        self.control_mode = config.STATE_DISABLED
        self.is_pinned = True

    def build(self):
        """Construit l'interface et configure la position en bas à gauche."""
        Window.clearcolor = config.COLOR_BACKGROUND

        # Positionnement dynamique dans le coin inférieur gauche selon la résolution de l'écran
        hauteur_ecran = self.mouse.screen_height
        largeur_fenetre = 440
        hauteur_fenetre = 360

        Window.size = (largeur_fenetre, hauteur_fenetre)
        Window.left = 20
        # En SDL2, top représente la distance depuis le haut de l'écran
        Window.top = max(40, hauteur_ecran - hauteur_fenetre - 60)
        Window.always_on_top = self.is_pinned

        callbacks = {
            "toggle_camera": self.on_toggle_camera,
            "toggle_control": self.on_toggle_control,
            "emergency_stop": self.on_emergency_stop,
            "toggle_pin": self.on_toggle_pin
        }

        self.dashboard = Dashboard(callbacks=callbacks)

        # Boucle temps réel à 30 FPS
        Clock.schedule_interval(self.process_frame_loop, 1.0 / config.CAMERA_FPS)

        return self.dashboard

    def on_toggle_pin(self, instance=None):
        """Active ou désactive la fenêtre toujours au premier plan."""
        self.is_pinned = not self.is_pinned
        Window.always_on_top = self.is_pinned
        if self.is_pinned:
            self.dashboard.btn_pin.text = "Épinglé"
            self.dashboard.btn_pin.background_color = config.COLOR_PRIMARY
        else:
            self.dashboard.btn_pin.text = "Flottant"
            self.dashboard.btn_pin.background_color = config.COLOR_SURFACE

    def on_toggle_camera(self, instance=None):
        """Démarre ou arrête la caméra vidéo."""
        if not self.is_camera_running:
            reussite = self.camera.start()
            if reussite:
                self.is_camera_running = True
                self.dashboard.btn_camera.text = "Arrêter"
                self.dashboard.btn_camera.background_color = config.COLOR_WARNING
            else:
                erreur = self.camera.get_last_error()
                self.dashboard.camera_widget.show_placeholder(erreur)
        else:
            self.camera.stop()
            self.is_camera_running = False
            self.dashboard.btn_camera.text = "Caméra"
            self.dashboard.btn_camera.background_color = config.COLOR_PRIMARY
            self.dashboard.camera_widget.show_placeholder("Caméra arrêtée")
            self.on_emergency_stop()

    def on_toggle_control(self, instance=None):
        """Active ou désactive le contrôle effectif du PC."""
        if self.control_mode == config.STATE_ACTIVE:
            self.control_mode = config.STATE_DISABLED
            self.mouse.set_active(False)
            self.scroll.set_active(False)
            self.dashboard.btn_control.text = "Activer"
            self.dashboard.btn_control.background_color = config.COLOR_SURFACE
        else:
            self.control_mode = config.STATE_ACTIVE
            self.mouse.set_active(True)
            self.scroll.set_active(True)
            self.dashboard.btn_control.text = "Désactiver"
            self.dashboard.btn_control.background_color = config.COLOR_SUCCESS

    def on_emergency_stop(self, instance=None):
        """Arrêt d'urgence immédiat : bloque tout contrôle de la machine."""
        self.control_mode = config.STATE_DISABLED
        self.mouse.set_active(False)
        self.scroll.set_active(False)
        self.mouse.reset()
        self.scroll.reset()
        self.stabilizer.reset()
        self.dashboard.btn_control.text = "Activer"
        self.dashboard.btn_control.background_color = config.COLOR_SURFACE

    def process_frame_loop(self, dt):
        """Boucle de traitement vidéo et exécution des actions."""
        if not self.is_camera_running:
            return

        success, frame = self.camera.read_frame()
        if not success or frame is None:
            return

        # 1. Détection des mains et tracé du squelette
        annotated_frame = self.detector.find_hands(frame, draw=True)
        hands_count = self.detector.get_hands_count()

        if hands_count > 0:
            landmarks = self.detector.get_landmarks(frame.shape, hand_index=0)
            fingers_count, statut_doigts = count_raised_fingers(landmarks)
            raw_gesture = recognize_gesture(landmarks)
            stable_gesture = self.stabilizer.update(raw_gesture)

            # Traitement des actions
            action_text = self._dispatch_actions(raw_gesture, stable_gesture, landmarks)
        else:
            fingers_count = 0
            stable_gesture = config.GESTURE_NONE
            action_text = "Aucune main détectée"
            self.stabilizer.reset()
            self.mouse.reset()
            self.scroll.reset()

        # 2. Rafraîchissement graphique
        self.dashboard.camera_widget.update_frame(annotated_frame)
        self.dashboard.update_status(
            mode=self.control_mode,
            hands_count=hands_count,
            fingers_count=fingers_count,
            gesture=stable_gesture,
            action_text=action_text
        )

    def _dispatch_actions(self, raw_gesture, stable_gesture, landmarks):
        """Exécute les actions de souris, clic, scroll ou volume de façon réactive."""
        # 1. Transitions globales de mode (avec stabilisation pour éviter les faux déclenchements)
        if stable_gesture == config.GESTURE_PALM_OPEN and self.control_mode == config.STATE_PAUSED:
            self.control_mode = config.STATE_ACTIVE
            self.mouse.set_active(True)
            self.scroll.set_active(True)
            return "Contrôle réactivé"

        if stable_gesture == config.GESTURE_FIST and self.control_mode == config.STATE_ACTIVE:
            self.control_mode = config.STATE_PAUSED
            self.mouse.set_active(False)
            self.scroll.set_active(False)
            return "Contrôle en pause"

        if self.control_mode != config.STATE_ACTIVE:
            return f"Mode {self.control_mode}"

        # 2. Clic par pincement ultra-réactif (sans attendre la stabilisation)
        if is_pinch_gesture(landmarks):
            clic_fait = self.mouse.click()
            if clic_fait:
                return "CLIC GAUCHE !"
            return "Pincement maintenu"

        # 3. Déplacement fluide du curseur (index pointé)
        # Actif dès que l'index est levé pour une réactivité immédiate sans latence
        if raw_gesture == config.GESTURE_INDEX_POINTING or stable_gesture == config.GESTURE_INDEX_POINTING:
            norm_x = landmarks[config.INDEX_TIP]["norm_x"]
            norm_y = landmarks[config.INDEX_TIP]["norm_y"]
            px, py = self.mouse.move_to(norm_x, norm_y)
            return f"Curseur ({px}, {py})"

        # 4. Mode Défilement (Deux doigts)
        if stable_gesture == config.GESTURE_TWO_FINGERS:
            norm_y = landmarks[config.INDEX_TIP]["norm_y"]
            scroll_amt = self.scroll.process_movement(norm_y)
            if scroll_amt != 0:
                return f"Défilement : {scroll_amt:+d}"
            return "Défilement prêt"

        # 5. Réglage Volume (Trois doigts)
        if stable_gesture == config.GESTURE_THREE_FINGERS:
            vol = self.volume.calculate_volume_from_landmarks(landmarks)
            self.volume.set_system_volume(vol)
            return f"Volume : {vol}%"

        # Neutre
        self.mouse.reset()
        self.scroll.reset()
        return "Geste neutre"

    def on_stop(self):
        """Libère toutes les ressources lors de la fermeture."""
        self.camera.stop()
        self.detector.close()
        self.mouse.close()
        self.scroll.close()


if __name__ == "__main__":
    VisionControlApp().run()
