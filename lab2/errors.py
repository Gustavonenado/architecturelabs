"""
domain/errors.py — доменні помилки. Не знають про HTTP.
"""


class DomainError(Exception):
    """Базова доменна помилка."""
    pass


class ValidationError(DomainError):
    pass


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass
