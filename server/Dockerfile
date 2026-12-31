# Build from the REPOSITORY ROOT so the map data next to the client can be copied in:
#   docker build -f server/Dockerfile -t draen-server .
#   docker run -p 8080:8080 draen-server
FROM node:22-alpine
WORKDIR /app/server
COPY server/package.json server/package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force
COPY server/shared ./shared
COPY server/src ./src
# 속성: one table for the page and the server
COPY rpg/element.js /app/rpg/
COPY rpg/town/town.json rpg/town/grid.png /app/rpg/town/
# the world's ground for the server's monsters and wall checks (world.json + 321 block PNGs, about 4 MB)
COPY rpg/world/world.json rpg/world/crypt5.json rpg/world/d_*.png /app/rpg/world/
# lays the regions that are open over it
COPY rpg/region.js /app/rpg/
RUN mkdir -p /app/server/data && chown node:node /app/server/data
ENV NODE_ENV=production DATA_DIR=/app/server/data PORT=8080
USER node
EXPOSE 8080
CMD ["node", "src/index.js"]
