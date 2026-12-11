# Stage 1: build the Vue front
FROM node:22-alpine AS front
WORKDIR /front
COPY front/package*.json ./
RUN npm ci
COPY front/ .
RUN npm run build

# Stage 2: FastAPI backend serving the API + built front
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=front /front/dist /app/static
RUN mkdir -p /app/data && chmod -R g+rwx /app/data
ENV STATIC_DIR=/app/static
EXPOSE 8010
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]
