# tools/

Things that sit outside the apps and talk to them from the outside.

| Folder | What it is |
| --- | --- |
| `loadtest/` | Locust bots that use the app over HTTP and the socket, like real browsers, and measure how fast it answers. |
| `pentest/` | (later) Security scans pointed at the app. |

The bots themselves (accounts, posts, follows, clubs…) are made by the
Django app `backend/api/apps/simulator`, because that part writes to the
database. See `loadtest/README.md` for the whole flow.
