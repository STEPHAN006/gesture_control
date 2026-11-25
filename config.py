"""
Fichier de configuration global pour le projet VisionControl.
Centralise toutes les constantes, dimensions, seuils et paramètres graphiques.
Évite l'usage de "chiffres magiques" dans la logique applicative.
"""

# ====================================================================
# Configuration de la Webcam
# ====================================================================
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30

# ====================================================================
# Configuration de MediaPipe Hands
# ====================================================================
# Nombre maximum de mains suivies simultanément
MAX_NUM_HANDS = 2

# Seuils de confiance pour la détection et le suivi (entre 0.0 et 1.0)
DETECTION_CONFIDENCE = 0.7
TRACKING_CONFIDENCE = 0.5

# ====================================================================
# Index des 21 repères anatomiques (Landmarks) MediaPipe
# ====================================================================
WRIST = 0

THUMB_CMC = 1
THUMB_MCP = 2
THUMB_IP = 3
THUMB_TIP = 4

INDEX_MCP = 5
INDEX_PIP = 6
INDEX_DIP = 7
INDEX_TIP = 8

MIDDLE_MCP = 9
MIDDLE_PIP = 10
MIDDLE_DIP = 11
MIDDLE_TIP = 12

RING_MCP = 13
RING_PIP = 14
RING_DIP = 15
RING_TIP = 16

PINKY_MCP = 17
PINKY_PIP = 18
PINKY_DIP = 19
PINKY_TIP = 20

# ====================================================================
# Noms des Gestes Reconnus
# ====================================================================
GESTURE_NONE = "Aucun"
GESTURE_PALM_OPEN = "Paume ouverte (Activer)"
GESTURE_FIST = "Poing fermé (Pause)"
GESTURE_INDEX_POINTING = "Index pointé (Souris)"
GESTURE_CLICK_INDEX_PINKY = "Index + Auriculaire (Clic gauche)"
GESTURE_PINCH = "Pincement (Clic alternatif)"
GESTURE_TWO_FINGERS = "Deux doigts (Défilement)"
GESTURE_THREE_FINGERS = "Trois doigts (Volume 1 main)"

# ====================================================================
# Paramètres du Contrôle à Deux Mains (Volume axe X, Luminosité axe Y)
# ====================================================================
TWO_HANDS_X_MIN = 0.08   # Écart horizontal min pour volume à 0%
TWO_HANDS_X_MAX = 0.55   # Écart horizontal max pour volume à 100%

TWO_HANDS_Y_MIN = 0.05   # Écart vertical min pour luminosité à 10%
TWO_HANDS_Y_MAX = 0.45   # Écart vertical max pour luminosité à 100%

BRIGHTNESS_MIN_PERCENT = 10
BRIGHTNESS_MAX_PERCENT = 100

# ====================================================================
# États du Contrôle PC
# ====================================================================
STATE_DISABLED = "DÉSACTIVÉ"
STATE_ACTIVE = "ACTIF"
STATE_PAUSED = "EN PAUSE"

# ====================================================================
# Paramètres de Stabilisation et Filtrage
# ====================================================================
# Nombre d'images consécutives nécessaires pour valider un changement de geste
STABILIZATION_FRAMES = 5

# Nombre de positions conservées pour le lissage du curseur (moyenne mobile)
SMOOTHING_BUFFER_SIZE = 5

# ====================================================================
# Paramètres du Contrôleur Souris et Clic
# ====================================================================
# Distance normalisée (0.0 à 1.0) sous laquelle le pincement est considéré comme un clic
PINCH_CLICK_THRESHOLD = 0.05

# Délai minimal en secondes entre deux clics consécutifs (anti-rebond)
CLICK_COOLDOWN_SECONDS = 0.35

# Marge relative aux bords de l'image vidéo pour faciliter l'accès aux coins de l'écran
# 0.15 signifie qu'une marge de 15% de chaque côté est réservée
CAMERA_MARGIN_RATIO = 0.15

# ====================================================================
# Paramètres du Défilement (Scroll)
# ====================================================================
# Sensibilité de défilement (nombre de crans par mouvement détecté)
SCROLL_SENSITIVITY = 3

# Déplacement vertical minimal pour déclencher un défilement
SCROLL_DEADZONE = 0.015

# ====================================================================
# Paramètres du Volume Sonore
# ====================================================================
# Distances normalisées min et max entre le pouce et l'index pour régler le volume
VOLUME_MIN_DISTANCE = 0.04
VOLUME_MAX_DISTANCE = 0.22

# ====================================================================
# Thème Graphique (Couleurs Kivy au format RGBA 0.0 - 1.0)
# ====================================================================
COLOR_BACKGROUND = (0.11, 0.12, 0.15, 1.0)       # Gris très sombre
COLOR_SURFACE = (0.16, 0.18, 0.22, 1.0)          # Gris moyen pour les cartes/panneaux
COLOR_PRIMARY = (0.24, 0.55, 0.94, 1.0)          # Bleu d'accentuation
COLOR_SUCCESS = (0.20, 0.78, 0.45, 1.0)          # Vert validation
COLOR_WARNING = (0.95, 0.65, 0.15, 1.0)          # Jaune/orange pause
COLOR_DANGER = (0.92, 0.28, 0.28, 1.0)           # Rouge arrêt d'urgence
COLOR_TEXT_PRIMARY = (0.95, 0.95, 0.96, 1.0)     # Blanc cassé
COLOR_TEXT_SECONDARY = (0.65, 0.68, 0.74, 1.0)   # Gris clair
