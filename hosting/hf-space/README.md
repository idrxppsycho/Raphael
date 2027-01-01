---
title: Raphael host
emoji: ✨
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
---

# Raphael host (free copy 2)

This folder is a free copy of the Raphael gateway for Hugging Face Spaces.

To start it: make a new Docker Space on huggingface.co. Upload `host/app.py`,
`host/page.py` and `host/latest.json` from this repo, plus this README. Set the
Space secret `UPSTREAM_KEY` to the OpenRouter key. The Space then gives a public
web address, for example `https://<user>-raphael-host.hf.space`.

The Space sleeps when it has no traffic and wakes on the first request. It is
free and needs no card. Keep `RELAY_MODEL` unset to use the free backup model.
