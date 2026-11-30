"""Domain exceptions for the Spotter application."""


class SpotterError(Exception):
    """Base class for all Spotter domain errors."""


class EmailAlreadyRegistered(SpotterError):
    """An account with this email address already exists."""


class InvalidCredentials(SpotterError):
    """The email or password is wrong."""


class NotAuthenticated(SpotterError):
    """The request has no valid login session."""


class AccountNotFound(SpotterError):
    """No account exists for the given identifier."""


class MediaNotFound(SpotterError):
    """The owner has no media file with the given ID."""


class InvalidMediaId(SpotterError):
    """A media ID is malformed (e.g. could escape the owner's folder)."""


class WallNotFound(SpotterError):
    """The owner has no wall with the given ID."""


class ProblemNotFound(SpotterError):
    """The owner has no problem with the given ID."""


class HoldNotFound(SpotterError):
    """The hold doesn't exist on the problem's wall."""


class InvalidPhoto(SpotterError):
    """An upload isn't a usable photo (wrong format, unreadable or too large)."""
