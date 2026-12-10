"""Project-specific exceptions."""


class SemanticSearchError(Exception):
    """Base class for all errors raised by this package."""


class DataValidationError(SemanticSearchError, ValueError):
    """The dataset is missing columns or has invalid content."""


class ConfigError(SemanticSearchError, ValueError):
    """The configuration file is invalid."""


class ModelNotFoundError(SemanticSearchError, FileNotFoundError):
    """The trained model file does not exist or is not a valid model bundle."""
