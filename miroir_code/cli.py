"""Point d'entrée CLI principal"""
import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from . import __version__
from .agents import AgentConfig, AgentType, create_agent, get_default_agents
from .analyzer import build_prompt, compute_local_metrics, parse_agent_response
from .git_extractor import GitExtractor
from .models import AnalysisRequest
from .renderer import Renderer

app = typer.Typer(
    name="miroir-code",
    help="🪞 Analyse ton historique Git et génère ton profil développeur avec ASCII art",
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console()


def version_callback(value: bool):
    if value:
        console.print(f"miroir-code v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False, "--version", "-v", callback=version_callback, is_eager=True, help="Afficher la version"
    ),
):
    """🪞 Miroir de Code - Ton reflet dans l'historique Git"""
    pass


@app.command()
def analyze(
    repo: str = typer.Argument(".", help="Chemin vers le repo Git (défaut: répertoire courant)"),
    agent: str = typer.Option(
        "claude-code",
        "--agent",
        "-a",
        help="Agent à utiliser: claude-code, codex, gemini, ou custom",
        case_sensitive=False,
    ),
    agent_cmd: Optional[str] = typer.Option(
        None,
        "--agent-cmd",
        help="Commande personnalisée pour agent custom (ex: 'mon-agent --flag')",
    ),
    agent_args: Optional[str] = typer.Option(
        None,
        "--agent-args",
        help="Arguments supplémentaires pour l'agent (séparés par des espaces)",
    ),
    limit: int = typer.Option(500, "--limit", "-n", help="Nombre de commits à analyser"),
    output: Optional[str] = typer.Option(
        None, "--output", "-o", help="Fichier de sortie (Markdown si .md, JSON si .json)"
    ),
    format: str = typer.Option(
        "terminal", "--format", "-f", help="Format: terminal, markdown, json"
    ),
    no_ascii: bool = typer.Option(False, "--no-ascii", help="Désactiver l'ASCII art"),
    list_agents: bool = typer.Option(False, "--list-agents", help="Lister les agents disponibles"),
):
    """Analyse le repo et génère le profil développeur"""
    if list_agents:
        _list_agents()
        raise typer.Exit()

    repo_path = Path(repo).resolve()
    if not (repo_path / ".git").exists():
        console.print(f"[red]❌ Pas de repo Git trouvé dans: {repo_path}[/]")
        raise typer.Exit(1)

    # Configuration agent
    agent_config = _build_agent_config(agent, agent_cmd, agent_args)
    if not agent_config:
        raise typer.Exit(1)

    # Lancer l'analyse
    asyncio.run(_run_analysis(repo_path, agent_config, limit, output, format, no_ascii))


def _list_agents():
    """Affiche les agents disponibles"""
    console.print("\n[bold]Agents supportés:[/]\n")
    agents = get_default_agents()
    for atype, config in agents.items():
        available = "✅" if __import__("shutil").which(config.command) else "❌"
        console.print(f"  {available} [cyan]{atype.value}[/] -> {config.command} {' '.join(config.args)}")
    console.print("\n[dim]Utilisez --agent custom --agent-cmd 'cmd' pour un agent personnalisé[/]\n")


def _build_agent_config(
    agent_name: str, custom_cmd: Optional[str], custom_args: Optional[str]
) -> Optional[AgentConfig]:
    """Construit la config agent depuis les args CLI"""
    agents = get_default_agents()

    # Agent standard
    for atype, config in agents.items():
        if atype.value == agent_name.lower():
            return config

    # Agent custom
    if agent_name.lower() == "custom" or custom_cmd:
        if not custom_cmd:
            console.print("[red]❌ --agent-cmd requis pour agent custom[/]")
            return None
        parts = custom_cmd.split()
        args = parts[1:] if len(parts) > 1 else []
        if custom_args:
            args.extend(custom_args.split())
        return AgentConfig(
            type=AgentType.CUSTOM,
            command=parts[0],
            args=args,
        )

    console.print(f"[red]❌ Agent inconnu: {agent_name}[/]")
    console.print("Agents disponibles: " + ", ".join(a.value for a in agents.keys()))
    return None


async def _run_analysis(
    repo_path: Path,
    agent_config: AgentConfig,
    limit: int,
    output_file: Optional[str],
    output_format: str,
    no_ascii: bool,
):
    """Exécute l'analyse complète"""
    console.print(f"[cyan]📂 Analyse de: {repo_path}[/]")
    console.print(f"[cyan]🤖 Agent: {agent_config.command} {' '.join(agent_config.args)}[/]")
    console.print(f"[cyan]📊 Limite: {limit} commits[/]\n")

    # 1. Extraire les commits
    with console.status("[bold]Extraction de l'historique Git...[/]"):
        extractor = GitExtractor(str(repo_path))
        commits = extractor.extract_commits(limit)
        stats = extractor.get_stats(commits)

    console.print(f"[green]✅ {len(commits)} commits extraits[/]")

    # 2. Calculer métriques locales (fallback + données pour prompt)
    with console.status("[bold]Calcul des métriques...[/]"):
        local_metrics = compute_local_metrics(commits)

    # 3. Construire le prompt
    prompt = build_prompt(
        commits=commits,
        stats=stats,
        hour_dist=local_metrics.get("hour_dist", {}),
        day_dist=local_metrics.get("day_dist", {}),
        top_langs=local_metrics.get("top_langs", []),
        top_patterns=local_metrics.get("top_patterns", []),
    )

    # 4. Appeler l'agent
    with console.status(f"[bold]Analyse par {agent_config.command}...[/]"):
        agent = create_agent(agent_config)
        response = await agent.analyze(prompt)

    if not response.success:
        console.print(f"[red]❌ Erreur agent: {response.error}[/]")
        console.print("[yellow]⚠️ Utilisation des métriques locales comme fallback...[/]")
        profile = _build_fallback_profile(local_metrics)
    else:
        console.print(f"[green]✅ Analyse terminée ({response.duration_ms}ms)[/]")
        try:
            profile = parse_agent_response(response)
        except ValueError as e:
            console.print(f"[yellow]⚠️ Réponse agent invalide, fallback local: {e}[/]")
            profile = _build_fallback_profile(local_metrics)

    profile.commits_analyzed = len(commits)

    # 5. Rendu
    renderer = Renderer(console)

    if output_format == "terminal" or output_file is None:
        renderer.render(profile, show_ascii=not no_ascii)

    # 6. Sauvegarde si demandée
    if output_file:
        out_path = Path(output_file)
        if out_path.suffix == ".md":
            content = renderer.render_markdown(profile)
        elif out_path.suffix == ".json":
            content = renderer.render_json(profile)
        else:
            content = renderer.render_markdown(profile)  # défaut markdown

        out_path.write_text(content, encoding="utf-8")
        console.print(f"[green]💾 Rapport sauvegardé: {out_path}[/]")


def _build_fallback_profile(metrics: dict) -> "DeveloperProfile":
    """Construit un profil basique depuis les métriques locales (sans agent)"""
    from .models import DeveloperProfile, DimensionScore

    dims = [
        DimensionScore(
            name="Heures nocturnes",
            key="nocturnal",
            score=metrics.get("nocturnal_pct", 0),
            interpretation=f"{metrics.get('nocturnal_pct', 0):.0f}% des commits entre 22h-5h",
            raw_value=metrics.get("nocturnal_pct", 0),
        ),
        DimensionScore(
            name="Taille commits",
            key="commit_size",
            score=metrics.get("commit_size_score", 50),
            interpretation="Petits commits atomiques" if metrics.get("commit_size_score", 50) > 50 else "Gros commits",
            raw_value=metrics.get("commit_size_score", 50),
        ),
        DimensionScore(
            name="Ratio refactor",
            key="refactor_ratio",
            score=metrics.get("refactor_pct", 0),
            interpretation=f"{metrics.get('refactor_pct', 0):.0f}% des messages contiennent refactor/cleanup",
            raw_value=metrics.get("refactor_pct", 0),
        ),
        DimensionScore(
            name="Diversité fichiers",
            key="file_diversity",
            score=metrics.get("file_diversity", 50),
            interpretation=f"{metrics.get('extension_count', 0)} langages/extensions différents",
            raw_value=metrics.get("file_diversity", 50),
        ),
        DimensionScore(
            name="Régularité",
            key="regularity",
            score=metrics.get("regularity", 50),
            interpretation="Rythme régulier" if metrics.get("regularity", 50) > 50 else "Par bursts",
            raw_value=metrics.get("regularity", 50),
        ),
        DimensionScore(
            name="Tendance tests",
            key="test_tendency",
            score=metrics.get("test_score", 0),
            interpretation=f"{metrics.get('test_pct', 0):.0f}% fichiers de test",
            raw_value=metrics.get("test_pct", 0),
        ),
        DimensionScore(
            name="Documentation",
            key="docs_tendency",
            score=metrics.get("docs_score", 0),
            interpretation=f"{metrics.get('docs_pct', 0):.0f}% fichiers docs/markdown",
            raw_value=metrics.get("docs_pct", 0),
        ),
        DimensionScore(
            name="Portée large",
            key="scope_breadth",
            score=metrics.get("scope_breadth", 50),
            interpretation=f"{metrics.get('root_dir_count', 0)} dossiers à la racine",
            raw_value=metrics.get("scope_breadth", 50),
        ),
    ]

    # Générer un surnom simple basé sur la dimension max
    max_dim = max(dims, key=lambda d: d.score)
    nicknames = {
        "nocturnal": "Le Noctambule",
        "commit_size": "L'Atomiste",
        "refactor_ratio": "Le Refactorisseur",
        "file_diversity": "Le Polyglotte",
        "regularity": "Le Métronome",
        "test_tendency": "Le Gardien des Tests",
        "docs_tendency": "Le Scribe",
        "scope_breadth": "L'Architecte",
    }
    nickname = nicknames.get(max_dim.key, "Le Développeur")

    return DeveloperProfile(
        nickname=nickname,
        tagline=f"Ton profil selon {max_dim.name.lower()} (mode local)",
        dimensions=dims,
        summary=f"Analyse locale sans agent IA. Ta dimension dominante: {max_dim.name} ({max_dim.score:.0f}%). "
                f"Installe un agent (Claude Code, Codex, Gemini) pour une analyse narrative complète.",
    )


def entree():
    """Point d'entrée : la sous-commande `analyze` est facultative"""
    import sys

    args = sys.argv[1:]
    if not args or args[0] not in ("analyze", "--version", "-v"):
        sys.argv.insert(1, "analyze")
    app()


if __name__ == "__main__":
    entree()
