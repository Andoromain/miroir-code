"""Extraction des données Git"""
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional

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

        # Format: hash|short_hash|author|email|date_iso|subject|body|files_changed|insertions|deletions|file_names
        # On utilise git log avec --numstat pour avoir les stats par fichier
        log_format = "%H|%h|%an|%ae|%aI|%s|%b"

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

        # Parser la sortie
        current_commit: Optional[CommitData] = None
        file_names: list[str] = []
        insertions = 0
        deletions = 0
        files_changed = 0

        for line in result.stdout.strip().split("\n"):
            if not line:
                continue

            if "|" in line and not line.startswith(" "):
                # Nouveau commit - sauvegarder le précédent
                if current_commit:
                    current_commit.file_names = file_names
                    current_commit.insertions = insertions
                    current_commit.deletions = deletions
                    current_commit.files_changed = files_changed
                    commits.append(current_commit)

                # Parser le nouveau commit
                parts = line.split("|", 6)
                if len(parts) >= 7:
                    hash_, short_hash, author, email, date_str, subject, body = parts
                    current_commit = CommitData(
                        hash=hash_,
                        short_hash=short_hash,
                        author=author,
                        author_email=email,
                        date=datetime.fromisoformat(date_str.replace("Z", "+00:00")),
                        message=f"{subject}\n{body}".strip(),
                        subject=subject,
                        body=body.strip(),
                        files_changed=0,
                        insertions=0,
                        deletions=0,
                        file_names=[],
                    )
                    file_names = []
                    insertions = 0
                    deletions = 0
                    files_changed = 0
            else:
                # Ligne --numstat: insertions\tdeletions\tfilename
                parts = line.split("\t")
                if len(parts) >= 3:
                    try:
                        ins = int(parts[0]) if parts[0] != "-" else 0
                        dels = int(parts[1]) if parts[1] != "-" else 0
                        fname = parts[2]
                        insertions += ins
                        deletions += dels
                        files_changed += 1
                        file_names.append(fname)
                    except ValueError:
                        pass

        # Dernier commit
        if current_commit:
            current_commit.file_names = file_names
            current_commit.insertions = insertions
            current_commit.deletions = deletions
            current_commit.files_changed = files_changed
            commits.append(current_commit)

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