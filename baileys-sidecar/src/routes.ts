import express from 'express';
import { getConnectionState, getQrCode, sendMessage } from './socket';

const router = express.Router();

router.get('/status', (_req, res) => {
  res.json({
    state: getConnectionState(),
    qr: getQrCode(),
  });
});

router.post('/send', async (req, res) => {
  const { to, text } = req.body;
  if (!to || !text) {
    res.status(400).json({ error: 'Missing "to" or "text"' });
    return;
  }
  const result = await sendMessage(to, text);
  if (result.success) {
    res.json(result);
  } else {
    res.status(500).json(result);
  }
});

router.post('/reconnect', async (_req, res) => {
  try {
    const { startSocket } = await import('./socket');
    await startSocket();
    res.json({ success: true });
  } catch (err: any) {
    res.status(500).json({ success: false, error: err.message });
  }
});

export default router;
