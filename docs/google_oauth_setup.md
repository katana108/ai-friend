# Google Calendar and Drive OAuth Setup

Date: 2026-06-19

Purpose: connect the local AI Friend app to `amikeda17@gmail.com` with read-only Google Calendar and Google Drive access.

Do not paste secrets into this document. Put downloaded credential files only in the private data folder:

```text
/Users/amikeda/ai-friend-data/anna/google/
```

## Current Local Paths

Code repo:

```text
/Users/amikeda/ai-friend
```

Private user data:

```text
/Users/amikeda/ai-friend-data/anna
```

Google private credential folder:

```text
/Users/amikeda/ai-friend-data/anna/google
```

Expected downloaded OAuth file path:

```text
/Users/amikeda/ai-friend-data/anna/google/oauth_client.json
```

Expected token path after authorization:

```text
/Users/amikeda/ai-friend-data/anna/google/token.json
```

## Current Status

As of 2026-06-19:

- OAuth desktop client file exists at:

  ```text
  /Users/amikeda/ai-friend-data/anna/google/oauth_client.json
  ```

- Google Python packages are installed in the current Streamlit virtualenv.
- The Streamlit Tools tab has a `Google Workspace` section with an
  `Authorize Google in browser` button.
- Authorization is not complete until this file exists:

  ```text
  /Users/amikeda/ai-friend-data/anna/google/token.json
  ```

The app never needs the client secret pasted into chat. It reads the local JSON
file directly.

## Info Worksheet

Use this section to track non-secret setup facts.

```text
Google account:
amikeda17@gmail.com

Google Cloud project name:

Google Cloud project ID:

Calendar API enabled:
yes / no

Drive API enabled:
yes / no

OAuth consent configured:
yes / no

Test user added:
amikeda17@gmail.com

OAuth client type:
Desktop app

OAuth client display name:
AI Friend Local

Downloaded OAuth JSON filename:

Moved/renamed to:
/Users/amikeda/ai-friend-data/anna/google/oauth_client.json

Authorization completed:
yes / no

Token created:
/Users/amikeda/ai-friend-data/anna/google/token.json
```

## What You Need In Google Cloud

You do not need to create a Google Cloud "folder" for this local project.

You need:

1. One Google Cloud project.
2. Google Calendar API enabled.
3. Google Drive API enabled.
4. OAuth consent configured.
5. One OAuth Client ID with application type `Desktop app`.
6. The downloaded JSON file saved locally as `oauth_client.json`.

Google's current docs say OAuth client IDs are used when an app accesses user data with user consent. They also list `Desktop app` as an OAuth client type.

Official docs:

- Create credentials: https://developers.google.com/workspace/guides/create-credentials
- Calendar Python quickstart: https://developers.google.com/calendar/api/quickstart/python
- Drive Python quickstart: https://developers.google.com/drive/api/quickstart/python

## Detailed Google Cloud Steps

### 1. Select Or Create Project

1. Open Google Cloud Console:

   ```text
   https://console.cloud.google.com/
   ```

2. In the top project selector, choose an existing project or create a new one.

Recommended project name:

```text
AI Friend Local
```

If Google asks for an organization/folder and you do not have one, skip it or use "No organization" if available. A folder is not required for this local app.

### 2. Enable Calendar API

1. Go to:

   ```text
   APIs & Services -> Library
   ```

2. Search:

   ```text
   Google Calendar API
   ```

3. Open it.
4. Click `Enable`.

### 3. Enable Drive API

1. Go back to:

   ```text
   APIs & Services -> Library
   ```

2. Search:

   ```text
   Google Drive API
   ```

3. Open it.
4. Click `Enable`.

### 4. Configure OAuth Consent

Google may call this section `OAuth consent screen`, `Google Auth Platform`, or `Branding`, depending on UI version.

Look for one of:

```text
APIs & Services -> OAuth consent screen
Google Auth Platform -> Branding
```

Use these values:

```text
App name:
AI Friend Local

User support email:
amikeda17@gmail.com

Developer contact email:
amikeda17@gmail.com
```

Publishing status can stay as testing.

If Google asks for User Type:

```text
External
```

Then add a test user:

```text
amikeda17@gmail.com
```

### 5. Scopes

If Google asks you to add scopes, add read-only scopes:

```text
https://www.googleapis.com/auth/calendar.readonly
https://www.googleapis.com/auth/drive.readonly
```

If you cannot find the scope screen now, continue. Some flows allow scopes to be requested later by the local Python app.

### 6. Create OAuth Client

Google's current docs describe this under:

```text
Google Auth Platform -> Clients
```

Older UI may show:

```text
APIs & Services -> Credentials
```

Steps:

1. Click `Create Client` or `Create credentials`.
2. Choose:

   ```text
   OAuth client ID
   ```

3. Application type:

   ```text
   Desktop app
   ```

4. Name:

   ```text
   AI Friend Local
   ```

5. Click `Create`.
6. Download the JSON file.

### 7. Move The Downloaded File

Rename the downloaded file to:

```text
oauth_client.json
```

Move it into:

```text
/Users/amikeda/ai-friend-data/anna/google/oauth_client.json
```

Do not put this file in:

```text
/Users/amikeda/ai-friend
```

The repo is for code. The `ai-friend-data` folder is for private credentials and personal data.

## What Happens Next In Code

After `oauth_client.json` exists, we will add a local authorization command.

Expected flow:

1. Run a local command.
2. Browser opens Google login.
3. You select `amikeda17@gmail.com`.
4. Google asks for read-only Calendar/Drive permission.
5. You approve.
6. The app writes:

   ```text
   /Users/amikeda/ai-friend-data/anna/google/token.json
   ```

After that, Sofi can use read-only Google tools.

## Planned Sofi Tools

Calendar:

```text
list_calendar_events
```

Drive:

```text
search_drive_files
read_drive_file_metadata
export_google_doc_text
```

NotebookLM:

There is no stable direct NotebookLM API assumed here. First bridge will be through Google Drive exports and files that NotebookLM creates or that you export manually.

## Common Problems

### "I cannot create a folder"

You probably do not need a Google Cloud folder. Create a project instead.

### "OAuth consent is asking too many questions"

Fill the required fields only:

- app name
- support email
- developer email
- test user

Keep app in testing.

### "Google warns this app is not verified"

That is expected for a personal testing app. You are the test user. We are only requesting read-only access.

### "Where do I put the downloaded JSON?"

Here:

```text
/Users/amikeda/ai-friend-data/anna/google/oauth_client.json
```

Not in GitHub. Not in the code repo.
