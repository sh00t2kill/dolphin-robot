class LoginError(Exception):
    def __init__(self, message: str = "Failed to login"):
        super().__init__(message)
        self.error = message


class TokenRejectedError(LoginError):
    """Cognito explicitly rejected the token (e.g. NotAuthorizedException).

    Only this error means the stored refresh token is really invalid or
    expired. Plain LoginError from a Cognito call can also be a network
    error, timeout or 5xx, which must not wipe the stored login.
    """
