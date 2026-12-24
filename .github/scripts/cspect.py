"""Finds the latest public CSpect version on itch.io and downloads its Plugin.dll.

Usage:
    cspect.py version
        Prints the latest public version, e.g. "4.5.1.0". Reads only the public web page.
    cspect.py download <version> <directory>
        Extracts Plugin.dll of that version into the directory. Uses the itch.io API.
        Requires an API key in the environment variable ITCHIO_API_KEY.
"""
import html
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile

PAGE_URL = "https://mdf200.itch.io/cspect"
API_URL = "https://api.itch.io"
USER_AGENT = "dezogplugin-build"

# Only the public versions, e.g. "CSpect4_5_1_0.zip".
# Not matched on purpose: e.g. "CSpect4_6_0_0_Patreons.zip".
PUBLIC_ZIP = re.compile(r"CSpect(\d+(?:_\d+)+)\.zip")


def parse_version(filename):
    """Returns e.g. (4, 5, 1, 0) or None if it is not a public CSpect zip file."""
    match = PUBLIC_ZIP.fullmatch(filename)
    return tuple(int(x) for x in match.group(1).split("_")) if match else None


def latest_version(page):
    """Returns the highest public version that is listed on the web page."""
    names = re.findall(r'class="name" title="([^"]+)"', page)
    versions = [v for v in (parse_version(html.unescape(n)) for n in names) if v]
    if not versions:
        sys.exit(f"No public CSpect version found on {PAGE_URL}. Has the page layout changed?")
    return ".".join(str(x) for x in max(versions))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The API redirects to a storage server that must not get the API key."""

    def redirect_request(self, *args, **kwargs):
        return None


def api_request(path):
    key = os.environ.get("ITCHIO_API_KEY")
    if not key:
        sys.exit("The secret ITCHIO_API_KEY is not set. See section 'GitHub Action' in Readme.md.")
    return urllib.request.Request(API_URL + path, headers={
        "Authorization": key,
        "Accept": "application/vnd.itch.v2",
        "User-Agent": USER_AGENT,
    })


def open_url(request):
    return urllib.request.urlopen(request, timeout=60)


def download(version, directory):
    # Get the game ID from the page
    page = read_page()
    match = re.search(r'content="games/(\d+)" name="itch:path"', page)
    if not match:
        sys.exit(f"No game ID found on {PAGE_URL}. Has the page layout changed?")

    # Find the file
    with open_url(api_request(f"/games/{match.group(1)}/uploads")) as response:
        uploads = json.load(response)["uploads"] or []
    wanted = tuple(int(x) for x in version.split("."))
    upload_id = next((u["id"] for u in uploads if parse_version(u["filename"]) == wanted), None)
    if upload_id is None:
        sys.exit(f"CSpect {version} is not offered by the itch.io API.")

    # Download it
    try:
        response = urllib.request.build_opener(NoRedirect).open(
            api_request(f"/uploads/{upload_id}/download"), timeout=60)
    except urllib.error.HTTPError as error:
        if error.code not in (301, 302, 303, 307, 308):
            raise
        response = open_url(urllib.request.Request(
            error.headers["Location"], headers={"User-Agent": USER_AGENT}))
    with response:
        data = response.read()
    extract(data, directory)


def extract(data, directory):
    """Extracts only the Plugin.dll."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        name = next((n for n in archive.namelist() if n.split("/")[-1] == "Plugin.dll"), None)
        if name is None:
            sys.exit("The CSpect zip file does not contain a Plugin.dll.")
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, "Plugin.dll"), "wb") as file:
            file.write(archive.read(name))


def read_page():
    with open_url(urllib.request.Request(PAGE_URL, headers={"User-Agent": USER_AGENT})) as response:
        return response.read().decode("utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["version"]:
        print(latest_version(read_page()))
    elif len(sys.argv) == 4 and sys.argv[1] == "download":
        download(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
