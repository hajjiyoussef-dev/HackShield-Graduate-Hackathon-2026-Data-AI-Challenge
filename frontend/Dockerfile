FROM node:22-alpine AS build

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/index.html frontend/tsconfig.json frontend/vite.config.ts ./
COPY frontend/src/ src/
COPY data/synthetic-dataset/claims.json /app/data/synthetic-dataset/claims.json
COPY data/sample-claim/repair-estimate.txt /app/data/sample-claim/repair-estimate.txt

ENV VITE_USE_MOCKS=false \
    VITE_API_BASE_URL=""
RUN npm run build

FROM nginx:stable-alpine
COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/frontend/dist/ /usr/share/nginx/html/
