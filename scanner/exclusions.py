import json
import os
def load_config(config_path:str):
    try:
        with open(config_path, "r") as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        raise FileNotFoundError


def should_skip_directory(dir_name,config):
    dir = os.path.basename(dir_name)
    return dir in config.get("excluded_directories",[])

def should_skip_file(file_name,config):
    name = os.path.basename(file_name)
    if name in config.get("excluded_files",[]):
        return True
    for ext in config.get("excluded_extensions",[]):
        if name.endswith(ext):
            return True
    return False


