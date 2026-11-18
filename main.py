import os
import sys 
import time 
import argparse
from datetime import datetime
import json
from pathlib import Path

BASEDIR = Path(__file__).resolve().parent

CONFIG_PATH = BASEDIR /"scanner"/"exclude_config.json"
DEFAUL_DB_PATH = BASEDIR/"fim.db"


from scanner.exclusions import load_config
from scanner.scanner import scan_directories
from scanner.db import init_db, save_baseline_to_db, load_baseline_from_db, save_alert
from Compare import compare_scans, format_changes

def initialize_baseline(config,db_path: str):
    print(f"Initializing database at: {db_path}")

    init_db(db_path)

    print(f"[*] Performing intial scan to establish baseline...")
    baseline_records = scan_directories(config)

    save_baseline_to_db(baseline_records,db_path)

    print(f"Done. Baseline establishe with {len(baseline_records)} file records.")
    return baseline_records

def run_realtime_monitor(config, db_path: str, interval:int = 5):

    init_db(db_path)

    baseline = load_baseline_from_db(db_path)
    if not baseline:
        print("No Existing baseline found in DB. Creating one now...")
        baseline = initialize_baseline(config,db_path)
    
    print("[*] Starting realtime monitoring loop with initialized baseline (Press CTRL+C to exit)")

    try:
        while True:
            time.sleep(interval)
            current_scan = scan_directories(config)
            changes = compare_scans(baseline,current_scan)
            if changes:
                timestamp = datetime.now().strftime("%Y-%m-%d %H-%M:%S")
                print(f"\n[ALERT - {timestamp} Integrity Violation Detected!]")
                
                for change in changes:
                   risk = "MODERATE"
                   event = change["kind"]
                   filepath = change["path"]
                   
                   if event == "DELETED":
                       risk = "HIGH"
                   elif event == "MODIFIED":
                       risk = "HIGH"
                   elif event == "ADDED":
                       risk = "LOW"
                   
                   
                   print("\n========== SECURITY ALERT ==========")
                   print(f"Timestamp: {timestamp}")
                   print(f"Risk Level: {risk}")
                   print(f"EVENT: {event}")
                   print(f"File: {filepath}")
                   
                   save_alert(db_path, timestamp, risk, event, filepath)
                   
                   print("=================================")
                
                
    except KeyboardInterrupt: 
        print("\n[*] Monitoring stopped.")

def main(): 
    parser = argparse.ArgumentParser(description="Team 8 - File Integrity Monitoring System")
    parser.add_argument("--init-baseline",action="store_true",help="Force (re)scan and overwrite baseline in database")

    parser.add_argument("--interval",type=int,default=5,help="Scanning interval in seconds(default: 5)")
    parser.add_argument("--db",type=str, default=str(DEFAUL_DB_PATH),help=f"Path to SQLite database (default: {DEFAUL_DB_PATH})")

    args = parser.parse_args()

    if not CONFIG_PATH.exists():
        print(f"[ERROR] - Config file not found at: {CONFIG_PATH}")
        sys.exit(1)

    config = load_config(str(CONFIG_PATH))
    if args.init_baseline:
        initialize_baseline(config,args.db)
    else:
        run_realtime_monitor(config,args.db,interval=args.interval)





if __name__ == "__main__":
    main()
