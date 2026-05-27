import makeWASocket, {
  DisconnectReason,
  useMultiFileAuthState,
  WASocket,
  proto,
} from '@whiskeysockets/baileys';
import { Boom } from '@hapi/boom';
import pino from 'pino';
import { ConnectionState, BaileysMessage } from './types';

const logger = pino({ level: 'info' });

let sock: WASocket | null = null;
let connectionState: ConnectionState = 'disconnected';
let qrCode: string | null = null;
let messageHandler: ((msg: BaileysMessage) => Promise<void>) | null = null;
let statusHandler: ((msgId: string, status: string) => Promise<void>) | null = null;

export function setOnMessage(handler: (msg: BaileysMessage) => Promise<void>) {
  messageHandler = handler;
}

export function setOnStatus(handler: (msgId: string, status: string) => Promise<void>) {
  statusHandler = handler;
}

export function getConnectionState(): ConnectionState {
  return connectionState;
}

export function getQrCode(): string | null {
  return qrCode;
}

export async function sendMessage(to: string, text: string): Promise<{ success: boolean; messageId?: string; error?: string }> {
  if (!sock) {
    return { success: false, error: 'Not connected' };
  }
  try {
    const jid = to.includes('@s.whatsapp.net') ? to : `${to.replace('+', '')}@s.whatsapp.net`;
    const result = await sock.sendMessage(jid, { text });
    return { success: true, messageId: result?.key?.id || undefined };
  } catch (err: any) {
    logger.error({ err }, 'Failed to send message');
    return { success: false, error: err.message };
  }
}

export async function startSocket(): Promise<void> {
  const { state, saveCreds } = await useMultiFileAuthState('./auth_info');

  sock = makeWASocket({
    auth: state,
    printQRInTerminal: true,
    logger: logger,
  });

  sock.ev.on('connection.update', (update) => {
    const { connection, lastDisconnect, qr, isNewLogin } = update;
    logger.info({ connection, hasQr: !!qr, isNewLogin }, 'Connection update');

    if (qr) {
      qrCode = qr;
      connectionState = 'waiting_qr';
      logger.info(`QR code received (${qr.length} chars) - scan with WhatsApp`);
    }

    if (connection === 'connecting') {
      if (connectionState !== 'waiting_qr') {
        connectionState = 'connecting';
      }
    }

    if (connection === 'close') {
      const err = lastDisconnect?.error as Boom;
      const statusCode = err?.output?.statusCode;
      const errMsg = err?.message || 'unknown';
      const errData = err?.output?.payload;
      const rawErr = lastDisconnect?.error;
      logger.warn({ statusCode, errMsg, errData, lastDisconnect: JSON.stringify(lastDisconnect?.error) }, 'Connection closed - full details');

      if (statusCode === DisconnectReason.loggedOut) {
        connectionState = 'disconnected';
        qrCode = null;
        logger.warn('Logged out, restarting to get new QR...');
        setTimeout(() => startSocket(), 10000);
      } else if (connectionState === 'waiting_qr') {
        logger.info('Closed while waiting for QR scan, getting new QR...');
        setTimeout(() => startSocket(), 10000);
      } else {
        connectionState = 'disconnected';
        setTimeout(() => startSocket(), 10000);
      }
    }

    if (connection === 'open') {
      connectionState = 'connected';
      qrCode = null;
      logger.info('Connected to WhatsApp!');
    }
  });

  sock.ev.on('creds.update', saveCreds);

  sock.ev.on('messages.upsert', async ({ messages, type }) => {
    if (type !== 'notify') return;

    for (const msg of messages) {
      if (msg.key.fromMe) continue;
      if (!msg.message) continue;

      const from = msg.key.remoteJid?.replace('@s.whatsapp.net', '') || '';
      const content = extractTextContent(msg);
      const msgType = getMessageType(msg);

      const baileysMsg: BaileysMessage = {
        id: msg.key.id || `msg_${Date.now()}`,
        from: `+${from}`,
        timestamp: msg.messageTimestamp ? Number(msg.messageTimestamp) * 1000 : Date.now(),
        type: msgType,
        content: content,
      };

      logger.info({ from: baileysMsg.from, type: baileysMsg.type }, 'Received message');

      if (messageHandler) {
        try {
          await messageHandler(baileysMsg);
        } catch (err) {
          logger.error({ err }, 'Error in message handler');
        }
      }
    }
  });

  sock.ev.on('messages.update', async (updates) => {
    for (const update of updates) {
      const statusVal = update.update.status;
      if (statusVal !== undefined && statusVal !== null && statusHandler) {
        const statusMap: Record<number, string> = {
          0: 'pending',
          1: 'sent',
          2: 'delivered',
          3: 'read',
          4: 'played',
        };
        const status = statusMap[statusVal] || 'unknown';
        try {
          await statusHandler(update.key.id || '', status);
        } catch (err) {
          logger.error({ err }, 'Error in status handler');
        }
      }
    }
  });
}

function extractTextContent(msg: proto.IWebMessageInfo): string {
  const m = msg.message!;
  if (m.conversation) return m.conversation;
  if (m.extendedTextMessage?.text) return m.extendedTextMessage.text;
  if (m.imageMessage?.caption) return m.imageMessage.caption;
  if (m.videoMessage?.caption) return m.videoMessage.caption;
  if (m.documentMessage?.caption) return m.documentMessage.caption;
  return '';
}

function getMessageType(msg: proto.IWebMessageInfo): string {
  const m = msg.message!;
  if (m.conversation || m.extendedTextMessage) return 'text';
  if (m.imageMessage) return 'image';
  if (m.videoMessage) return 'video';
  if (m.audioMessage) return 'audio';
  if (m.documentMessage) return 'document';
  if (m.stickerMessage) return 'sticker';
  if (m.locationMessage) return 'location';
  if (m.contactMessage) return 'contact';
  return 'unknown';
}
