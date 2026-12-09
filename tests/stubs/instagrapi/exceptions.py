"""Stub exceptions for offline tests."""


class ChallengeRequired(Exception):
    pass


class LoginRequired(Exception):
    pass


class PleaseWaitFewMinutes(Exception):
    pass


class RateLimitError(Exception):
    pass
