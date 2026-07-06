# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 0.9.x   | Yes       |
| < 0.9   | No        |

## Reporting a Vulnerability

Report security vulnerabilities by opening a GitHub Issue marked **[SECURITY]**.  
For sensitive disclosures, contact the author directly via the email address on their ORCID profile.

## Credential Handling

**This repository must never contain credentials.** Specifically:

- ENTSO-E API keys — store in `.env` file (excluded by `.gitignore`)
- Ember API keys — store in `.env` file (excluded by `.gitignore`)
- GAMS license codes — store in GAMS license file on local system only
- GitHub tokens — never committed to any file

If you discover that credentials were accidentally committed, please report immediately so the commit history can be cleaned.

## Environment Variable Pattern

Use a `.env` file (excluded from git) and load via `python-dotenv` or your shell:

```bash
# .env — DO NOT COMMIT THIS FILE
ENTSO_E_API_KEY=your-key-here
EMBER_API_KEY=your-key-here
```

```python
import os
from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv("ENTSO_E_API_KEY")
```
