# Post-release Windows credential lifecycle smoke test

Maintainer-reported PowerShell testing following the v0.7.0 experimental pre-release, using Python 3.12.10 on a personal Windows machine. The original [live macOS pilot](README.md) and v0.7.0 tag remain unchanged.

| Check | Observed |
| --- | --- |
| Credential tests | 16/16 passed |
| Reconciliation tests | 14/14 passed |
| Native backend | `keyring.backends.Windows` |
| Disposable synthetic credential save | PASS (maintainer confirmation) |
| Disposable synthetic credential retrieval | PASS (maintainer confirmation) |
| Disposable synthetic credential removal and absence | PASS (maintainer confirmation) |

The last three checks used a unique fictional tenant and a disposable synthetic token, with local removal in a finally block and an absence check afterward. No real vendor tokens were involved. No ADO/Jira live authentication, metadata discovery, or collection was repeated on Windows. The recorded result is a user-provided confirmation, not independently inspected raw logs. This verifies a narrow native-store lifecycle on one Windows machine, not general Windows or enterprise compatibility. No new model evaluation or source changes were performed.
