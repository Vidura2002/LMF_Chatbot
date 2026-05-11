import {
  Controller, Post, Delete, Param, Body,
  UseGuards, Request, HttpCode, HttpStatus,
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiBearerAuth } from '@nestjs/swagger';
import { Throttle } from '@nestjs/throttler';
import { ChatService } from './chat.service';
import { SendMessageDto } from './dto/send-message.dto';
import { JwtAuthGuard } from '../../guards/jwt-auth.guard';
import { RolesGuard } from '../../guards/roles.guard';
import { Roles } from '../../common/decorators/roles.decorator';

@ApiTags('Chat')
@Controller('api/chat')
@UseGuards(JwtAuthGuard, RolesGuard)
@ApiBearerAuth()
export class ChatController {
  constructor(private readonly chatService: ChatService) {}

  @Post('message')
  @Roles('admin', 'manager', 'analyst', 'viewer')
  @Throttle({ default: { limit: 30, ttl: 60000 } }) // 30 messages/minute per user
  @HttpCode(HttpStatus.OK)
  @ApiOperation({ summary: 'Send a message to the AI inventory assistant' })
  async sendMessage(@Body() dto: SendMessageDto, @Request() req) {
    return this.chatService.sendMessage(dto, req.user);
  }

  @Delete('sessions/:sessionId')
  @Roles('admin', 'manager', 'analyst', 'viewer')
  @ApiOperation({ summary: 'Clear conversation history for a session' })
  async clearSession(@Param('sessionId') sessionId: string) {
    return this.chatService.clearSession(sessionId);
  }
}
