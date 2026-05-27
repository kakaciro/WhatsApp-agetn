export interface BaileysMessage {
  id: string;
  from: string;
  timestamp: number;
  type: string;
  content: string;
  mediaUrl?: string;
}

export interface SendMessageRequest {
  to: string;
  text?: string;
  mediaType?: string;
  mediaUrl?: string;
  caption?: string;
}

export interface SendMessageResult {
  success: boolean;
  messageId?: string;
  error?: string;
}

export type ConnectionState = 'connecting' | 'connected' | 'disconnected' | 'waiting_qr';
