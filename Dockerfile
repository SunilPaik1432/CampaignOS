FROM node:24-bookworm-slim AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package*.json ./
RUN npm ci --no-audit
COPY app app
COPY *.mjs tsconfig.json ./
RUN npm run build

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 NODE_ENV=production PYTHONDONTWRITEBYTECODE=1
COPY --from=build /usr/local/bin/node /usr/local/bin/node
COPY requirements.txt .
RUN node --version && pip install --no-cache-dir -r requirements.txt
COPY --from=build --chown=1000:1000 /app ./
COPY main.py planning.py generation.py start.sh ./
USER 1000:1000
HEALTHCHECK --interval=20s --timeout=8s --start-period=45s CMD node -e "fetch('http://127.0.0.1:'+(process.env.PORT||3000)+'/api/health').then(r=>process.exit(r.ok?0:1))"
CMD ["bash","start.sh"]
