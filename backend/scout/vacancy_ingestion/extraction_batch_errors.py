class ActiveExtractionBatchError(RuntimeError):
    def __init__(self, batch: dict) -> None:
        super().__init__("An extraction batch is already active.")
        self.batch = batch
