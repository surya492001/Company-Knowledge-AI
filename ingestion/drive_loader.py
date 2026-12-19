
import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


# ======================================
# CONFIGURATION
# ======================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CREDENTIALS_FILE = PROJECT_ROOT / "credentials" / "client_secret.json"
TOKEN_FILE = PROJECT_ROOT / "credentials" / "token.json"

DOWNLOAD_DIR = PROJECT_ROOT / "data" / "downloads"

SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly"
]


# ======================================
# GOOGLE AUTHENTICATION
# ======================================

def authenticate_google_drive():

    creds = None

    if TOKEN_FILE.exists():

        creds = Credentials.from_authorized_user_file(
            str(TOKEN_FILE),
            SCOPES
        )

    if creds and creds.expired and creds.refresh_token:

        try:
            creds.refresh(Request())
        except RefreshError:
            # Token expired or revoked: fall through to a fresh sign-in.
            creds = None

    if not creds or not creds.valid:

        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE),
            SCOPES
        )

        creds = flow.run_local_server(
            port=0,
            access_type="offline",
            prompt="consent"
        )

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    print("Google authentication successful!")

    return creds


# ======================================
# CONNECT TO GOOGLE DRIVE
# ======================================

def connect_drive():

    credentials = authenticate_google_drive()

    drive = build(
        "drive",
        "v3",
        credentials=credentials
    )

    print("Connected to Google Drive!")

    return drive


# ======================================
# LIST FILES
# ======================================

def get_drive_files(drive, folder_id):

    all_files = []

    page_token = None

    while True:

        response = drive.files().list(

            q=f"'{folder_id}' in parents and trashed=false",

            spaces="drive",

            fields=(
                "nextPageToken,"
                "files(id,name,mimeType,size,modifiedTime)"
            ),

            pageSize=100,

            pageToken=page_token

        ).execute()

        all_files.extend(
            response.get("files", [])
        )

        page_token = response.get("nextPageToken")

        if not page_token:
            break

    return all_files


# ======================================
# DOWNLOAD ONE FILE
# ======================================

def download_file(drive, file_info):

    DOWNLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    file_id = file_info["id"]

    file_name = Path(file_info["name"]).name

    file_path = DOWNLOAD_DIR / f"{file_id}_{file_name}"

    # Write to a temporary name so a failed download keeps the old copy.
    part_path = file_path.with_name(file_path.name + ".part")

    request = drive.files().get_media(
        fileId=file_id,
        supportsAllDrives=True
    )

    with open(part_path, "wb") as file:

        downloader = MediaIoBaseDownload(
            file,
            request
        )

        done = False

        while not done:

            status, done = downloader.next_chunk()

            if status:

                print(
                    f"Downloading {file_name}: "
                    f"{int(status.progress() * 100)}%"
                )

    part_path.replace(file_path)

    print(f"Downloaded successfully: {file_name}")

    return file_path


# ======================================
# DOWNLOAD ALL FILES
# ======================================

def download_drive_files(drive, folder_id):

    files = get_drive_files(
        drive,
        folder_id
    )

    if not files:
        raise RuntimeError(
            "Google Drive returned no files, so nothing was changed. "
            "Check the folder and its sharing settings."
        )

    downloaded_files = []

    failed_files = []

    print("\nFiles found:", len(files))

    for file_info in files:

        try:

            file_path = download_file(
                drive,
                file_info
            )

            downloaded_files.append({

                "file_info": file_info,

                "file_path": str(file_path)

            })

        except Exception as error:

            print(
                f"Download failed: {file_info['name']}: {error}"
            )

            failed_files.append({
                "file_info": file_info,
                "reason": f"Download failed: {error}"
            })

    print("\nTotal downloaded:", len(downloaded_files))

    return downloaded_files, failed_files


# ======================================
# MAIN
# ======================================

if __name__ == "__main__":

    FOLDER_ID = "1fRYuWaHQ7J8kn49zKR_dQjnhpj3uahXw"

    drive = connect_drive()

    downloaded, _ = download_drive_files(
        drive,
        FOLDER_ID
    )

    print("\nDownload completed!")

    for item in downloaded:

        print(item["file_path"])
