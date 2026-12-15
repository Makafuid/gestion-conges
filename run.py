#!/usr/bin/env python3
"""Lance l'application de gestion des congés en une seule commande.

    python run.py                      API (port 8000) + interface web (port 3000)
    python run.py --prod               idem, avec l'interface compilée (démarrage plus rapide)
    python run.py --backend-seulement  API seule
    python run.py --tests              lance les tests automatisés du backend

Au premier lancement, le script prépare tout seul l'environnement Python et les
dépendances du frontend. Aux lancements suivants, il ne réinstalle que ce qui a changé.
Il n'utilise que la bibliothèque standard : il fonctionne avant toute installation.
"""
import argparse
import hashlib
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent
BACKEND = RACINE / "backend"
FRONTEND = RACINE / "frontend"
VENV = BACKEND / ".venv"

HOTE = "127.0.0.1"
PORT_API = 8000
PORT_WEB = 3000
URL_API = f"http://{HOTE}:{PORT_API}"
URL_WEB = f"http://{HOTE}:{PORT_WEB}"

EST_WINDOWS = os.name == "nt"


# --- Affichage et sorties ----------------------------------------------------

def afficher(message: str) -> None:
    print(f"[conges] {message}", flush=True)


def sortir(message: str) -> None:
    """Affiche une erreur claire et arrête le script."""
    print(f"\n[conges] ERREUR : {message}", file=sys.stderr, flush=True)
    sys.exit(1)


def executer(commande: list[str], cwd: Path, description: str) -> None:
    """Exécute une commande en affichant sa sortie ; arrête le script en cas d'échec."""
    resultat = subprocess.run(commande, cwd=cwd)
    if resultat.returncode != 0:
        sortir(f"échec de l'étape « {description} » (voir les messages ci-dessus).")


def empreinte(*fichiers: Path) -> str:
    """Empreinte du contenu des fichiers : sert à savoir si les dépendances ont changé."""
    h = hashlib.sha256()
    for fichier in fichiers:
        if fichier.exists():
            h.update(fichier.read_bytes())
    return h.hexdigest()


# --- Préparation du backend --------------------------------------------------

def python_du_venv() -> Path:
    return VENV / ("Scripts/python.exe" if EST_WINDOWS else "bin/python")


def preparer_backend() -> Path:
    """Crée l'environnement virtuel et installe les dépendances si nécessaire."""
    if sys.version_info < (3, 11):
        sortir(
            f"Python 3.11 ou plus est requis (version détectée : {sys.version.split()[0]})."
        )

    if not python_du_venv().exists():
        afficher("Création de l'environnement Python (première fois seulement)...")
        executer([sys.executable, "-m", "venv", str(VENV)], BACKEND, "création de l'environnement")

    exigences = BACKEND / "requirements.txt"
    marqueur = VENV / ".requirements.sha256"
    actuelle = empreinte(exigences)
    if not marqueur.exists() or marqueur.read_text().strip() != actuelle:
        afficher("Installation des dépendances du backend...")
        executer(
            [str(python_du_venv()), "-m", "pip", "install", "-q",
             "--disable-pip-version-check", "-r", str(exigences)],
            BACKEND,
            "installation des dépendances Python",
        )
        marqueur.write_text(actuelle)  # écrit seulement après un succès
    return python_du_venv()


# --- Préparation du frontend -------------------------------------------------

def preparer_frontend() -> str | None:
    """Installe les dépendances du frontend. Retourne le chemin de npm, ou None s'il n'existe pas."""
    if not (FRONTEND / "package.json").exists():
        return None

    npm, node = shutil.which("npm"), shutil.which("node")
    if not npm or not node:
        sortir(
            "Node.js 20 ou plus est requis pour l'interface web (https://nodejs.org). "
            "Installez-le, ouvrez un NOUVEAU terminal, puis relancez la commande. "
            "Vous pouvez aussi lancer l'API seule avec : python run.py --backend-seulement"
        )
    version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    if int(version.lstrip("v").split(".")[0]) < 20:
        sortir(f"Node.js 20 ou plus est requis (version détectée : {version}).")

    marqueur = FRONTEND / "node_modules" / ".empreinte"
    actuelle = empreinte(FRONTEND / "package.json", FRONTEND / "package-lock.json")
    if not marqueur.exists() or marqueur.read_text().strip() != actuelle:
        afficher("Installation des dépendances du frontend (quelques minutes la première fois)...")
        executer([npm, "install"], FRONTEND, "installation des dépendances npm")
        marqueur.write_text(actuelle)
    return npm


# --- Lancement et arrêt des serveurs -----------------------------------------

def port_occupe(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOTE, port)) == 0


def lancer(commande: list[str], cwd: Path, env: dict | None = None) -> subprocess.Popen:
    """Démarre un serveur dans son propre groupe de processus, pour pouvoir l'arrêter entièrement."""
    options = {}
    if EST_WINDOWS:
        options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    return subprocess.Popen(commande, cwd=cwd, env=env, **options)


def arreter(processus: subprocess.Popen) -> None:
    """Arrête un serveur et tous ses sous-processus (npm lance node en dessous)."""
    if processus.poll() is not None:
        return
    if EST_WINDOWS:
        subprocess.run(
            ["taskkill", "/PID", str(processus.pid), "/T", "/F"], capture_output=True
        )
    else:
        try:
            os.killpg(os.getpgid(processus.pid), signal.SIGTERM)
        except ProcessLookupError:
            return
    try:
        processus.wait(timeout=10)
    except subprocess.TimeoutExpired:
        processus.kill()


def attendre(url: str, processus: subprocess.Popen, delai: int) -> bool:
    """Attend qu'un serveur réponde. Retourne False s'il plante ou si le délai est dépassé."""
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        if processus.poll() is not None:
            return False
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except urllib.error.HTTPError:
            return True  # le serveur répond, même par une erreur HTTP : il est démarré
        except (urllib.error.URLError, OSError):
            time.sleep(0.5)
    return False


# --- Programme principal -----------------------------------------------------

def lire_arguments() -> argparse.Namespace:
    parseur = argparse.ArgumentParser(description="Lance l'application de gestion des congés.")
    parseur.add_argument("--backend-seulement", action="store_true", help="lance l'API seule")
    parseur.add_argument("--prod", action="store_true", help="compile l'interface avant de la servir")
    parseur.add_argument("--tests", action="store_true", help="lance les tests du backend")
    return parseur.parse_args()


def afficher_resume(avec_frontend: bool) -> None:
    print("\n" + "=" * 64)
    print("  Application prête")
    print("=" * 64)
    if avec_frontend:
        print(f"  Interface web : {URL_WEB}")
    print(f"  API           : {URL_API}")
    print(f"  Documentation : {URL_API}/docs")
    print()
    print("  Comptes de test (mot de passe commun : Conges2026!)")
    print("    Gestionnaire RH  : rh1@conges.tg")
    print("    Chef de service  : chef.etatcivil@conges.tg")
    print("    Agent            : agent1.etatcivil@conges.tg")
    print()
    print("  Ctrl + C pour tout arrêter.")
    print("=" * 64 + "\n", flush=True)


def main() -> None:
    args = lire_arguments()
    python = preparer_backend()

    if args.tests:
        afficher("Lancement des tests automatisés...")
        sys.exit(subprocess.run([str(python), "-m", "pytest", "-q"], cwd=BACKEND).returncode)

    npm = None if args.backend_seulement else preparer_frontend()
    avec_frontend = npm is not None
    if not args.backend_seulement and not avec_frontend:
        afficher("Interface web absente : seule l'API est lancée.")

    ports = [PORT_API] + ([PORT_WEB] if avec_frontend else [])
    for port in ports:
        if port_occupe(port):
            sortir(
                f"le port {port} est déjà utilisé. Fermez le programme qui l'occupe "
                "(souvent un ancien lancement encore ouvert dans un autre terminal)."
            )

    env_frontend = {**os.environ, "NEXT_PUBLIC_API_URL": URL_API}
    if avec_frontend and args.prod:
        afficher("Compilation de l'interface...")
        executer([npm, "run", "build"], FRONTEND, "compilation du frontend")
    # (la compilation est faite ci-dessus, avant de démarrer quoi que ce soit)

    processus: dict[str, subprocess.Popen] = {}
    try:
        afficher("Démarrage de l'API...")
        processus["API"] = lancer(
            [str(python), "-m", "uvicorn", "app.main:app", "--host", HOTE, "--port", str(PORT_API)],
            BACKEND,
        )
        if not attendre(f"{URL_API}/sante", processus["API"], delai=60):
            sortir("l'API n'a pas démarré (voir les messages ci-dessus).")

        if avec_frontend:
            afficher("Démarrage de l'interface web...")
            commande = [npm, "run", "start" if args.prod else "dev", "--",
                        "--hostname", HOTE, "--port", str(PORT_WEB)]
            processus["Interface web"] = lancer(commande, FRONTEND, env_frontend)
            if not attendre(URL_WEB, processus["Interface web"], delai=180):
                sortir("l'interface web n'a pas démarré (voir les messages ci-dessus).")

        afficher_resume(avec_frontend)

        # Surveillance : si un serveur s'arrête, on arrête l'autre.
        while True:
            time.sleep(0.5)
            for nom, p in processus.items():
                if p.poll() is not None:
                    sortir(f"le serveur « {nom} » s'est arrêté (code {p.returncode}).")
    except KeyboardInterrupt:
        print()
        afficher("Arrêt demandé.")
    finally:
        for p in processus.values():
            arreter(p)
        afficher("Serveurs arrêtés.")


if __name__ == "__main__":
    main()