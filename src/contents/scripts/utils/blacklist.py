#!/usr/bin/env python3

"""System and user-configured path and extension blacklisting."""

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
from typing import Any

BLACKLIST_EXACT = frozenset(
    {
        "/",
        "/home",
        "/run",
        "/run/media",
        "/media",
        "/mnt",
    }
)

BLACKLIST_PREFIXES = (
    "/tmp/",
    "/proc/",
    "/sys/",
    "/dev/",
)


def _normalize_path(path: str) -> str:
    return os.path.abspath(os.path.normpath(os.path.expanduser(path)))


def normalize_excluded_extensions(raw_extensions: Any) -> list[str]:
    """Normalize user-configured file extensions to lowercase '.ext' form."""
    if not isinstance(raw_extensions, list):
        return []
    seen: set[str] = set()
    normalized: list[str] = []
    for entry in raw_extensions:
        if not isinstance(entry, str):
            continue
        cleaned = entry.strip().lower()
        if not cleaned:
            continue
        if cleaned.startswith("*."):
            cleaned = cleaned[1:]
        elif not cleaned.startswith("."):
            cleaned = f".{cleaned}"
        if cleaned == "." or cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)
    return normalized


@dataclass(frozen=True)
class BlacklistFilter:
    """Pre-normalized blacklist rules for repeated path/extension checks."""

    home_dir: str
    excluded_dirs: tuple[str, ...]
    excluded_exts: frozenset[str]

    @classmethod
    def from_config(
        cls,
        excluded_directories: list[str] | tuple[str, ...] | None = None,
        excluded_extensions: list[str] | tuple[str, ...] | None = None,
        home_dir: str | None = None,
    ) -> "BlacklistFilter":
        resolved_home = (
            _normalize_path(home_dir)
            if home_dir is not None
            else _normalize_path("~")
        )
        norm_dirs: list[str] = []
        if excluded_directories:
            for raw_dir in excluded_directories:
                if isinstance(raw_dir, str) and raw_dir.strip():
                    norm_dirs.append(_normalize_path(raw_dir.strip()))

        raw_ext_list = (
            list(excluded_extensions) if excluded_extensions else []
        )
        norm_exts = frozenset(normalize_excluded_extensions(raw_ext_list))
        return cls(
            home_dir=resolved_home,
            excluded_dirs=tuple(norm_dirs),
            excluded_exts=norm_exts,
        )

    def is_extension_excluded(
        self,
        target_path: str,
        *,
        is_known_file: bool = False,
    ) -> bool:
        """Return True if a non-directory path matches an excluded ext."""
        if not target_path or not self.excluded_exts:
            return False
        normalized = _normalize_path(target_path)
        if not is_known_file and os.path.isdir(normalized):
            return False
        suffix = Path(normalized).suffix.lower()
        return bool(suffix and suffix in self.excluded_exts)

    def is_path_blacklisted(
        self,
        target_path: str,
        *,
        is_known_file: bool = False,
    ) -> bool:
        """Return True if a path matches system or user exclusion rules."""
        if not target_path:
            return True

        normalized = _normalize_path(target_path)
        if normalized in BLACKLIST_EXACT or normalized == self.home_dir:
            return True
        if normalized.startswith(BLACKLIST_PREFIXES):
            return True

        for excluded in self.excluded_dirs:
            if normalized == excluded or normalized.startswith(
                excluded + os.sep
            ):
                return True

        return self.is_extension_excluded(
            normalized, is_known_file=is_known_file
        )


@lru_cache(maxsize=16)
def _cached_filter(
    home_dir: str,
    dirs_key: tuple[str, ...],
    exts_key: tuple[str, ...],
) -> BlacklistFilter:
    return BlacklistFilter.from_config(
        excluded_directories=dirs_key,
        excluded_extensions=exts_key,
        home_dir=home_dir,
    )


def _to_hashable_str_tuple(
    values: list[str] | tuple[str, ...] | None,
) -> tuple[str, ...]:
    if not values:
        return ()
    return tuple(entry for entry in values if isinstance(entry, str))


def is_extension_excluded(
    target_path: str,
    excluded_extensions: list[str] | None = None,
    *,
    is_known_file: bool = False,
) -> bool:
    """Return True if a non-directory path matches an excluded extension."""
    if not target_path or not excluded_extensions:
        return False
    rule_filter = _cached_filter(
        _normalize_path("~"),
        (),
        _to_hashable_str_tuple(excluded_extensions),
    )
    return rule_filter.is_extension_excluded(
        target_path, is_known_file=is_known_file
    )


def is_path_blacklisted(
    target_path: str,
    excluded_directories: list[str] | None = None,
    excluded_extensions: list[str] | None = None,
    *,
    is_known_file: bool = False,
) -> bool:
    """Return True if a path is a system location or user-excluded target."""
    if not target_path:
        return True
    rule_filter = _cached_filter(
        _normalize_path("~"),
        _to_hashable_str_tuple(excluded_directories),
        _to_hashable_str_tuple(excluded_extensions),
    )
    return rule_filter.is_path_blacklisted(
        target_path, is_known_file=is_known_file
    )
