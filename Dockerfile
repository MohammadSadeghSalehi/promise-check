# Runs the same server on any container host (Hugging Face Spaces uses port 7860; Render sets $PORT).
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py dashboard.html landing.html articles.json articles.original.json ./
COPY real_articles.json guides.json guides.original.json ./
COPY assets/logos/promise-check-mark.svg assets/logos/h-logo-white.svg assets/logos/elevenlabs-logo-white.svg assets/logos/
COPY evidence/findings.json evidence/next_08.jpg evidence/natex_10.jpg evidence/sncf_14.jpg evidence/next_08_crop.jpg evidence/natex_10_crop.jpg evidence/sncf_14_crop.jpg evidence/
COPY video/launch/promise-check-x-cut.mp4 video/launch/
COPY assets/x_post_1600.jpg assets/
COPY assets/guides/how-to-cancel.mp4 assets/guides/how-to-cancel.mp3 assets/guides/how-to-cancel.original.mp3 assets/guides/support-line-address.mp3 assets/guides/support-line-address.original.mp3 assets/guides/
ENV PORT=7860 HAI_REGION=EU
EXPOSE 7860
CMD ["python", "-u", "app.py"]
