# Local development only, run by docker-compose.yml. In production the SPA is
# static files on S3/CloudFront, so there's no production image.
FROM node:22-slim
WORKDIR /app
# Dependencies get their own layer, so code edits don't reinstall them.
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
