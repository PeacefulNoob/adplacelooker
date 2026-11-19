FROM node:18

WORKDIR /app

COPY package.json .
RUN npm install

COPY public/ public/
COPY src/ src/

ENV HOST=0.0.0.0
ENV PORT=3000
ENV CHOKIDAR_USEPOLLING=true
ENV WATCHPACK_POLLING=true

EXPOSE 3000

CMD ["npm", "start"]
