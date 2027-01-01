# Free copies of the Raphael gateway

Run `host/app.py` from any free provider that can run Python.

| Copy | Files | How to start |
| --- | --- | --- |
| Current server, no-key backup | `host/app.py` | Already live. Add `RELAY_MODEL` to change the backup model. |
| Hugging Face Spaces | `hosting/hf-space/` | Make a Docker Space and upload `host/app.py`, `host/page.py`, `host/latest.json` and the Space files. Set the `UPSTREAM_KEY` secret. |
| Fly.io | `Dockerfile`, `fly.toml` | From the repo root, run `fly launch --no-deploy --copy-config --name raphael-host`, then `fly secrets set UPSTREAM_KEY=...`, then `fly deploy`. |

The backup model uses the free public relay at `text.pollinations.ai`. It needs
no key and no account.
