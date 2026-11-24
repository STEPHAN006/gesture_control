"""
Tableau de bord principal de l'application VisionControl.
Adapté pour un affichage compact en incrustation (Picture-in-Picture)
dans le coin inférieur gauche de l'écran, tout en restant redimensionnable.
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.graphics import Color, Rectangle

import config
from ui.camera_view import CameraWidget
from ui.settings_view import SettingsWidget
from ui.history_view import HistoryWidget


class CardLayout(BoxLayout):
    """Conteneur avec fond sombre stylisé."""

    def __init__(self, bg_color=config.COLOR_SURFACE, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*bg_color)
            self.rect = Rectangle(size=self.size, pos=self.pos)
        self.bind(size=self._update_rect, pos=self._update_rect)

    def _update_rect(self, instance, value):
        self.rect.pos = self.pos
        self.rect.size = self.size


class Dashboard(BoxLayout):
    """Interface graphique principale ergonomique et compacte."""

    def __init__(self, callbacks, **kwargs):
        """
        Initialise le tableau de bord compact.
        
        :param callbacks: Dictionnaire de rappels pour les actions utilisateur
        """
        super().__init__(orientation="vertical", spacing=5, padding=6, **kwargs)
        self.callbacks = callbacks

        # 1. Barre supérieure compacte
        self._build_compact_header()

        # 2. Zone centrale : Caméra vidéo avec annotations
        self.camera_widget = CameraWidget(size_hint=(1.0, 0.65))
        self.add_widget(self.camera_widget)

        # 3. Bandeau d'état instantané (Geste, Doigts, Action)
        self._build_status_bar()

        # 4. Barre de boutons d'action principaux
        self._build_action_buttons()

    def _build_compact_header(self):
        """En-tête épuré avec titre et badge de mode."""
        header = CardLayout(orientation="horizontal", size_hint=(1.0, 0.08), padding=(8, 2))

        self.label_title = Label(
            text="VisionControl",
            bold=True,
            font_size="13sp",
            color=config.COLOR_PRIMARY,
            halign="left",
            size_hint=(0.4, 1.0)
        )
        self.label_title.bind(size=lambda s, w: setattr(self.label_title, "text_size", (w[0], None)))
        header.add_widget(self.label_title)

        self.badge_mode = Label(
            text=f"[{config.STATE_DISABLED}]",
            bold=True,
            font_size="12sp",
            color=config.COLOR_TEXT_SECONDARY,
            halign="center",
            size_hint=(0.35, 1.0)
        )
        header.add_widget(self.badge_mode)

        self.btn_pin = Button(
            text="Épinglé",
            font_size="11sp",
            size_hint=(0.25, 1.0),
            background_color=config.COLOR_PRIMARY
        )
        self.btn_pin.bind(on_press=self.callbacks.get("toggle_pin"))
        header.add_widget(self.btn_pin)

        self.add_widget(header)

    def _build_status_bar(self):
        """Ligne d'état indiquant le geste courant et l'action en cours."""
        self.status_bar = CardLayout(orientation="horizontal", size_hint=(1.0, 0.10), padding=(6, 2))

        self.label_status_text = Label(
            text="Geste : Aucun | Action : En attente",
            font_size="11sp",
            color=config.COLOR_TEXT_PRIMARY,
            halign="center"
        )
        self.label_status_text.bind(size=lambda s, w: setattr(self.label_status_text, "text_size", (w[0], None)))
        self.status_bar.add_widget(self.label_status_text)

        self.add_widget(self.status_bar)

    def _build_action_buttons(self):
        """Boutons de commande ergonomiques et accessibles."""
        barre = BoxLayout(orientation="horizontal", spacing=5, size_hint=(1.0, 0.17))

        self.btn_camera = Button(
            text="Caméra",
            background_color=config.COLOR_PRIMARY,
            bold=True,
            font_size="11sp"
        )
        self.btn_camera.bind(on_press=self.callbacks.get("toggle_camera"))
        barre.add_widget(self.btn_camera)

        self.btn_control = Button(
            text="Activer",
            background_color=config.COLOR_SURFACE,
            bold=True,
            font_size="11sp"
        )
        self.btn_control.bind(on_press=self.callbacks.get("toggle_control"))
        barre.add_widget(self.btn_control)

        self.btn_emergency = Button(
            text="URGENCE",
            background_color=config.COLOR_DANGER,
            bold=True,
            font_size="11sp"
        )
        self.btn_emergency.bind(on_press=self.callbacks.get("emergency_stop"))
        barre.add_widget(self.btn_emergency)

        self.add_widget(barre)

    def update_status(self, mode, hands_count, fingers_count, gesture, action_text):
        """
        Met à jour les indicateurs visuels du tableau de bord.
        
        :param mode: Mode de contrôle actuel (ACTIF / EN PAUSE / DÉSACTIVÉ)
        :param hands_count: Nombre de mains détectées
        :param fingers_count: Nombre de doigts levés
        :param gesture: Geste validé
        :param action_text: Action exécutée
        """
        # Mise à jour du badge de mode
        self.badge_mode.text = f"[{mode}]"
        if mode == config.STATE_ACTIVE:
            self.badge_mode.color = config.COLOR_SUCCESS
        elif mode == config.STATE_PAUSED:
            self.badge_mode.color = config.COLOR_WARNING
        else:
            self.badge_mode.color = config.COLOR_TEXT_SECONDARY

        # Mise à jour du bandeau d'action
        self.label_status_text.text = f"{gesture} ({fingers_count}d) -> {action_text}"
