FROM node:20-slim

WORKDIR /code

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

RUN mkdir -p auth_info

EXPOSE 3001

CMD ["npm", "run", "dev"]
