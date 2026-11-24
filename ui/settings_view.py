"""
Composant de configuration des paramètres de sensibilité et de lissage.
Permet d'ajuster en temps réel la réactivité de la souris, le lissage et le défilement.
"""

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.slider import Slider
import config


class SettingsWidget(BoxLayout):
    """Panneau de réglage des sensibilités avec curseurs (sliders)."""

    def __init__(self, on_change_callback=None, **kwargs):
        """
        Initialise les contrôles de réglage.
        
        :param on_change_callback: Fonction appelée lors d'une modification de paramètre
        """
        super().__init__(orientation="vertical", spacing=8, padding=8, **kwargs)
        self.on_change_callback = on_change_callback

        # Titre
        titre = Label(
            text="RÉGLAGES SENSIBILITÉ",
            bold=True,
            font_size="13sp",
            color=config.COLOR_PRIMARY,
            size_hint=(1.0, 0.15)
        )
        self.add_widget(titre)

        # 1. Slider Lissage Souris (taille du tampon de moyenne mobile)
        self.smoothing_label = Label(
            text=f"Lissage curseur : {config.SMOOTHING_BUFFER_SIZE}",
            font_size="12sp",
            size_hint=(1.0, 0.15)
        )
        self.add_widget(self.smoothing_label)

        self.smoothing_slider = Slider(
            min=1, max=15, value=config.SMOOTHING_BUFFER_SIZE, step=1,
            size_hint=(1.0, 0.15)
        )
        self.smoothing_slider.bind(value=self._on_smoothing_change)
        self.add_widget(self.smoothing_slider)

        # 2. Slider Sensibilité Défilement (Scroll)
        self.scroll_label = Label(
            text=f"Vitesse défilement : {config.SCROLL_SENSITIVITY}",
            font_size="12sp",
            size_hint=(1.0, 0.15)
        )
        self.add_widget(self.scroll_label)

        self.scroll_slider = Slider(
            min=1, max=10, value=config.SCROLL_SENSITIVITY, step=1,
            size_hint=(1.0, 0.15)
        )
        self.scroll_slider.bind(value=self._on_scroll_change)
        self.add_widget(self.scroll_slider)

    def _on_smoothing_change(self, instance, value):
        """Gère le changement du slider de lissage."""
        valeur_entiere = int(value)
        self.smoothing_label.text = f"Lissage curseur : {valeur_entiere}"
        if self.on_change_callback:
            self.on_change_callback("smoothing", valeur_entiere)

    def _on_scroll_change(self, instance, value):
        """Gère le changement du slider de défilement."""
        valeur_entiere = int(value)
        self.scroll_label.text = f"Vitesse défilement : {valeur_entiere}"
        if self.on_change_callback:
            self.on_change_callback("scroll", valeur_entiere)
