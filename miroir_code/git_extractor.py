"""Extraction des données Git"""
import subprocess
from datetime import datetime
from pathlib import Path

from git import Repo

from .models import CommitData, GitStats


class GitExtractor:
    """Extrait et structure les données depuis l'historique Git"""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path).resolve()
        self.repo = Repo(self.repo_path)

    def extract_commits(self, limit: int = 500) -> list[CommitData]:
        """Extrait les N derniers commits avec détails"""
        commits = []

        # Séparateurs de contrôle : un « | » ou un saut de ligne dans un message ne gêne pas
        log_format = "%x1e" + "%x1f".join(["%H", "%h", "%an", "%ae", "%aI", "%s", "%b", ""])

        try:
            result = subprocess.run(
                [
                    "git",
                    "-C",
                    str(self.repo_path),
                    "log",
                    f"-{limit}",
                    "--pretty=format:" + log_format,
                    "--numstat",
                    "--no-merges",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Erreur git log: {e.stderr}")

        for record in result.stdout.split("\x1e")[1:]:
            hash_, short_hash, author, email, date_str, subject, body, numstat = record.split("\x1f", 7)

            insertions = deletions = 0
            file_names: list[str] = []
            for line in numstat.splitlines():
                # insertions\tdeletions\tfichier (« - » pour un binaire)
                parts = line.split("\t", 2)
                if len(parts) == 3:
                    insertions += int(parts[0]) if parts[0] != "-" else 0
                    deletions += int(parts[1]) if parts[1] != "-" else 0
                    file_names.append(parts[2])

            commits.append(
                CommitData(
                    hash=hash_,
                    short_hash=short_hash,
                    author=author,
                    author_email=email,
                    date=datetime.fromisoformat(date_str.replace("Z", "+00:00")),
                    message=f"{subject}\n{body}".strip(),
                    subject=subject,
                    body=body.strip(),
                    files_changed=len(file_names),
                    insertions=insertions,
                    deletions=deletions,
                    file_names=file_names,
                )
            )

        return commits

    def get_stats(self, commits: list[CommitData]) -> GitStats:
        """Calcule les stats globales"""
        if not commits:
            return GitStats(
                total_commits=0,
                commits_analyzed=0,
                date_range=(datetime.now(), datetime.now()),
                unique_authors=0,
                total_insertions=0,
                total_deletions=0,
                total_files_changed=0,
            )

        dates = [c.date for c in commits]
        authors = set(c.author_email for c in commits)

        return GitStats(
            total_commits=len(list(self.repo.iter_commits("--all"))),
            commits_analyzed=len(commits),
            date_range=(min(dates), max(dates)),
            unique_authors=len(authors),
            total_insertions=sum(c.insertions for c in commits),
            total_deletions=sum(c.deletions for c in commits),
            total_files_changed=sum(c.files_changed for c in commits),
        )
