"""Selectable structural-revision backends behind the shared mask/lock operator contract.

An omitted backend is the released D operator with unchanged provenance. Naming a
backend adds versioned `backend` metadata to each revision's provenance. The E backend,
conditional denoiser inpainting, was archived on 30 November 2026 with the diffusion
code (tag archive/diffusion-corpus-2026-11-30); D is the only backend.
"""

from typing import Literal

from nde.narrative.base import Strict


class DRevisionBackend(Strict):
    """The LLM planner returns a complete candidate under the explicit mask."""

    version: Literal["1"] = "1"
    kind: Literal["d"]


type RevisionBackend = DRevisionBackend
