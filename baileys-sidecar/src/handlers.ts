import pino from 'pino';
import { BaileysMessage } from './types';

const logger = pino({ level: 'info' });

const API_WEBHOOK_URL = process.env.API_WEBHOOK_URL || 'http://localhost:8000/webhook/incoming';
const API_STATUS_URL = process.env.API_STATUS_URL || 'http://localhost:8000/webhook/status';
const WEBHOOK_SECRET = process.env.WEBHOOK_SECRET || '';

export async function handleIncomingMessage(msg: BaileysMessage): Promise<void> {
  logger.info({ from: msg.from, id: msg.id }, 'Forwarding message to API');
  try {
    const resp = await fetch(API_WEBHOOK_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(WEBHOOK_SECRET ? { 'X-Webhook-Secret': WEBHOOK_SECRET } : {}),
      },
      body: JSON.stringify({
        external_message_id: msg.id,
        from_number: msg.from,
        timestamp: msg.timestamp,
        message_type: msg.type,
        content: msg.content,
        media_url: msg.mediaUrl || null,
      }),
    });
    if (!resp.ok) {
      logger.error({ status: resp.status }, 'API webhook returned error');
    }
  } catch (err) {
    logger.error({ err }, 'Failed to forward message to API');
  }
}

export async function handleStatusUpdate(msgId: string, status: string): Promise<void> {
  try {
    const resp = await fetch(API_STATUS_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(WEBHOOK_SECRET ? { 'X-Webhook-Secret': WEBHOOK_SECRET } : {}),
      },
      body: JSON.stringify({ message_id: msgId, status }),
    });
    if (!resp.ok) {
      logger.error({ status: resp.status }, 'API status webhook returned error');
    }
  } catch (err) {
    logger.error({ err }, 'Failed to forward status to API');
  }
}
