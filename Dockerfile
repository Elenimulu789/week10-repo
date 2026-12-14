FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
RUN useradd --create-home app && mkdir /state && chown app /state
ENV ROUTE_FILE=/state/inventory-route
COPY service.py gateway.py cutover.py http_support.py ./
COPY data/ ./data/
COPY web/ ./web/
USER app
