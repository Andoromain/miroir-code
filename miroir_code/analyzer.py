"""Analyseur - Construction du prompt et parsing de la réponse"""
import json
import re
from typing import Optional

from .models import AgentResponse, CommitData, DeveloperProfile, DimensionScore, GitStats


# Prompt système pour l'analyse
SYSTEM_PROMPT = """Tu es un analyseur de profil développeur. Tu reçois des données structurées sur l'historique Git d'un développeur (500 derniers commits) et tu dois en extraire un "profil de personnalité" de développeur.

RÈGLES STRICTES:
1. Réponds UNIQUEMENT en JSON valide, sans texte avant/après
2. Le JSON doit correspondre exactement au schéma ci-dessous
3. Sois créatif mais ancré dans les données réelles
4. Les scores sont de 0 à 100
5. Les surnoms doivent être évocateurs et amusants (ex: "Le Refactorisseur Noctambule", "L'Architecte Pragmatique", "Le Gardien des Tests")"""

USER_PROMPT_TEMPLATE = """Analyse ces données Git et génère mon profil développeur.

=== STATS GLOBALES ===
- Commits analysés: {commits_analyzed}
- Période: {date_start} à {date_end}
- Auteurs uniques: {unique_authors}
- Total lignes ajoutées: {total_insertions:,}
- Total lignes supprimées: {total_deletions:,}
- Fichiers modifiés: {total_files_changed:,}

=== DISTRIBUTION HORAIRE (heure -> nb commits) ===
{hour_dist}

=== FRÉQUENCE PAR JOUR (jour -> nb commits) ===
{day_dist}

=== TOP LANGAGES (extention -> count) ===
{top_langs}

=== TOP PATTERNS FICHIERS (pattern -> count) ===
{top_patterns}

=== ÉCHANTILLON COMMITS (20 derniers) ===
{commit_samples}

Schéma de réponse JSON obligatoire:
{{
  "nickname": "string - surnom évocateur (ex: Le Refactorisseur Noctambule)",
  "tagline": "string - phrase courte qui résume le profil",
  "dimensions": [
    {{"name": "string", "key": "string", "score": 0-100, "interpretation": "string", "raw_value": number}},
    ...
  ],
  "summary": "string - paragraphe narratif 3-4 phrases"
}}

Dimensions REQUISES (dans cet ordre):
1. "Heures nocturnes" (key: nocturnal) - % commits entre 22h-5h
2. "Taille commits" (key: commit_size) - inversement proportionnel à la taille moyenne
3. "Ratio refactor" (key: refactor_ratio) - % messages contenant refactor/cleanup/fix/tidy
4. "Diversité fichiers" (key: file_diversity) - nombre extensions uniques / total fichiers
5. "Régularité" (key: regularity) - inverse de l'écart-type des commits par jour
6. "Tendance tests" (key: test_tendency) - % fichiers test/ spec/ _test.
7. "Documentation" (key: docs_tendency) - % commits touchant .md/.rst/.txt/docs/
8. "Portée large" (key: scope_breadth) - nombre dossiers racine différents touchés

Calcule les scores basés sur les VRAIES données fournies. Sois précis."""


def build_prompt(
    commits: list[CommitData],
    stats: GitStats,
    hour_dist: dict[int, int],
    day_dist: dict[str, int],
    top_langs: list[tuple[str, int]],
    top_patterns: list[tuple[str, int]],
) -> str:
    """Construit le prompt complet pour l'agent"""

    # Échantillon de 20 derniers commits
    samples = []
    for c in commits[:20]:
        samples.append(
            f"- [{c.short_hash}] {c.subject} "
            f"(+{c.insertions}/-{c.deletions} | {len(c.file_names)} fichiers | {c.date.strftime('%Y-%m-%d %H:%M')})"
        )

    return USER_PROMPT_TEMPLATE.format(
        commits_analyzed=stats.commits_analyzed,
        date_start=stats.date_range[0].strftime("%Y-%m-%d"),
        date_end=stats.date_range[1].strftime("%Y-%m-%d"),
        unique_authors=stats.unique_authors,
        total_insertions=stats.total_insertions,
        total_deletions=stats.total_deletions,
        total_files_changed=stats.total_files_changed,
        hour_dist=json.dumps(hour_dist, ensure_ascii=False),
        day_dist=json.dumps(day_dist, ensure_ascii=False),
        top_langs=json.dumps(top_langs, ensure_ascii=False),
        top_patterns=json.dumps(top_patterns, ensure_ascii=False),
        commit_samples="\n".join(samples),
    )


def parse_agent_response(response: AgentResponse) -> DeveloperProfile:
    """Parse la réponse JSON de l'agent en DeveloperProfile"""
    if not response.success:
        raise ValueError(f"Agent error: {response.error}")

    content = response.content.strip()

    # Essayer d'extraire le JSON (parfois l'agent ajoute du texte autour)
    json_match = re.search(r"\{.*\}", content, re.DOTALL)
    if json_match:
        content = json_match.group(0)

    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise ValueError(f"Réponse agent invalide (pas du JSON): {e}\nContenu: {content[:500]}")

    # Valider et construire le profil
    dimensions = []
    for d in data.get("dimensions", []):
        dimensions.append(
            DimensionScore(
                name=d["name"],
                key=d["key"],
                score=float(d["score"]),
                interpretation=d["interpretation"],
                raw_value=d.get("raw_value"),
            )
        )

    return DeveloperProfile(
        nickname=data.get("nickname", "Le Développeur Mystérieux"),
        tagline=data.get("tagline", "Code en silence, parle en commits"),
        dimensions=dimensions,
        summary=data.get("summary", "Profil généré automatiquement."),
    )


def compute_local_metrics(commits: list[CommitData]) -> dict:
    """Calcule des métriques locales (sans agent) pour fallback/validation"""
    if not commits:
        return {}

    total = len(commits)

    # Heures nocturnes (22h-5h)
    nocturnal = sum(1 for c in commits if c.date.hour >= 22 or c.date.hour < 5)
    nocturnal_pct = (nocturnal / total) * 100

    # Taille moyenne commits
    avg_size = sum(c.insertions + c.deletions for c in commits) / total
    # Score inversé: petits commits = score élevé
    commit_size_score = max(0, 100 - (avg_size / 50) * 100)

    # Ratio refactor
    refactor_keywords = ["refactor", "cleanup", "tidy", "reorganize", "restructure", "simplify"]
    refactor_count = sum(
        1 for c in commits if any(kw in c.subject.lower() for kw in refactor_keywords)
    )
    refactor_pct = (refactor_count / total) * 100

    # Diversité fichiers
    all_extensions = set()
    all_files = []
    for c in commits:
        for f in c.file_names:
            all_files.append(f)
            ext = f.split(".")[-1] if "." in f else "noext"
            all_extensions.add(ext)
    file_diversity = (len(all_extensions) / max(len(all_files), 1)) * 100

    # Régularité (commits par jour)
    from collections import Counter
    day_counts = Counter(c.date.strftime("%Y-%m-%d") for c in commits)
    if len(day_counts) > 1:
        import statistics
        mean_daily = statistics.mean(day_counts.values())
        stdev_daily = statistics.stdev(day_counts.values()) if len(day_counts) > 1 else 0
        regularity = max(0, 100 - (stdev_daily / max(mean_daily, 1)) * 100)
    else:
        regularity = 100

    # Tests
    test_files = sum(
        1 for c in commits for f in c.file_names
        if any(p in f.lower() for p in ["test", "spec", "_test.", "tests/"])
    )
    test_pct = (test_files / max(len(all_files), 1)) * 100

    # Docs
    doc_files = sum(
        1 for c in commits for f in c.file_names
        if f.lower().endswith((".md", ".rst", ".txt", ".adoc")) or "/docs/" in f.lower()
    )
    docs_pct = (doc_files / max(len(all_files), 1)) * 100

    # Portée (dossiers racine)
    root_dirs = set()
    for f in all_files:
        if "/" in f:
            root_dirs.add(f.split("/")[0])
    scope_breadth = min(100, len(root_dirs) * 10)

    return {
        "nocturnal_pct": nocturnal_pct,
        "commit_size_score": commit_size_score,
        "refactor_pct": refactor_pct,
        "file_diversity": min(100, file_diversity * 5),  # scaling
        "regularity": regularity,
        "test_pct": test_pct,
        "test_score": min(100, test_pct * 2),  # scaling
        "docs_pct": docs_pct,
        "docs_score": min(100, docs_pct * 5),  # scaling
        "scope_breadth": scope_breadth,
        "extension_count": len(all_extensions),
        "root_dir_count": len(root_dirs),
        "hour_dist": {h: sum(1 for c in commits if c.date.hour == h) for h in range(24)},
        "day_dist": dict(day_counts),
        "top_langs": list(Counter(f.split(".")[-1] for f in all_files if "." in f).most_common(10)),
        "top_patterns": list(Counter("/".join(f.split("/")[:2]) for f in all_files if "/" in f).most_common(10)),
    }