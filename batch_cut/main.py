import logging
from batch_cut import utils

logger = utils.setup_logger(
    name=f"Batch Cut",
    log_file=f"cut.log",
    level=logging.DEBUG
)

logger.info("Hello World")

# Pegar os Arquivos Base
utils.get_base_files()


# Extrair os Nomes e Episódios

# Pegar os Timestamps

# Cortar