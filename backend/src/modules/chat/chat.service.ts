/**
 * Chat Service — AI Service Proxy
 * Forwards authenticated user requests to the Python AI service.
 * Handles session management, error translation, and response shaping.
 */
import { Injectable, BadGatewayException, Logger } from '@nestjs/common';
import { HttpService } from '@nestjs/axios';
import { AxiosResponse } from 'axios';
import { ConfigService } from '@nestjs/config';
import { firstValueFrom } from 'rxjs';
import { v4 as uuidv4 } from 'uuid';
import { SendMessageDto } from './dto/send-message.dto';
import { User } from '../../database/entities/user.entity';

@Injectable()
export class ChatService {
  private readonly logger = new Logger(ChatService.name);
  private readonly aiServiceUrl: string;
  private readonly aiApiKey: string;

  constructor(
    private readonly httpService: HttpService,
    private readonly config: ConfigService,
  ) {
    this.aiServiceUrl = config.get<string>('AI_SERVICE_URL', 'http://localhost:8000');
    this.aiApiKey = config.get<string>('AI_SERVICE_API_KEY', '');
  }

  async sendMessage(dto: SendMessageDto, user: User) {
    const sessionId = dto.sessionId || uuidv4();

    const payload = {
      session_id: sessionId,
      message: dto.message,
      user_id: user.id,
      user_role: user.role,
      warehouse_context: user.warehouseId || dto.warehouseContext || null,
    };

    try {
      const response: AxiosResponse = await firstValueFrom(
        this.httpService.post(`${this.aiServiceUrl}/api/v1/chat`, payload, {
          headers: {
            'Content-Type': 'application/json',
            'X-API-Key': this.aiApiKey,
          },
        }),
      );

      return {
        ...response.data,
        sessionId,  // ensure camelCase for frontend
      };
    } catch (error: any) {
      this.logger.error(
        `AI service request failed: ${error?.response?.status} ${error?.message}`,
      );
      throw new BadGatewayException(
        'The AI service is temporarily unavailable. Please try again.',
      );
    }
  }

  async clearSession(sessionId: string) {
    try {
      await firstValueFrom(
        this.httpService.post(
          `${this.aiServiceUrl}/api/v1/sessions/${sessionId}/clear`,
          {},
          { headers: { 'X-API-Key': this.aiApiKey } },
        ),
      );
      return { cleared: true, sessionId };
    } catch {
      return { cleared: false, sessionId };
    }
  }
}
