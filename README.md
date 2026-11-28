# VisionControl — Contrôleur PC par Gestes de la Main

VisionControl est une application de bureau pédagogique développée en **Python 3**, permettant de contrôler son ordinateur (déplacement de souris, clic, défilement, volume système) à l'aide de gestes de la main captés par une webcam.

Ce projet est conçu pour des étudiants en informatique : chaque module est court, lisible, sans abstractions complexes, et directement reproductible à la main lors d'un examen ou d'une soutenance orale.

## Démarrage rapide

Le projet fonctionne principalement sous Linux avec Python 3.10 ou plus récent.

```bash
git clone <url-du-depot>
cd GestureControl
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Branchez la webcam avant le lancement. Dans l'interface, cliquez sur **Caméra**, puis sur **Activer Contrôle**. Le contrôle est désactivé par défaut pour éviter les mouvements involontaires de la souris. Pour quitter l'environnement virtuel, utilisez `deactivate`.

## Prérequis système

Sur Ubuntu, Debian ou Pop!_OS :

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip pulseaudio-utils alsa-utils
```

Selon la configuration, l'accès à la webcam peut nécessiter :

```bash
sudo usermod -aG video "$USER"
```

Déconnectez-vous puis reconnectez-vous après cette commande. Les commandes `pactl` ou `amixer` sont utilisées pour le volume ; leur disponibilité peut varier selon votre distribution.

## Modèle MediaPipe

Le fichier `assets/models/hand_landmarker.task` est indispensable et est déjà inclus dans le dépôt. Il ne faut pas l'ajouter au `.gitignore`.

S'il manque, téléchargez-le avec :

```bash
mkdir -p assets/models
curl -L -o assets/models/hand_landmarker.task \
  "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
```

## Utilisation

- **Paume ouverte** : active ou réactive le contrôle.
- **Poing fermé** : met le contrôle en pause.
- **Index seul** : déplace la souris.
- **Index + auriculaire** : clic gauche.
- **Index + majeur** : défilement vertical.
- **Deux mains** : contrôle du volume ou de la luminosité.

Le bouton d'arrêt d'urgence interrompt immédiatement le contrôle. Le mécanisme de sécurité de PyAutoGUI s'active également en déplaçant la souris dans un coin de l'écran.

## Tests

Depuis la racine du projet, avec l'environnement virtuel activé :

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

Les tests ne nécessitent normalement pas de webcam.

---

## 1. Technologies Utilisées

- **Python 3.12+**
- **Kivy (v2.3+)** : Interface graphique compacte en mode incrustation (PiP), redimensionnable et épinglée en bas à gauche de l'écran.
- **OpenCV (v4.6+)** : Capture du flux vidéo webcam et traitement d'image.
- **MediaPipe (Google)** : Détection des 21 repères anatomiques (landmarks) 3D de la main via le modèle officiel `HandLandmarker`.
- **NumPy** : Calculs géométriques et manipulation de matrices d'images.
- **Contrôle Système Universel (Wayland & X11)** :
  - **Linux Wayland (COSMIC, GNOME, Sway)** : Prise en charge native via le sous-système kernel `uinput` (`evdev`), permettant de déplacer le curseur et de cliquer n'importe où (y compris dans Google Chrome et sur le bureau).
  - **X11 / Fallback** : Prise en charge complémentaire via `PyAutoGUI`.
- **Audio Linux** : Prise en charge native de PulseAudio / PipeWire (`pactl`) et ALSA (`amixer`).

---

## 2. Table des Gestes Reconnus

| Geste | Doigts Levés | Action Déclenchée | Ergonomie & Précision |
|---|---|---|---|
| **Paume ouverte** | 5 doigts levés | **Activer / Réactiver** le contrôle | Validation sur 5 frames consécutives |
| **Poing fermé** | 0 doigt levé | **Mettre en pause** le contrôle | Bloque instantanément toute action souris |
| **Index seul pointé** | 1 doigt (Index) | **Déplacer la souris** | Mouvement continu, lissé et sans latence |
| **Index + Auriculaire** | 2 doigts (Index + Petit doigt) | **Clic gauche** | Le curseur s'arrête à sa position et clique |
| **Deux doigts levés** | Index + Majeur | **Défilement (Scroll)** | Détection de translation verticale $\Delta y$ |
| **Deux mains (Axe X)** | 2 mains (Index 1 & Index 2) | **Contrôle du Volume** | Écart horizontal $\Delta X$ mappé de 0% à 100% |
| **Deux mains (Axe Y)** | 2 mains (Index 1 & Index 2) | **Contrôle de Luminosité** | Écart vertical $\Delta Y$ mappé de 10% à 100% |

---

## 3. Structure du Projet

```text
VisionControl/
├── main.py                     # Point d'entrée et boucle applicative Kivy
├── requirements.txt            # Dépendances Python nécessaires
├── README.md                   # Présentation générale du projet
├── STUDENT_GUIDE.md            # Guide pédagogique complet pour étudiants
├── config.py                   # Centralisation des constantes et paramètres
│
├── core/                       # Logique métier et vision par ordinateur
│   ├── __init__.py
│   ├── camera.py               # Gestionnaire webcam OpenCV
│   ├── hand_detector.py        # Détecteur MediaPipe HandLandmarker (21 points)
│   ├── finger_counter.py       # Algorithme de comptage des doigts levés
│   ├── gesture_recognizer.py   # Identification géométrique des 6 gestes
│   ├── gesture_stabilizer.py   # Filtrage anti-rebond temporel (anti-saccades)
│   ├── calibration.py          # Projection repère caméra -> écran et lissage
│   ├── mouse_controller.py     # Contrôleur curseur et clics PyAutoGUI
│   ├── scroll_controller.py    # Défilement vertical haut / bas
│   └── volume_controller.py    # Contrôleur audio Linux (pactl / amixer)
│
├── ui/                         # Interface utilisateur Kivy
│   ├── __init__.py
│   ├── dashboard.py            # Assemblage du tableau de bord complet
│   ├── camera_view.py          # Affichage de la texture vidéo et annotations
│   ├── settings_view.py        # Curseur de sensibilité et lissage
│   └── history_view.py         # Journal chronologique des actions
│
├── utils/                      # Fonctions mathématiques utilitaires
│   ├── __init__.py
│   └── helpers.py              # Distance euclidienne, clamp, map_range
│
├── assets/
│   ├── icons/                  # Icônes de l'interface
│   └── models/
│       └── hand_landmarker.task # Modèle officiel pré-entraîné MediaPipe
│
└── tests/                      # Tests unitaires automatisés
    ├── test_finger_counter.py
    ├── test_gesture_recognizer.py
    └── test_end_to_end.py
```

---

## 4. Installation et Démarrage

### Prérequis sous Linux (Pop!_OS, Ubuntu, Debian)

Vérifiez que Python 3 et les utilitaires système sont installés :
```bash
sudo apt update
sudo apt install -y python3 python3-pip pulseaudio-utils
```

### Installation des bibliothèques Python

Installez les dépendances via le fichier `requirements.txt` :
```bash
pip install -r requirements.txt
```

### Modèle MediaPipe HandLandmarker

Le modèle officiel pré-entraîné par Google (`hand_landmarker.task`, 7.5 Mo) est déjà inclus dans le dossier `assets/models/`.  
Si vous devez le télécharger à nouveau :
```bash
curl -L -o assets/models/hand_landmarker.task "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
```

### Lancement de l'Application

Exécutez simplement :
```bash
python3 main.py
```

---

## 5. Mesures de Sécurité et Robustesse

1. **Activation manuelle explicite** : Au démarrage, le contrôle PC est strictement **DÉSACTIVÉ**. L'utilisateur doit cliquer sur **"Activer Contrôle"** ou utiliser la paume ouverte.
2. **Bouton ARRÊT D'URGENCE** : Un bouton rouge interrompt instantanément toute interaction avec la souris et le clavier.
3. **Fail-Safe PyAutoGUI** : Glisser la souris physiquement dans un coin de l'écran déclenche l'arrêt d'urgence PyAutoGUI.
4. **Anti-rebond sur le clic (Cooldown)** : Un délai minimal (0.35 s) empêche les clics multiples involontaires.
5. **Déconnexion sécurisée de la webcam** : Si la caméra est coupée ou indisponible, l'application désactive automatiquement le contrôle PC sans planter.

---

## 6. Exécution des Tests Unitaires

Pour exécuter la suite de tests automatisés :
```bash
python3 -m unittest discover tests
```
Toutes les fonctions clés (comptage de doigts, reconnaissance des gestes, filtre de stabilisation, calibration et chaîne complète) sont testées avec 100% de succès.
