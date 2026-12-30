"""Agents IA - Interface et implémentations"""
import asyncio
import shutil
import subprocess
import time
from abc import ABC, abstractmethod
from typing import Optional

from ..models import AgentConfig, AgentResponse, AgentType


class AgentBase(ABC):
    """Interface de base pour tous les agents"""

    def __init__(self, config: AgentConfig):
        self.config = config

    @abstractmethod
    async def analyze(self, prompt: str) -> AgentResponse:
        """Envoie le prompt à l'agent et retourne la réponse"""
        pass

    def _check_cli_available(self) -> bool:
        """Vérifie si le CLI de l'agent est installé"""
        return shutil.which(self.config.command) is not None


class ClaudeCodeAgent(AgentBase):
    """Agent Claude Code (Anthropic)"""

    async def analyze(self, prompt: str) -> AgentResponse:
        if not self._check_cli_available():
            return AgentResponse(
                success=False,
                content="",
                error="Claude Code CLI non trouvé. Installez-le: https://claude.ai/code",
                duration_ms=0,
            )

        start = time.time()
        try:
            # claude -p "prompt" --print
            cmd = [self.config.command] + self.config.args + [prompt]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**__import__("os").environ, **self.config.env},
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.config.timeout
            )
            duration = int((time.time() - start) * 1000)

            if proc.returncode != 0:
                return AgentResponse(
                    success=False,
                    content=stdout.decode() if stdout else "",
                    error=stderr.decode() if stderr else f"Exit code: {proc.returncode}",
                    duration_ms=duration,
                )

            return AgentResponse(
                success=True,
                content=stdout.decode().strip() if stdout else "",
                duration_ms=duration,
            )
        except asyncio.TimeoutError:
            return AgentResponse(
                success=False,
                content="",
                error=f"Timeout après {self.config.timeout}s",
                duration_ms=int((time.time() - start) * 1000),
            )
        except Exception as e:
            return AgentResponse(
                success=False,
                content="",
                error=str(e),
                duration_ms=int((time.time() - start) * 1000),
            )


class CodexAgent(AgentBase):
    """Agent Codex (OpenAI)"""

    async def analyze(self, prompt: str) -> AgentResponse:
        if not self._check_cli_available():
            return AgentResponse(
                success=False,
                content="",
                error="Codex CLI non trouvé. Installez-le: https://github.com/openai/codex",
                duration_ms=0,
            )

        start = time.time()
        try:
            # codex exec "prompt"
            cmd = [self.config.command] + self.config.args + [prompt]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**__import__("os").environ, **self.config.env},
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.config.timeout
            )
            duration = int((time.time() - start) * 1000)

            if proc.returncode != 0:
                return AgentResponse(
                    success=False,
                    content=stdout.decode() if stdout else "",
                    error=stderr.decode() if stderr else f"Exit code: {proc.returncode}",
                    duration_ms=duration,
                )

            return AgentResponse(
                success=True,
                content=stdout.decode().strip() if stdout else "",
                duration_ms=duration,
            )
        except asyncio.TimeoutError:
            return AgentResponse(
                success=False,
                content="",
                error=f"Timeout après {self.config.timeout}s",
                duration_ms=int((time.time() - start) * 1000),
            )
        except Exception as e:
            return AgentResponse(
                success=False,
                content="",
                error=str(e),
                duration_ms=int((time.time() - start) * 1000),
            )


class GeminiAgent(AgentBase):
    """Agent Gemini CLI (Google)"""

    async def analyze(self, prompt: str) -> AgentResponse:
        if not self._check_cli_available():
            return AgentResponse(
                success=False,
                content="",
                error="Gemini CLI non trouvé. Installez-le: https://github.com/google-gemini/gemini-cli",
                duration_ms=0,
            )

        start = time.time()
        try:
            # gemini -p "prompt"
            cmd = [self.config.command] + self.config.args + [prompt]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**__import__("os").environ, **self.config.env},
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.config.timeout
            )
            duration = int((time.time() - start) * 1000)

            if proc.returncode != 0:
                return AgentResponse(
                    success=False,
                    content=stdout.decode() if stdout else "",
                    error=stderr.decode() if stderr else f"Exit code: {proc.returncode}",
                    duration_ms=duration,
                )

            return AgentResponse(
                success=True,
                content=stdout.decode().strip() if stdout else "",
                duration_ms=duration,
            )
        except asyncio.TimeoutError:
            return AgentResponse(
                success=False,
                content="",
                error=f"Timeout après {self.config.timeout}s",
                duration_ms=int((time.time() - start) * 1000),
            )
        except Exception as e:
            return AgentResponse(
                success=False,
                content="",
                error=str(e),
                duration_ms=int((time.time() - start) * 1000),
            )


class CustomAgent(AgentBase):
    """Agent personnalisé - n'importe quel CLI stdin/stdout"""

    async def analyze(self, prompt: str) -> AgentResponse:
        if not self._check_cli_available():
            return AgentResponse(
                success=False,
                content="",
                error=f"Commande personnalisée non trouvée: {self.config.command}",
                duration_ms=0,
            )

        start = time.time()
        try:
            # Le prompt est passé via stdin
            cmd = [self.config.command] + self.config.args
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**__import__("os").environ, **self.config.env},
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(input=prompt.encode()), timeout=self.config.timeout
            )
            duration = int((time.time() - start) * 1000)

            if proc.returncode != 0:
                return AgentResponse(
                    success=False,
                    content=stdout.decode() if stdout else "",
                    error=stderr.decode() if stderr else f"Exit code: {proc.returncode}",
                    duration_ms=duration,
                )

            return AgentResponse(
                success=True,
                content=stdout.decode().strip() if stdout else "",
                duration_ms=duration,
            )
        except asyncio.TimeoutError:
            return AgentResponse(
                success=False,
                content="",
                error=f"Timeout après {self.config.timeout}s",
                duration_ms=int((time.time() - start) * 1000),
            )
        except Exception as e:
            return AgentResponse(
                success=False,
                content="",
                error=str(e),
                duration_ms=int((time.time() - start) * 1000),
            )


def create_agent(config: AgentConfig) -> AgentBase:
    """Factory pour créer l'agent approprié"""
    agents = {
        AgentType.CLAUDE_CODE: ClaudeCodeAgent,
        AgentType.CODEX: CodexAgent,
        AgentType.GEMINI: GeminiAgent,
        AgentType.CUSTOM: CustomAgent,
    }
    agent_class = agents.get(config.type)
    if not agent_class:
        raise ValueError(f"Type d'agent non supporté: {config.type}")
    return agent_class(config)


def get_default_agents() -> dict[AgentType, AgentConfig]:
    """Retourne les configs par défaut pour les agents connus"""
    return {
        AgentType.CLAUDE_CODE: AgentConfig(
            type=AgentType.CLAUDE_CODE,
            command="claude",
            args=["-p"],  # --print mode
        ),
        AgentType.CODEX: AgentConfig(
            type=AgentType.CODEX,
            command="codex",
            args=["exec"],
        ),
        AgentType.GEMINI: AgentConfig(
            type=AgentType.GEMINI,
            command="gemini",
            args=["-p"],
        ),
    }