import hashlib
import os


chunk_size = 65536


def hash_file(file):
    hasher = hashlib.sha256()
    with open(file,"rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()

def get_file_record(file):
    if not os.path.isfile(file) or os.path.islink(file):
        return None
    try:
        stat = os.stat(file)
        hash_value = hash_file(file)
    except (FileNotFoundError,PermissionError,OSError):
        print(f"{file}: Unable to access")
        return None
    
    
    return {
            "hash":hash_value,
            "size_bytes": stat.st_size,
            "last_modified":stat.st_mtime,
            "permissions":oct(stat.st_mode & 0o777)
            }


