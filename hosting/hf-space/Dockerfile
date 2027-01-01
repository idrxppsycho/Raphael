FROM python:3.12-slim

WORKDIR /app
# The gateway is plain Python: no packages to install.
COPY app.py page.py latest.json ./

# Hugging Face Spaces send traffic to this port.
ENV PORT=7860
EXPOSE 7860

CMD ["python", "app.py"]
