from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from ai_friend.config import get_settings


class GoogleWorkspaceConnector:
    """Read-only Google Workspace connector for the local personal app."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def status(self) -> Dict[str, Any]:
        deps = self._dependency_status()
        return {
            "oauth_client_file": str(self.settings.google_oauth_client_file),
            "oauth_client_exists": self.settings.google_oauth_client_file.exists(),
            "token_file": str(self.settings.google_token_file),
            "token_exists": self.settings.google_token_file.exists(),
            "scopes": self.settings.google_scopes,
            "dependencies": deps,
            "ready": (
                self.settings.google_oauth_client_file.exists()
                and self.settings.google_token_file.exists()
                and all(deps.values())
            ),
        }

    def authorize(self) -> str:
        """Run the browser OAuth flow and save token.json."""

        if not self.settings.google_oauth_client_file.exists():
            return (
                "Google OAuth client file is missing: "
                f"{self.settings.google_oauth_client_file}"
            )
        missing = [name for name, ok in self._dependency_status().items() if not ok]
        if missing:
            return (
                "Google Python packages are not installed yet: "
                f"{', '.join(missing)}. Install project dependencies, then retry."
            )

        creds = self._credentials(interactive=True)
        if creds is None:
            return "Google authorization did not return credentials."
        return (
            "Google authorization complete. Token saved to "
            f"{self.settings.google_token_file}."
        )

    def list_calendars(self) -> str:
        service = self._calendar_service()
        if isinstance(service, str):
            return service
        result = service.calendarList().list(maxResults=50).execute()
        calendars = [
            {
                "id": item.get("id"),
                "summary": item.get("summary"),
                "primary": item.get("primary", False),
                "access_role": item.get("accessRole"),
            }
            for item in result.get("items", [])
        ]
        return json.dumps(calendars, indent=2)

    def list_events(
        self,
        *,
        calendar_id: str = "primary",
        days_ahead: int = 14,
        max_results: int = 20,
    ) -> str:
        service = self._calendar_service()
        if isinstance(service, str):
            return service
        now = datetime.now(timezone.utc)
        time_max = now + timedelta(days=max(1, min(days_ahead, 90)))
        result = (
            service.events()
            .list(
                calendarId=calendar_id or "primary",
                timeMin=now.isoformat(),
                timeMax=time_max.isoformat(),
                maxResults=max(1, min(max_results, 50)),
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = []
        for item in result.get("items", []):
            events.append(
                {
                    "id": item.get("id"),
                    "summary": item.get("summary"),
                    "start": item.get("start", {}),
                    "end": item.get("end", {}),
                    "location": item.get("location", ""),
                    "status": item.get("status", ""),
                    "html_link": item.get("htmlLink", ""),
                }
            )
        return json.dumps(events, indent=2)

    def search_drive(self, *, query: str, max_results: int = 10) -> str:
        service = self._drive_service()
        if isinstance(service, str):
            return service
        clean = query.strip()
        if not clean:
            return "Missing required query."
        escaped = clean.replace("\\", "\\\\").replace("'", "\\'")
        q = (
            "trashed = false and "
            f"(name contains '{escaped}' or fullText contains '{escaped}')"
        )
        result = (
            service.files()
            .list(
                q=q,
                pageSize=max(1, min(max_results, 25)),
                fields="files(id,name,mimeType,modifiedTime,webViewLink,size)",
                orderBy="modifiedTime desc",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            )
            .execute()
        )
        files = result.get("files", [])
        return "No Drive files found." if not files else json.dumps(files, indent=2)

    def read_drive_file(self, *, file_id: str, max_chars: int = 12000) -> str:
        service = self._drive_service()
        if isinstance(service, str):
            return service
        clean_id = file_id.strip()
        if not clean_id:
            return "Missing required file_id."

        metadata = (
            service.files()
            .get(fileId=clean_id, fields="id,name,mimeType,webViewLink")
            .execute()
        )
        mime_type = metadata.get("mimeType", "")
        if mime_type.startswith("application/vnd.google-apps."):
            content = (
                service.files()
                .export(fileId=clean_id, mimeType="text/plain")
                .execute()
            )
        else:
            content = service.files().get_media(fileId=clean_id).execute()
        if isinstance(content, bytes):
            text = content.decode("utf-8", errors="replace")
        else:
            text = str(content)
        payload = {
            "metadata": metadata,
            "text": text[: max(1000, min(max_chars, 50000))],
        }
        return json.dumps(payload, indent=2)

    def _calendar_service(self) -> Any:
        creds = self._credentials(interactive=False)
        if creds is None:
            return self._not_authorized_message()
        from googleapiclient.discovery import build

        return build("calendar", "v3", credentials=creds)

    def _drive_service(self) -> Any:
        creds = self._credentials(interactive=False)
        if creds is None:
            return self._not_authorized_message()
        from googleapiclient.discovery import build

        return build("drive", "v3", credentials=creds)

    def _credentials(self, *, interactive: bool) -> Optional[Any]:
        missing = [name for name, ok in self._dependency_status().items() if not ok]
        if missing:
            return None

        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow

        token_path = self.settings.google_token_file
        creds = None
        if token_path.exists():
            creds = Credentials.from_authorized_user_file(
                str(token_path),
                self.settings.google_scopes,
            )
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            self._write_token(creds)
        if creds and creds.valid:
            return creds
        if not interactive:
            return None
        flow = InstalledAppFlow.from_client_secrets_file(
            str(self.settings.google_oauth_client_file),
            self.settings.google_scopes,
        )
        creds = flow.run_local_server(port=0)
        self._write_token(creds)
        return creds

    def _write_token(self, creds: Any) -> None:
        token_path = self.settings.google_token_file
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")
        token_path.chmod(0o600)

    def _dependency_status(self) -> Dict[str, bool]:
        return {
            "googleapiclient": self._can_import("googleapiclient.discovery"),
            "google_auth": self._can_import("google.oauth2.credentials"),
            "google_auth_oauthlib": self._can_import("google_auth_oauthlib.flow"),
        }

    @staticmethod
    def _can_import(module_name: str) -> bool:
        try:
            __import__(module_name)
        except Exception:
            return False
        return True

    def _not_authorized_message(self) -> str:
        status = self.status()
        if not status["oauth_client_exists"]:
            return (
                "Google OAuth client file is missing: "
                f"{self.settings.google_oauth_client_file}"
            )
        if not all(status["dependencies"].values()):
            missing = [
                name for name, ok in status["dependencies"].items() if not ok
            ]
            return "Google Python packages are missing: " + ", ".join(missing)
        return (
            "Google is not authorized yet. Use the Streamlit Tools tab button "
            "to create token.json first."
        )
