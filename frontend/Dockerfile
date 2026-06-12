FROM node:18 AS builder
WORKDIR /app

COPY package.json .
RUN npm install

COPY public/ public/
COPY src/ src/

ENV REACT_APP_API_URL=http://localhost:5000
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 3000
CMD ["nginx", "-g", "daemon off;"]
