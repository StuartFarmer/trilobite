"""Base analyzer contract."""

from __future__ import annotations


class Analyzer:
    """Base class for analyzers over strategy actions and exchange responses."""

    def analyze(self, actions, responses, *args, **kwargs):
        """Analyze simulation output rows."""

        raise NotImplementedError

    def plot(self, actions, responses, *args, **kwargs):
        """Optional visualization hook for analyzer subclasses."""

        raise NotImplementedError
