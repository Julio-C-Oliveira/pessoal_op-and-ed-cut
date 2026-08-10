import logging
from batch_cut import utils

from jikanpy import Jikan

logger = utils.setup_logger(
    name=f"Batch Cut",
    log_file=f"cut.log",
    level=logging.DEBUG
)

def run():
    file_extesion = [".mkv", ".mp4"]

    # Pegar os Arquivos Base
    logger.info(f"Buscando arquivos com as extensões: {file_extesion}")

    files = utils.get_base_files(
        file_extesion
    )
    if not files:
        logger.warning(f"Nenhum arquivo com as extensões {file_extesion} foi encontrado.")
        return


    # Extrair os dados
    logger.info("Extraindo o nome, episódio e temporada")
    animes_dict = {
        info["name"]: {"season": info["season"], "episode": info["episode"]}
        for file in files
        if (info := utils.split_anime_name_season_and_episode(file.name))
        is not None
    }

    logger.info("Buscando os IDs do My Anime List")

    jikan = Jikan()
    for anime_name, details in animes_dict.items():
        mal_id = utils.get_my_anime_list_id(anime_name, details["season"], jikan)
        details["mal_id"] = mal_id


    # Pegar os Timestamps
    logger.info("Buscando os TimeSkips no AniSkip")
    for anime_name, details in animes_dict.items():
        if details["mal_id"]:
            details["timestamps"] = utils.get_aniskip_timestamps(
                details["mal_id"], 
                details["episode"]
            )
        else:
            details["timestamps"] = None
    


    # Cortar

if __name__ == "__main__":
    run()