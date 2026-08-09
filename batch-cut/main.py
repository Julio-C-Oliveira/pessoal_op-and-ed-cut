import logging, utils

logger = utils.setup_logger(
    name=f"Batch Cut",
    log_file=f"cut.log",
    level=logging.DEBUG
)

logger.info("Hello World")
