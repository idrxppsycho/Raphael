# Free hosting ideas for the Raphael gateway

The gateway is one small Python file with no packages. So it can run on any
free web host that can run Python or a Docker image.

1. **No-key backup model, inside the current server.** The gateway now tries a
   free public relay (Pollinations) when every OpenRouter free model is busy.
   It needs no key and no account. It is the last model in the list.
2. **Hugging Face Spaces, Docker.** A free Space runs the same `host/app.py`.
   Files are in `hosting/hf-space/`. It sleeps when idle and wakes on the first
   request. Needs a free Hugging Face account and the `UPSTREAM_KEY` secret.
3. **Fly.io.** `fly.toml` and `Dockerfile` are in the repo root. A free Fly
   account can run one small machine. Run `fly launch` from the repo root and
   set the key with `fly secrets set UPSTREAM_KEY=...`.

A fourth easy path is a second Render free web service from the blueprint, but
one Render account has one free web service only.
