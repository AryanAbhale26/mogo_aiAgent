# Stage 1: build the React app
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: serve the static files with nginx as a non-root user (uid 101) on port 8080
FROM nginxinc/nginx-unprivileged:alpine
# Pull in Alpine security fixes released after the base image was built
# (Trivy blocks the build on CRITICAL CVEs), then drop back to the nginx user.
USER root
RUN apk upgrade --no-cache
USER 101
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 8080
CMD ["nginx", "-g", "daemon off;"]
