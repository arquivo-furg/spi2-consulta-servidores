FROM node:24-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY index.html tsconfig.json vite.config.ts server.mjs ./
COPY src ./src
RUN npm run build

CMD ["npm", "start"]
