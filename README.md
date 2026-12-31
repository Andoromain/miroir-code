# Miroir de Code

Analyse ton historique Git et génère ton "profil développeur" avec ASCII art dans le terminal.

## Concept

> "Le noctambule méticuleux", "Le refactorisateur compulsif", "L'architecte pragmatique"...

Ton historique de commits raconte une histoire. Ce outil l'extrait, la fait analyser par un agent IA (Claude Code, Codex, Gemini, etc.), et t'affiche ton portrait en ASCII.

## Installation

```bash
git clone https://github.com/Andoromain/miroir-code.git
./miroir-code/install.sh
```

Le script installe `uv` s'il manque, puis la commande `miroir-code`, utilisable depuis n'importe quel dossier.

Mettre à jour : `git pull` puis `./install.sh`. Désinstaller : `uv tool uninstall miroir-code`.

## Utilisation

```bash
# Analyse le repo courant avec Claude Code (défaut)
miroir-code

# Spécifier un repo et un agent
miroir-code /chemin/du/projet --agent codex

# Sauvegarder le rapport en Markdown
miroir-code --output rapport.md

# Lister les agents disponibles
miroir-code --list-agents
```

## Agents supportés

| Agent | Commande | Note |
|-------|----------|------|
| Claude Code | `claude -p` | Nécessite `claude` CLI configuré |
| Codex | `codex exec` | Nécessite `codex` CLI |
| Gemini CLI | `gemini -p` | Gratuit, gros contexte |
| Personnalisé | N'importe quel CLI stdin/stdout | Via `--agent custom --agent-cmd "cmd"` |

L'agent choisi reçoit des données tirées de ton historique Git. Pour que tout reste sur ta machine, utilise les métriques locales seules : `miroir-code --agent custom --agent-cmd false`.

## Exemple de sortie

```
┌─────────────────────────────────────────────────────────────┐
│                    🪞 MIROIR DE CODE                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│      ███╗   ███╗ █████╗ ██████╗ ███████╗██╗                 │
│      ████╗ ████║██╔══██╗██╔══██╗██╔════╝██║                 │
│      ██╔████╔██║███████║██████╔╝█████╗  ██║                 │
│      ██║╚██╔╝██║██╔══██║██╔══██╗██╔═══╝  ██║                 │
│      ██║ ╚═╝ ██║██║  ██║██║  ██║███████╗███████╗            │
│      ╚═╝     ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝╚══════╝            │
│                                                              │
│  🎭 Profil : Le Refactorisateur Noctambule                  │
│                                                              │
│  📊 Métriques (500 derniers commits)                        │
│  ┌──────────────────┬───────┬────────────────────────────┐  │
│  │ Dimension        │ Score │ Interprétation             │  │
│  ├──────────────────┼───────┼────────────────────────────┤  │
│  │ Heures nocturnes │ 87%   │ Code surtout 22h-4h        │  │
│  │ Taille commits   │ 34%   │ Petits commits atomiques   │  │
│  │ Ratio refactor   │ 72%   │ "refactor" dans 72% msgs   │  │
│  │ Diversité fichiers│ 91%  │ Touche à tout              │  │
│  │ Régularité       │ 56%   │ Par bursts, pas quotidien  │  │
│  └──────────────────┴───────┴────────────────────────────┘  │
│                                                              │
│  💡 "Tu nettoies le code pendant que les autres dorment."   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Architecture

```
miroir-code/
├── miroir_code/
│   ├── __init__.py
│   ├── cli.py           # Point d'entrée Typer/Click
│   ├── git_extractor.py # git log → données structurées
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py      # Interface AgentBase
│   │   ├── claude_code.py
│   │   ├── codex.py
│   │   ├── gemini.py
│   │   └── custom.py
│   ├── analyzer.py      # Prompt building + parsing réponse
│   ├── renderer.py      # Rich + pyfiglet output
│   └── models.py        # Pydantic models
├── tests/
├── pyproject.toml
└── README.md
```

## Développement

```bash
# Installer en mode dev
pip install -e ".[dev]"

# Lancer les tests
pytest

# Linter
ruff check .
```

## Licence

MIT