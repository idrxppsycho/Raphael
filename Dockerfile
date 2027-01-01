FROM python:3.12-slim

WORKDIR /app
# The gateway is plain Python: no packages to install.
COPY host/app.py host/page.py host/latest.json ./

# The app listens on PORT when it is set, and on 8080 when it is not.
# Fly.io: 8080 (fly.toml). Render now runs host/app.py directly, so Render
# does not use this file. Keep it if you want Docker or Fly.io.
CMD ["python", "app.py"]
