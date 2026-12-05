# Build from the REPOSITORY ROOT so the map data next to the client can be copied in:
#   docker build -f server/Dockerfile -t draen-server .
#   docker run -p 8080:8080 draen-server
FROM node:22-alpine
WORKDIR /app/server
COPY server/package.json server/package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force
COPY server/shared ./shared
COPY server/src ./src
COPY rpg/town/town.json rpg/town/grid.bin /app/rpg/town/
RUN mkdir -p /app/server/data && chown node:node /app/server/data
ENV NODE_ENV=production MAP_DIR=/app/rpg/town DATA_DIR=/app/server/data PORT=8080
USER node
EXPOSE 8080
CMD ["node", "src/index.js"]
