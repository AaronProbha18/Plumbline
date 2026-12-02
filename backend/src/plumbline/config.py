"""Re-exports the legacy-variable check; it lives in `core.settings`."""

from plumbline.core.settings import LegacyConfigError, check_legacy_env

__all__ = ["LegacyConfigError", "check_legacy_env"]
