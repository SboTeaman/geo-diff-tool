"""Custom exception hierarchy for geo-diff-tool."""


class GeoDiffError(Exception):
    """Base exception for all geo-diff-tool errors."""


class ValidationError(GeoDiffError):
    """Raised when geometry or attribute validation fails."""


class UnsupportedFormatError(GeoDiffError):
    """Raised when an input file format is not supported."""


class PathTraversalError(GeoDiffError):
    """Raised when a path contains traversal components (..)."""


class FileTooLargeError(GeoDiffError):
    """Raised when an input file exceeds the maximum allowed size."""


class GeometryTooComplexError(GeoDiffError):
    """Raised when a geometry exceeds the maximum vertex count."""
