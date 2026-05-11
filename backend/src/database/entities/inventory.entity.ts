import {
  Entity, PrimaryGeneratedColumn, Column, ManyToOne,
  JoinColumn, CreateDateColumn, UpdateDateColumn,
} from 'typeorm';

@Entity('products')
export class Product {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column({ unique: true, length: 50 }) sku: string;
  @Column({ length: 200 }) name: string;
  @Column({ type: 'text', nullable: true }) description: string;
  @Column({ name: 'category_id', type: 'uuid' }) categoryId: string;
  @Column({ name: 'unit_of_measure', length: 20 }) unitOfMeasure: string;
  @Column({ name: 'unit_cost', type: 'decimal', precision: 12, scale: 2 }) unitCost: number;
  @Column({ name: 'selling_price', type: 'decimal', precision: 12, scale: 2, nullable: true }) sellingPrice: number;
  @Column({ name: 'reorder_point', default: 100 }) reorderPoint: number;
  @Column({ name: 'reorder_quantity', default: 500 }) reorderQuantity: number;
  @Column({ name: 'shelf_life_days', nullable: true }) shelfLifeDays: number;
  @Column({ name: 'requires_cold_chain', default: false }) requiresColdChain: boolean;
  @Column({ name: 'is_active', default: true }) isActive: boolean;
  @CreateDateColumn({ name: 'created_at' }) createdAt: Date;
  @UpdateDateColumn({ name: 'updated_at' }) updatedAt: Date;
}

@Entity('warehouses')
export class Warehouse {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column({ unique: true, length: 20 }) code: string;
  @Column({ length: 100 }) name: string;
  @Column({ length: 200 }) location: string;
  @Column({ length: 100 }) city: string;
  @Column({ name: 'is_cold_storage', default: false }) isColdStorage: boolean;
  @Column({ name: 'manager_name', length: 100, nullable: true }) managerName: string;
  @Column({ length: 20, default: 'active' }) status: string;
  @CreateDateColumn({ name: 'created_at' }) createdAt: Date;
}

@Entity('inventory')
export class Inventory {
  @PrimaryGeneratedColumn('uuid') id: string;

  @Column({ name: 'product_id', type: 'uuid' }) productId: string;
  @ManyToOne(() => Product) @JoinColumn({ name: 'product_id' }) product: Product;

  @Column({ name: 'warehouse_id', type: 'uuid' }) warehouseId: string;
  @ManyToOne(() => Warehouse) @JoinColumn({ name: 'warehouse_id' }) warehouse: Warehouse;

  @Column({ name: 'quantity_on_hand', default: 0 }) quantityOnHand: number;
  @Column({ name: 'quantity_reserved', default: 0 }) quantityReserved: number;
  @Column({ name: 'quantity_available', type: 'int', generatedType: 'STORED',
    asExpression: 'quantity_on_hand - quantity_reserved' }) quantityAvailable: number;
  @Column({ name: 'lot_number', length: 50, nullable: true }) lotNumber: string;
  @Column({ name: 'expiry_date', type: 'date', nullable: true }) expiryDate: string;
  @UpdateDateColumn({ name: 'updated_at' }) updatedAt: Date;
}

@Entity('expiry_records')
export class ExpiryRecord {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column({ name: 'product_id', type: 'uuid' }) productId: string;
  @ManyToOne(() => Product) @JoinColumn({ name: 'product_id' }) product: Product;
  @Column({ name: 'warehouse_id', type: 'uuid' }) warehouseId: string;
  @ManyToOne(() => Warehouse) @JoinColumn({ name: 'warehouse_id' }) warehouse: Warehouse;
  @Column({ name: 'lot_number', length: 50 }) lotNumber: string;
  @Column() quantity: number;
  @Column({ name: 'expiry_date', type: 'date' }) expiryDate: string;
  @Column({ length: 20, default: 'active' }) status: string;
}
