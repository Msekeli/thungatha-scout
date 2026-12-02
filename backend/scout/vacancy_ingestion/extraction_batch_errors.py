class ActiveExtractionBatchError(RuntimeError):
    def __init__(self, batch: dict | None) -> None:
        super().__init__("An extraction batch is already active.")
        self.batch = batch


class InvalidExtractionBatchTransition(RuntimeError):
    """Raised when a run-control action is invalid for the current state."""
