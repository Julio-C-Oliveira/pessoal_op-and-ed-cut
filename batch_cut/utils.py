# Funções relacionadas ao log.
import logging
import colorlog

from pathlib import Path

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

def get_base_files(file_extesion):
    base_files_folder_path = Path("./base_files")
    logger.debug(f"Camiho base: {base_files_folder_path}")

    files = [
        file for file in base_files_folder_path.glob("*") if file.suffix.lower() in file_extesion
    ]

    logger.debug(f"Arquivos encontrados:")
    for file in files:
        logger.debug(file.name)

    return files



# Funções relacionadas à extração dos nomes dos animes e dos episódios.
import re

def split_anime_name_season_and_episode(file_name):
    pattern = r"(?P<name>.+?)\s*-\s*S(?P<season>\d+)E(?P<episode>\d+)"
    match = re.search(pattern, file_name)

    if match:
        data = match.groupdict()
        name = data["name"]
        season = int(data["season"])
        episode = int(data["episode"])

        logger.debug(f"Nome: {name}. Temporada: {season}. Episódio: {episode}.")

        return {
                "name": name,
                "season": season,
                "episode": episode,
            }

    return None



# Funções relacionadas à pegar os timestamps
import requests
from jikanpy import Jikan, APIException, JikanException
import time

def get_mal_id_jikan(anime_name: str, jikan: Jikan) -> int | None:
    try:
        response = jikan.search(
            "anime", 
            query=anime_name, 
            parameters={"limit": 5, "type": "tv"}
        )
        data = response.get("data", [])

        if not data:
            logger.warning(f"[Jikan] Nenhum anime encontrado para: {anime_name}")
            return None

        result = data[0]
        logger.debug(f"[Jikan] Encontrado: {result['title']} (MAL ID: {result['mal_id']})")
        return result["mal_id"]

    except (APIException, JikanException) as e:
        logger.error(f"[Jikan] Erro na API para '{anime_name}': {e}")
        return None
    except Exception as e:
        logger.error(f"[Jikan] Erro inesperado na busca de '{anime_name}': {e}")
        return None


def get_mal_id_kitsu(anime_name: str) -> int | None:
    url = f"https://kitsu.io/api/edge/anime?filter[text]={anime_name}&page[limit]=1"
    
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        data = res.json().get("data", [])
        
        if not data:
            logger.warning(f"[Kitsu] Nenhum anime encontrado para: {anime_name}")
            return None
            
        kitsu_id = data[0]["id"]
        canonical_title = data[0]["attributes"]["canonicalTitle"]
        
        # Mapeamento para buscar o MAL ID no Kitsu
        mappings_url = f"https://kitsu.io/api/edge/anime/{kitsu_id}/mappings"
        mappings_res = requests.get(mappings_url, timeout=10)
        mappings_res.raise_for_status()
        
        for item in mappings_res.json().get("data", []):
            if item["attributes"]["externalSite"] == "myanimelist/anime":
                mal_id = int(item["attributes"]["externalId"])
                logger.debug(f"[Kitsu] Encontrado: {canonical_title} (MAL ID: {mal_id})")
                return mal_id
                
        logger.warning(f"[Kitsu] Encontrado ({canonical_title}), mas sem mapeamento para o MAL.")
        return None

    except Exception as e:
        logger.error(f"[Kitsu] Erro na busca para '{anime_name}': {e}")
        return None


def get_mal_id_anilist(anime_name: str) -> int | None:
    url = "https://graphql.anilist.co"
    
    query = """
    query ($search: String) {
      Page(page: 1, perPage: 1) {
        media(search: $search, type: ANIME, sort: SEARCH_MATCH) {
          idMal
          title {
            romaji
            english
          }
        }
      }
    }
    """

    try:
        response = requests.post(
            url, 
            json={"query": query, "variables": {"search": anime_name}}, 
            timeout=10
        )
        response.raise_for_status()
        
        media_list = response.json().get("data", {}).get("Page", {}).get("media", [])
        
        if not media_list:
            logger.warning(f"[AniList] Nenhum resultado para: {anime_name}")
            return None

        anime = media_list[0]
        mal_id = anime.get("idMal")
        
        if mal_id:
            logger.debug(f"[AniList] Encontrado: {anime['title']['romaji']} (MAL ID: {mal_id})")
            return mal_id

        return None

    except Exception as e:
        logger.error(f"[AniList] Erro na busca para '{anime_name}': {e}")
        return None


def get_sequel_via_jikan(current_mal_id: int, jikan: Jikan) -> int | None:
    """Busca o MAL ID da próxima temporada via Jikan."""
    try:
        relations_data = jikan.anime(current_mal_id, extension="relations")
        relations = relations_data.get("data", [])

        for relation in relations:
            if relation.get("relation") == "Sequel":
                for entry in relation.get("entry", []):
                    if entry.get("type") == "anime":
                        return entry.get("mal_id")
        return None
    except (APIException, JikanException) as e:
        logger.error(f"[Jikan Relations] Erro para MAL ID {current_mal_id}: {e}")
        return None
    except Exception as e:
        logger.error(f"[Jikan Relations] Erro inesperado: {e}")
        return None


def get_sequel_via_anilist(current_mal_id: int) -> int | None:
    """Busca o MAL ID da próxima temporada via AniList GraphQL."""
    url = "https://graphql.anilist.co"
    query = """
    query ($idMal: Int) {
      Media (idMal: $idMal, type: ANIME) {
        relations {
          edges {
            relationType
            node {
              idMal
              type
              title {
                romaji
              }
            }
          }
        }
      }
    }
    """
    try:
        response = requests.post(
            url, 
            json={"query": query, "variables": {"idMal": current_mal_id}}, 
            timeout=10
        )
        response.raise_for_status()
        
        media = response.json().get("data", {}).get("Media")
        if not media:
            return None

        edges = media.get("relations", {}).get("edges", [])
        for edge in edges:
            # Procura por relações do tipo SEQUEL que sejam animes
            if edge.get("relationType") == "SEQUEL" and edge.get("node", {}).get("type") == "ANIME":
                next_mal_id = edge.get("node", {}).get("idMal")
                if next_mal_id:
                    logger.debug(f"[AniList Relations] Encontrado Sequel: {edge['node']['title']['romaji']} (MAL ID: {next_mal_id})")
                    return next_mal_id
        return None

    except Exception as e:
        logger.error(f"[AniList Relations] Erro para MAL ID {current_mal_id}: {e}")
        return None


def get_next_sequel_mal_id(current_mal_id: int, jikan: Jikan) -> int | None:
    """Tenta obter a continuação via Jikan -> AniList."""
    # 1. Tenta via Jikan
    sequel_id = get_sequel_via_jikan(current_mal_id, jikan)
    if sequel_id:
        return sequel_id

    # 2. Fallback via AniList
    logger.info(f"Tentando fallback de relação via AniList para o MAL ID {current_mal_id}...")
    sequel_id = get_sequel_via_anilist(current_mal_id)
    if sequel_id:
        return sequel_id

    return None


def get_season_mal_id(base_mal_id: int, target_season: int, jikan: Jikan) -> int | None:
    """Navega pelas sequências utilizando a cadeia de fallbacks."""
    if target_season <= 1:
        return base_mal_id

    current_mal_id = base_mal_id
    current_season = 1

    while current_season < target_season:
        logger.debug(f"Buscando continuação a partir do MAL ID {current_mal_id} (Temporada atual: {current_season})...")
        
        sequel_id = get_next_sequel_mal_id(current_mal_id, jikan)

        if not sequel_id:
            logger.warning(
                f"[Relations] Não foi encontrada continuação (Sequel) para MAL ID {current_mal_id} "
                f"ao buscar a temporada {target_season}."
            )
            return None

        current_mal_id = sequel_id
        current_season += 1
        logger.debug(f"[Relations] Avançou para Temporada {current_season}: MAL ID {current_mal_id}")

        time.sleep(3)

    return current_mal_id

def get_my_anime_list_id(anime_name: str, season: int, jikan: Jikan) -> int | None:
    """Função Principal: tenta Jikan -> Kitsu -> AniList buscando apenas o nome base."""
    
    base_mal_id = get_mal_id_jikan(anime_name, jikan)
    
    if not base_mal_id:
        logger.info(f"Tentando fallback via Kitsu para '{anime_name}'...")
        base_mal_id = get_mal_id_kitsu(anime_name)

    if not base_mal_id:
        logger.info(f"Tentando fallback via AniList para '{anime_name}'...")
        base_mal_id = get_mal_id_anilist(anime_name)

    if not base_mal_id:
        logger.error(f"Não foi possível obter o ID base para '{anime_name}'.")
        return None

    if season <= 1:
        return base_mal_id

    logger.info(f"Buscando relação de temporada {season} a partir do ID base {base_mal_id}...")
    return get_season_mal_id(base_mal_id, season, jikan)



# Funções relacionadas à pegar timestamps 

import requests

def get_aniskip_timestamps(mal_id: int, episode: int, episode_length: float = 0) -> dict | None:
    if not mal_id:
        return None

    url = f"https://api.aniskip.com/v2/skip-times/{mal_id}/{episode}"
    
    # 'episodeLength' é OBRIGATÓRIO na API v2 do AniSkip
    params = {
        "types": ["op", "ed", "mixed-op", "mixed-ed", "recap"],
        "episodeLength": episode_length 
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 404:
            logger.warning(f"[AniSkip] Nenhum timestamp cadastrado para MAL ID {mal_id} - Ep {episode}.")
            return None

        response.raise_for_status()
        data = response.json()

        if not data.get("found"):
            return None

        timestamps = {}
        for item in data.get("results", []):
            skip_type = item.get("skipType")
            interval = item.get("interval", {})
            timestamps[skip_type] = {
                "start": interval.get("startTime"),
                "end": interval.get("endTime")
            }

        return timestamps

    except requests.exceptions.RequestException as e:
        logger.error(f"[AniSkip] Erro na requisição para MAL ID {mal_id} - Ep {episode}: {e}")
        return None