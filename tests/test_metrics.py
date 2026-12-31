import os
import subprocess

import pytest

from miroir_code.analyzer import compute_local_metrics
from miroir_code.cli import _build_fallback_profile
from miroir_code.git_extractor import GitExtractor
from miroir_code.models import DimensionScore


@pytest.fixture
def commit(tmp_path):
    def git(*args, **env):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, env={**os.environ, **env})

    git("init", "-q")

    def _commit(path, message="message", hour=12):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"{message}{hour}\n")
        date = f"2026-01-05T{hour:02d}:30:00+03:00"
        git("add", ".")
        git("-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
            "commit", "-qm", message, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)

    _commit.extract = lambda: GitExtractor(str(tmp_path)).extract_commits()
    return _commit


def test_message_avec_barres_verticales(commit):
    commit("a.py", "un | deux\n\n| a | b |\n|---|---|\n\nfin | x")
    commit("b.py", "simple")
    commits = commit.extract()
    assert [c.subject for c in commits] == ["simple", "un | deux"]
    assert [c.file_names for c in commits] == [["b.py"], ["a.py"]]


def test_heures_nocturnes(commit):
    for i, hour in enumerate((21, 22, 23, 0, 4, 5, 12, 13)):
        commit(f"f{i}.py", hour=hour)
    assert compute_local_metrics(commit.extract())["nocturnal_pct"] == 50


def test_pourcentages_reels_et_scores_bornes(commit):
    commit("README.md")
    commit("docs.md")
    commit("src/a.py")
    commit("tests/test_a.py")
    metrics = compute_local_metrics(commit.extract())
    assert (metrics["docs_pct"], metrics["test_pct"], metrics["root_dir_count"]) == (50, 25, 2)
    profile = _build_fallback_profile(metrics)
    dims = {d.key: d for d in profile.dimensions}
    assert dims["docs_tendency"].score == 100
    assert dims["docs_tendency"].interpretation.startswith("50%")
    assert all(0 <= d.score <= 100 for d in profile.dimensions)


def test_score_de_l_ia_borne():
    assert DimensionScore(name="x", key="x", score=140, interpretation="").score == 100
