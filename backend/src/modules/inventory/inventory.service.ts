import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Inventory, ExpiryRecord, Warehouse } from '../../database/entities/inventory.entity';

@Injectable()
export class InventoryService {
  constructor(
    @InjectRepository(Inventory) private readonly inventoryRepo: Repository<Inventory>,
    @InjectRepository(ExpiryRecord) private readonly expiryRepo: Repository<ExpiryRecord>,
    @InjectRepository(Warehouse) private readonly warehouseRepo: Repository<Warehouse>,
  ) {}

  async getInventoryList(warehouseId?: string) {
    const query = this.inventoryRepo
      .createQueryBuilder('i')
      .leftJoinAndSelect('i.product', 'p')
      .leftJoinAndSelect('i.warehouse', 'w')
      .where('p.isActive = true');

    if (warehouseId) {
      query.andWhere('i.warehouseId = :warehouseId', { warehouseId });
    }

    const items = await query.orderBy('p.name').getMany();

    return items.map((item) => ({
      id: item.id,
      product: {
        id: item.product.id,
        sku: item.product.sku,
        name: item.product.name,
        unitOfMeasure: item.product.unitOfMeasure,
        reorderPoint: item.product.reorderPoint,
        requiresColdChain: item.product.requiresColdChain,
      },
      warehouse: {
        id: item.warehouse.id,
        code: item.warehouse.code,
        name: item.warehouse.name,
        city: item.warehouse.city,
      },
      quantityOnHand: item.quantityOnHand,
      quantityAvailable: item.quantityAvailable,
      quantityReserved: item.quantityReserved,
      expiryDate: item.expiryDate,
      lotNumber: item.lotNumber,
      isLowStock: item.quantityAvailable < item.product.reorderPoint,
      updatedAt: item.updatedAt,
    }));
  }

  async getLowStockItems(warehouseId?: string) {
    const all = await this.getInventoryList(warehouseId);
    return all.filter((i) => i.isLowStock);
  }

  async getExpiryAlerts(daysAhead: number = 30, warehouseId?: string) {
    const query = this.expiryRepo
      .createQueryBuilder('er')
      .leftJoinAndSelect('er.product', 'p')
      .leftJoinAndSelect('er.warehouse', 'w')
      .addSelect("(er.expiry_date - CURRENT_DATE)", 'daysToExpiry')
      .addSelect(`CASE
        WHEN er.expiry_date < CURRENT_DATE THEN 'expired'
        WHEN er.expiry_date - CURRENT_DATE <= 7 THEN 'critical'
        WHEN er.expiry_date - CURRENT_DATE <= 30 THEN 'warning'
        WHEN er.expiry_date - CURRENT_DATE <= 90 THEN 'monitor'
        ELSE 'safe'
      END`, 'riskLevel')
      .where("er.status = 'active'")
      .andWhere('(er.expiry_date - CURRENT_DATE) <= :days', { days: daysAhead })
      .andWhere('er.expiry_date >= CURRENT_DATE')
      .orderBy('er.expiry_date', 'ASC');

    if (warehouseId) {
      query.andWhere('er.warehouseId = :warehouseId', { warehouseId });
    }

    const raw = await query.getRawAndEntities();
    return raw.entities.map((entity, i) => ({
      ...entity,
      daysToExpiry: Number(raw.raw[i]?.daysToExpiry ?? 0),
      riskLevel: raw.raw[i]?.riskLevel ?? 'safe',
    }));
  }

  async getWarehouses() {
    return this.warehouseRepo.find({ where: { status: 'active' }, order: { name: 'ASC' } });
  }

  async getDashboardStats(warehouseId?: string) {
    const inventory = await this.getInventoryList(warehouseId);
    const expiryAlerts = await this.getExpiryAlerts(30, warehouseId);
    const lowStockItems = inventory.filter((i) => i.isLowStock);

    const totalUnits = inventory.reduce((sum, i) => sum + i.quantityOnHand, 0);
    const availableUnits = inventory.reduce((sum, i) => sum + i.quantityAvailable, 0);

    return {
      totalProducts: inventory.length,
      totalUnits,
      availableUnits,
      lowStockCount: lowStockItems.length,
      expiryAlertCount: expiryAlerts.length,
      criticalExpiryCount: expiryAlerts.filter((e) => e.riskLevel === 'critical').length,
    };
  }
}
