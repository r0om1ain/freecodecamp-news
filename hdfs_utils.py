import subprocess
from config import HDFS_TARGET_DIR
from utils import log_error

def hdfs_available():
    try:
        r = subprocess.run(["hdfs", "dfs", "-ls", "/"], capture_output=True, text=True, timeout=10)
        return r.returncode == 0
    except Exception:
        return False

def upload_to_hdfs(local_path):
    try:
        subprocess.run(["hdfs", "dfs", "-mkdir", "-p", HDFS_TARGET_DIR], check=True)
        subprocess.run(["hdfs", "dfs", "-put", "-f", str(local_path), HDFS_TARGET_DIR], check=True)
        print(f"Upload HDFS OK : {HDFS_TARGET_DIR}")
    except Exception as e:
        log_error("HDFS upload failed", e)
        print("HDFS indisponible : stockage local conservé.")
