# Setup

## Obtaining OAuth Credentials

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (or select an existing one).
3. Enable the **YouTube Data API v3** under *APIs & Services > Library*.
4. Go to *APIs & Services > Credentials* and click **Create Credentials > OAuth client ID**.
5. Choose **Desktop app** as the application type.
6. Download the JSON file and save it as `client_secret.json` in the project root.

## First Run

On the first run, `yt-upload` will open a browser window for OAuth consent. After you authorize, a `token.json` file is saved locally so subsequent runs skip the browser flow.

## Configuration

Optionally create a `config.yaml` in the project root:

```yaml
client_secrets_path: client_secret.json
token_path: token.json
default_privacy: private
rate_limit_seconds: 60
```

All keys are optional — defaults are applied for any missing key.

## Metadata File Format

Each video needs a companion `.md` file containing YAML front-matter with upload metadata.

### Required Fields

| Field   | Type   | Description              |
|---------|--------|--------------------------|
| `title` | string | Video title (≤ 100 chars) |

### Optional Fields

| Field         | Type         | Default                  | Description                                      |
|---------------|--------------|--------------------------|--------------------------------------------------|
| `description` | string       | `""` (empty)             | Video description (≤ 5,000 chars)                |
| `tags`        | list[string] | `[]` (empty list)        | Tags (each ≤ 30 chars, total ≤ 500 chars)        |
| `category`    | integer      | `22` (People & Blogs)    | YouTube category ID                              |
| `privacy`     | string       | from `config.yaml`       | One of `public`, `private`, or `unlisted`        |

### Example

```markdown
---
title: "My Video Title"
description: "A description of the video"
tags: [tag1, tag2, "longer tag"]
category: 22
privacy: unlisted
---
```

The file body (below the second `---`) is ignored — only the YAML front-matter is used.

## Security Notes

- **Never commit** `client_secret.json`, `token.json`, or `config.yaml` to version control.
- These files are already listed in `.gitignore`.
