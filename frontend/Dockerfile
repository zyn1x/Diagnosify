FROM node:22-bookworm-slim
WORKDIR /ui
COPY package*.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build
RUN mkdir -p node_modules/.vite-temp && chown node node_modules/.vite-temp
USER node
CMD ["./node_modules/.bin/vite","preview","--host","0.0.0.0","--port","5173"]
