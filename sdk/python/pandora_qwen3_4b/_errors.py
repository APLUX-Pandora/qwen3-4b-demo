"""Typed SDK errors; each class has the LM contract category of its C ABI status."""


class Qwen3Error(RuntimeError):
    _category = "internal"

    def __init__(self, message, *, native_code=0, operation="", code=None):
        super().__init__(message)
        self.native_code, self.operation, self.code = native_code, operation, code

    @property
    def category(self):
        return self._category


class InputError(Qwen3Error, ValueError):
    _category = "input"


class UnsupportedFeatureError(Qwen3Error):
    _category = "unsupported"


class BusyError(Qwen3Error):
    _category = "busy"


class ClosedError(Qwen3Error):
    _category = "closed"


class ResourceError(Qwen3Error):
    _category = "resource"


class AuthorizationError(Qwen3Error):
    _category = "authorization"


class BackendError(Qwen3Error):
    _category = "backend"


class InternalError(Qwen3Error):
    _category = "internal"


BY_STATUS = {1: InputError, 2: UnsupportedFeatureError, 3: BusyError, 4: ClosedError, 5: ResourceError,
             6: AuthorizationError, 7: BackendError, 8: InternalError}
