import express from 'express';
import pino from 'pino';
import { startSocket, setOnMessage, setOnStatus } from './socket';
import routes from './routes';
import { handleIncomingMessage, handleStatusUpdate } from './handlers';

const logger = pino({ level: 'info' });
const app = express();
const PORT = parseInt(process.env.PORT || '3001');

app.use(express.json());
app.use('/api', routes);

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

setOnMessage(handleIncomingMessage);
setOnStatus(handleStatusUpdate);

app.listen(PORT, () => {
  logger.info(`Baileys sidecar listening on port ${PORT}`);
  startSocket().catch((err) => {
    logger.error({ err }, 'Failed to start Baileys socket');
  });
});
