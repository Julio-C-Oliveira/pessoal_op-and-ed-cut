import logging
import colorlog

from pathlib import Path

# Funções relacionadas ao log.

logger = logging.getLogger("Batch Cut")

def setup_logger(name, log_file, level=logging.INFO):
    """Cria logger colorido que também grava em arquivo."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # --- FORMATADOR COLORIDO PARA O CONSOLE ---
    color_formatter = colorlog.ColoredFormatter(
        "%(asctime_log_color)s%(asctime)s%(reset)s "
        "[%(log_color)s%(levelname)s%(reset)s] "
        "[%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        log_colors={
            "DEBUG": "cyan",
            "INFO": "green",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "bold_red",
        },
        secondary_log_colors={
            "asctime": {
                "DEBUG": "bold_purple",
                "INFO": "bold_purple",
                "WARNING": "bold_purple",
                "ERROR": "bold_purple",
                "CRITICAL": "bold_purple",
            }
        },
        style="%",
    )

    console_handler = colorlog.StreamHandler()
    console_handler.setFormatter(color_formatter)

    # --- FORMATADOR PADRÃO PARA O ARQUIVO ---
    log_file_path = Path(".").resolve()
    log_file_path = log_file_path  / log_file
    file_handler = logging.FileHandler(log_file_path)
    file_formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
    )
    file_handler.setFormatter(file_formatter)

    # --- ADICIONA OS HANDLERS AO LOGGER ---
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger



# Funções relacionadas à pegar os arquivos base.

def get_base_files():
    base_files_folder_path = Path("./base_files")
    logger.debug(f"Camiho base: {base_files_folder_path}")

    file_extesion = [".mkv", ".mp4"]
    logger.debug(f"Buscando arquivos com as extensões: {file_extesion}")

    files = [
        file for file in base_files_folder_path.glob("*") if file.suffix.lower() in file_extesion
    ]

    logger.debug(f"Arquivos encontrados:")
    for file in files:
        logger.debug(file.name)

    return files