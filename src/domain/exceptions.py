class AdAlreadyArchivedError(Exception):
    """Попытка изменить уже архивированное объявление."""


class AdBlockedError(Exception):
    """Попытка изменить заблокированное объявление."""


class AdNotBlockableError(Exception):
    """Попытка заблокировать архивированное объявление."""


class InvalidAdError(ValueError):
    """Нарушение инварианта объявления (невалидные поля)."""
