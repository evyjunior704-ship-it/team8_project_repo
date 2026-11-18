import sqlite3

def init_db(db_path):
    connection = sqlite3.connect(db_path)

    cursor = connection.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS baseline (
    file_path TEXT PRIMARY KEY,
    sha256_hash TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    permissions TEXT NOT NULL,
    last_modified REAL NOT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );""")
    connection.commit()
    connection.close()

def save_baseline_to_db(record_dict,db_path):
    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()
    query = """INSERT OR REPLACE INTO baseline 
                (file_path, sha256_hash, size_bytes, permissions, last_modified) 
                VALUES(?,?,?,?,?)"""
    for file_path,data in record_dict.items():
        cursor.execute(query,(
            file_path,
            data["hash"],
            data["size_bytes"],
            data["permissions"],
            data["last_modified"]
        ))    
    
    connection.commit()
    connection.close()

def load_baseline_from_db(db_path):
    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()
    rows = cursor.execute("SELECT file_path,sha256_hash,size_bytes,permissions,last_modified FROM baseline")
    
    baseline = {}
    for row in rows:
        file_path = row[0]
        baseline[file_path] = {
            "hash": row[1],
            "size_bytes":row[2],
            "permissions": row[3],
            "last_modified": row[4]
        }

    connection.close()
    return baseline 

def save_alert(db_path, timestamp, risk, event, filepath):
    connection = sqlite3.connect(db_path)
    cursor = connection.cursor()
    
    cursor.execute("""CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY AUTOINCREMENT, 
             timestamp TEXT, risk TEXT, event TEXT, filepath TEXT) """)
    
    cursor.execute("""INSERT INTO alerts (timestamp, risk, event, filepath) VALUES (?, ?, ?, ?) """, (timestamp, risk, event, filepath))
    
    connection.commit()
    connection.close()
