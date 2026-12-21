import os 
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent

def _find_assets_dir():
    candidates = [Path.cwd() / "assets", PROJECT_ROOT / "assets"]
    for candidate in candidates:
        if (candidate / "data").is_dir():
            return candidate
    return PROJECT_ROOT / "assets"

ASSETS_DIR = _find_assets_dir()
DATA_DIR = ASSETS_DIR / "data"
FONTS_DIR = ASSETS_DIR / "fonts"

def get_deepseek_api_key():
    return os.environ.get('DEEPSEEK_API_KEY',"")

def get_deepseek_base_url():
    return os.environ.get('DEEPSEEK_BASE_URL',"")

def get_deepseek_model():
    return os.environ.get('DEEPSEEK_MODEL',"")

def get_deepseek_timeout():
    return 120.0

def load_env_file(path=None):
    path = path or PROJECT_ROOT/'.env'
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return
    for rowlne in text.splitlines():
        line = rowlne.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key:
            os.environ.setdefault(key,value)
            
    

