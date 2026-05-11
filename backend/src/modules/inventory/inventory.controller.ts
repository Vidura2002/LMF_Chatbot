import {
  Controller, Get, Query, UseGuards, Request, ParseIntPipe, DefaultValuePipe,
} from '@nestjs/common';
import { ApiTags, ApiOperation, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { InventoryService } from './inventory.service';
import { JwtAuthGuard } from '../../guards/jwt-auth.guard';
import { RolesGuard } from '../../guards/roles.guard';
import { Roles } from '../../common/decorators/roles.decorator';

@ApiTags('Inventory')
@Controller('api/inventory')
@UseGuards(JwtAuthGuard, RolesGuard)
@ApiBearerAuth()
export class InventoryController {
  constructor(private readonly inventoryService: InventoryService) {}

  @Get()
  @Roles('admin', 'manager', 'analyst', 'viewer')
  @ApiOperation({ summary: 'Get all inventory items' })
  @ApiQuery({ name: 'warehouseId', required: false })
  async getInventory(@Query('warehouseId') warehouseId: string, @Request() req) {
    // Viewer/Manager with warehouse restriction can only see their warehouse
    const effectiveWarehouseId =
      req.user.warehouseId ? req.user.warehouseId : warehouseId;
    return this.inventoryService.getInventoryList(effectiveWarehouseId);
  }

  @Get('low-stock')
  @Roles('admin', 'manager', 'analyst', 'viewer')
  @ApiOperation({ summary: 'Get products below reorder point' })
  async getLowStock(@Query('warehouseId') warehouseId: string, @Request() req) {
    const effectiveWarehouseId = req.user.warehouseId || warehouseId;
    return this.inventoryService.getLowStockItems(effectiveWarehouseId);
  }

  @Get('expiry-alerts')
  @Roles('admin', 'manager', 'analyst', 'viewer')
  @ApiOperation({ summary: 'Get products expiring within N days' })
  @ApiQuery({ name: 'days', required: false, example: 30 })
  async getExpiryAlerts(
    @Query('days', new DefaultValuePipe(30), ParseIntPipe) days: number,
    @Query('warehouseId') warehouseId: string,
    @Request() req,
  ) {
    const effectiveWarehouseId = req.user.warehouseId || warehouseId;
    return this.inventoryService.getExpiryAlerts(days, effectiveWarehouseId);
  }

  @Get('warehouses')
  @Roles('admin', 'manager', 'analyst', 'viewer')
  @ApiOperation({ summary: 'Get all active warehouses' })
  async getWarehouses() {
    return this.inventoryService.getWarehouses();
  }

  @Get('dashboard')
  @Roles('admin', 'manager', 'analyst', 'viewer')
  @ApiOperation({ summary: 'Get inventory dashboard statistics' })
  async getDashboard(@Query('warehouseId') warehouseId: string, @Request() req) {
    const effectiveWarehouseId = req.user.warehouseId || warehouseId;
    return this.inventoryService.getDashboardStats(effectiveWarehouseId);
  }
}
