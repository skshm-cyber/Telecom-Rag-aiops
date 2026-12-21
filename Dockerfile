# App image: stdlib API server + two-interface demo + data.
# numpy is optional (embeddings degrade to sparse TF-IDF without it),
# so the image needs no pip installs and stays tiny/reproducible.
FROM python:3.12-slim
WORKDIR /srv
COPY app/ ./app/
COPY data/ ./data/
COPY src/ ./src/
ENV PYTHONPATH=/srv/src
EXPOSE 8080
CMD ["python3", "-m", "aiops.server", "8080"]
