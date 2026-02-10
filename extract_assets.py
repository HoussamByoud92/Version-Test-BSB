
import os
import re
import requests
from urllib.parse import urljoin, urlparse

BASE_URL = "https://azim.hostlin.com/Metrobank/"
LOCAL_DIR = r"C:\Users\byoud\.gemini\antigravity\scratch\metrobank_clone"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

def download_file(url, local_path):
    try:
        if os.path.exists(local_path):
             return # Skip if exists
             
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        
        print(f"Downloading: {url}")
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        
        with open(local_path, "wb") as f:
            f.write(response.content)
        print(f"Saved to: {local_path}")
    except Exception as e:
        print(f"Failed to download {url}: {e}")

def get_assets_from_css(css_content):
    # Matches url("...") or url('...') or url(...)
    url_pattern = r'url\(["\']?(.*?)["\']?\)'
    assets = set()
    for match in re.findall(url_pattern, css_content):
        # Clean up
        path = match.strip()
        if path.startswith("data:") or path.startswith("http") or path.startswith("//"):
            continue
        # Remove queries/hashes
        clean_path = path.split("?")[0].split("#")[0]
        assets.add(clean_path)
    return assets

def extract_assets():
    # 1. Parse index.html again for everything
    index_path = os.path.join(LOCAL_DIR, "index.html")
    if not os.path.exists(index_path):
        print("index.html not found!")
        return

    with open(index_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    # Regex patterns for HTML
    # catch href="...", src="...", url(...)
    patterns = [
        r'href=["\'](.*?)["\']',
        r'src=["\'](.*?)["\']',
        r'url\(["\']?(.*?)["\']?\)'
    ]

    assets_to_download = set()

    for pattern in patterns:
        for match in re.findall(pattern, html_content):
            if not match: continue
            # Basic validation: likely an asset if it has an extension and isn't external
            if match.startswith("data:") or match.startswith("http") or match.startswith("//") or match.startswith("#") or match.startswith("javascript:") or match.startswith("mailto:"):
                continue
            
            # Remove query strings
            clean_match = match.split("?")[0].split("#")[0]
            
            # Filter common extensions
            if clean_match.endswith(('.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', '.woff', '.woff2', '.ttf', '.eot')):
                assets_to_download.add(clean_match)

    print(f"Found {len(assets_to_download)} potential assets in index.html")

    css_files = []

    for asset_rel_path in assets_to_download:
        full_url = urljoin(BASE_URL, asset_rel_path)
        local_path = os.path.join(LOCAL_DIR, asset_rel_path.replace("/", os.sep))
        
        download_file(full_url, local_path)
        
        if asset_rel_path.endswith(".css"):
             css_files.append((local_path, full_url))
             
    # 2. Parse CSS files
    print("Parsing CSS files...")
    for local_css_path, css_full_url in css_files:
        try:
            if not os.path.exists(local_css_path): continue
            
            with open(local_css_path, "r", encoding="utf-8", errors='ignore') as f:
                css_content = f.read()
            
            css_assets = get_assets_from_css(css_content)
            for asset in css_assets:
                # Resolve relative path from CSS file location
                # css_full_url is .../assets/css/style.css
                # asset is ../images/bg.jpg
                
                absolute_asset_url = urljoin(css_full_url, asset)
                
                # Verify it belongs to BASE_URL to avoid downloading external fonts/images if not desired (or we can download them too)
                # But user asked for clone so we download everything we can.
                
                if absolute_asset_url.startswith(BASE_URL):
                     rel_from_base = absolute_asset_url[len(BASE_URL):]
                     if rel_from_base.startswith("/"): rel_from_base = rel_from_base[1:]
                     local_asset_path = os.path.join(LOCAL_DIR, rel_from_base.replace("/", os.sep))
                     download_file(absolute_asset_url, local_asset_path)
        except Exception as e:
            print(f"Error parsing {local_css_path}: {e}")

if __name__ == "__main__":
    extract_assets()
