import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ThrottlerModule } from '@nestjs/throttler';
import { AuthModule } from './modules/auth/auth.module';
import { ChatModule } from './modules/chat/chat.module';
import { InventoryModule } from './modules/inventory/inventory.module';
import { User } from './database/entities/user.entity';
import { Inventory, Product, Warehouse, ExpiryRecord } from './database/entities/inventory.entity';

@Module({
  imports: [
    ConfigModule.forRoot({ isGlobal: true, envFilePath: '.env' }),

    TypeOrmModule.forRootAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (config: ConfigService) => ({
        type: 'postgres',
        host: config.get('DB_HOST', 'localhost'),
        port: config.get<number>('DB_PORT', 5432),
        database: config.get('DB_NAME', 'lmf_inventory'),
        username: config.get('DB_USER', 'postgres'),
        password: config.get('DB_PASSWORD'),
        entities: [User, Product, Warehouse, Inventory, ExpiryRecord],
        synchronize: false,  // always false in production — use migrations
        logging: config.get('NODE_ENV') === 'development',
        ssl: config.get('DB_SSL', 'false') === 'true' ? { rejectUnauthorized: false } : false,
      }),
    }),

    ThrottlerModule.forRootAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (config: ConfigService) => [
        {
          ttl: config.get<number>('THROTTLE_TTL', 60) * 1000,
          limit: config.get<number>('THROTTLE_LIMIT', 100),
        },
      ],
    }),

    AuthModule,
    ChatModule,
    InventoryModule,
  ],
})
export class AppModule {}
