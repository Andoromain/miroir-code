"""Rendu terminal avec Rich et pyfiglet"""
from typing import Optional

from rich.align import Align
from rich.box import DOUBLE, ROUNDED
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

import pyfiglet

from .models import DeveloperProfile, DimensionScore


class Renderer:
    """Rendu du profil dans le terminal"""

    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()

    def render(self, profile: DeveloperProfile, show_ascii: bool = True) -> None:
        """Affiche le profil complet"""
        if show_ascii:
            self._render_ascii_title(profile.nickname)

        self._render_profile_panel(profile)
        self._render_dimensions_table(profile.dimensions)
        self._render_summary(profile.summary)

    def _render_ascii_title(self, nickname: str) -> None:
        """Affiche le titre en ASCII art"""
        # Utiliser pyfiglet pour le titre principal
        fig = pyfiglet.Figlet(font="slant", width=120)
        ascii_art = fig.renderText("MIROIR DE CODE")

        # Centrer et colorer
        lines = ascii_art.split("\n")
        colored_lines = []
        for i, line in enumerate(lines):
            if line.strip():
                # Gradient de couleur
                style = "bold cyan" if i < len(lines) // 2 else "bold magenta"
                colored_lines.append(f"[{style}]{line}[/]")
            else:
                colored_lines.append("")

        self.console.print("\n".join(colored_lines))
        self.console.print()

    def _render_profile_panel(self, profile: DeveloperProfile) -> None:
        """Affiche le panneau principal avec surnom et tagline"""
        content = Text()
        content.append("🎭  ", style="bold")
        content.append(profile.nickname, style="bold yellow on black")
        content.append("\n\n")
        content.append("💬  ", style="bold")
        content.append(profile.tagline, style="italic cyan")

        panel = Panel(
            Align.center(content),
            title="[bold]PROFIL DÉVELOPPEUR[/]",
            subtitle=f"[dim]Basé sur {profile.commits_analyzed} commits[/]",
            box=DOUBLE,
            border_style="bright_blue",
            padding=(1, 4),
        )
        self.console.print(panel)
        self.console.print()

    def _render_dimensions_table(self, dimensions: list[DimensionScore]) -> None:
        """Affiche le tableau des dimensions avec barres de progression"""
        table = Table(
            title="[bold]MÉTRIQUES DU PROFIL[/]",
            box=ROUNDED,
            border_style="bright_blue",
            show_header=True,
            header_style="bold cyan",
        )

        table.add_column("Dimension", style="bold", no_wrap=True)
        table.add_column("Score", justify="right", no_wrap=True)
        table.add_column("Barre", no_wrap=True)
        table.add_column("Interprétation", style="dim")

        for dim in dimensions:
            # Barre de progression visuelle
            bar_length = 20
            filled = int((dim.score / 100) * bar_length)
            bar = "█" * filled + "░" * (bar_length - filled)

            # Couleur selon score
            if dim.score >= 75:
                bar_style = "green"
                score_style = "bold green"
            elif dim.score >= 50:
                bar_style = "yellow"
                score_style = "bold yellow"
            else:
                bar_style = "red"
                score_style = "bold red"

            table.add_row(
                dim.name,
                f"[{score_style}]{dim.score:.0f}%[/]",
                f"[{bar_style}]{bar}[/]",
                dim.interpretation,
            )

        self.console.print(table)
        self.console.print()

    def _render_summary(self, summary: str) -> None:
        """Affiche le résumé narratif"""
        panel = Panel(
            Text(summary, style="white"),
            title="[bold]RÉSUMÉ[/]",
            box=ROUNDED,
            border_style="green",
            padding=(1, 2),
        )
        self.console.print(panel)

    def render_markdown(self, profile: DeveloperProfile) -> str:
        """Génère un rapport Markdown"""
        lines = [
            "# 🪞 Miroir de Code - Rapport de Profil",
            "",
            f"## 🎭 {profile.nickname}",
            f"*{profile.tagline}*",
            "",
            "## 📊 Métriques",
            "",
            "| Dimension | Score | Interprétation |",
            "|-----------|-------|----------------|",
        ]

        for dim in profile.dimensions:
            lines.append(f"| {dim.name} | {dim.score:.0f}% | {dim.interpretation} |")

        lines.extend([
            "",
            "## 📝 Résumé",
            "",
            profile.summary,
            "",
            "---",
            "*Généré par Miroir de Code*",
        ])

        return "\n".join(lines)

    def render_json(self, profile: DeveloperProfile) -> str:
        """Génère une sortie JSON"""
        import json
        return json.dumps(profile.model_dump(), ensure_ascii=False, indent=2, default=str)