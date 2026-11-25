FROM mcr.microsoft.com/playwright:v1.65.1-noble

ENV NPM_CONFIG_UPDATE_NOTIFIER=false
WORKDIR /e2e
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN chown -R pwuser:pwuser /e2e

USER pwuser
CMD ["npx", "playwright", "test"]
