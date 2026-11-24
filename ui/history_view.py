"""
Composant d'affichage de l'historique des gestes et actions exécutés.
Affiche les événements récents sous forme de journal chronologique avec horodatage.
"""

from datetime import datetime
from collections import deque
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
import config


class HistoryWidget(BoxLayout):
    """Panneau listant les dernières actions détectées et exécutées."""

    def __init__(self, max_items=8, **kwargs):
        """
        Initialise le journal d'historique.
        
        :param max_items: Nombre maximal de lignes visibles
        """
        super().__init__(orientation="vertical", spacing=4, padding=8, **kwargs)
        self.max_items = max_items
        self.history_items = deque(maxlen=max_items)

        # Titre de la section
        titre = Label(
            text="HISTORIQUE DES ACTIONS",
            bold=True,
            font_size="13sp",
            color=config.COLOR_PRIMARY,
            size_hint=(1.0, 0.15)
        )
        self.add_widget(titre)

        # Zone de texte contenant le journal complet
        self.log_label = Label(
            text="Aucun événement enregistré.",
            font_size="12sp",
            color=config.COLOR_TEXT_SECONDARY,
            halign="left",
            valign="top",
            size_hint=(1.0, 0.85)
        )
        self.log_label.bind(size=self._update_text_bounds)
        self.add_widget(self.log_label)

    def _update_text_bounds(self, instance, value):
        """Adapte l'alignement du texte aux dimensions du widget."""
        self.log_label.text_size = value

    def add_entry(self, gesture_name, action_description):
        """
        Ajoute une entrée horodatée à l'historique.
        
        :param gesture_name: Nom du geste reconnu
        :param action_description: Description de l'action système exécutée
        """
        heure_actuelle = datetime.now().strftime("%H:%M:%S")
        ligne = f"[{heure_actuelle}] {gesture_name} -> {action_description}"
        self.history_items.appendleft(ligne)

        # Reconstruction du texte à afficher
        self.log_label.text = "\n".join(self.history_items)

    def clear(self):
        """Efface l'ensemble de l'historique."""
        self.history_items.clear()
        self.log_label.text = "Historique réinitialisé."
