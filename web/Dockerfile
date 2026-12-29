# docker build web
FROM node:24-slim AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json .npmrc ./
# Exactly the versions of the lock file, with their checksums. No package may run a script
RUN npm ci --ignore-scripts
COPY . .
RUN npm run build && cp -r .next/static .next/standalone/.next/static

FROM node:24-slim
# Only the server that Next.js made. It needs no package manager
RUN rm -rf /usr/local/lib/node_modules /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /opt/yarn*
WORKDIR /app
COPY --from=build --chown=root:root /app/.next/standalone .
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
USER node
CMD ["node", "server.js"]
