# ValidationError, PermissionDeniedError — Owner: Backend 1


class ValidationError(Exception):
    """A business rule (R1–R11) was broken. The message is shown to the user as is."""


# Subclass so a route that catches ValidationError also catches ownership errors
class PermissionDeniedError(ValidationError):
    """The user tried to change something they don't own (e.g. R6)."""
