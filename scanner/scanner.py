import os
import json

from exclusions import load_config, should_skip_directory, should_skip_file
from hasher import get_file_record
from db import init_db, save_baseline_to_db


#Scans directories and subdirectories and records a file's information in JSON format
def scan_directories(config):
    results ={}

    for target in config.get("target_directories",[]):
        for root,dirnames,filenames in os.walk(target,topdown = True):
            dirnames[:] = [d for d in dirnames if not should_skip_directory(d,config)]

            for file in filenames:
                if should_skip_file(file,config):
                    continue

                filepath = os.path.abspath(os.path.join(root,file))
                record = get_file_record(filepath)

                if record is not None:
                    results[filepath] = record

    return results

#Saves results of file to an outputJSON file named of your choice
def save_results(results,output_file):
    with open(output_file,"w") as f:
        json.dump(results,f,indent=4)


if __name__ == "__main__":
    db_file = "baseline.db"
    init_db(db_file)
    
    config = load_config("exclude_config.json")
    results = scan_directories(config)

    save_baseline_to_db(results,db_file)


