// ============================================================
// Shared TypeScript type definitions
// ============================================================

export interface User {
  id: string;
  email: string;
  fullName: string;
  role: 'admin' | 'manager' | 'analyst' | 'viewer';
  warehouseId: string | null;
}

export interface AuthState {
  user: User | null;
  accessToken: string | null;
  isAuthenticated: boolean;
}

// Chat
export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  intent?: string;
  retrievalSource?: string;
  sources?: SourceDocument[];
  confidence?: number;
  processingTimeMs?: number;
  timestamp: Date;
  isLoading?: boolean;
}

export interface SourceDocument {
  content: string;
  source: string;
  metadata: Record<string, unknown>;
}

export interface SendMessageRequest {
  message: string;
  sessionId?: string;
  warehouseContext?: string;
}

export interface ChatResponse {
  sessionId: string;
  message: string;
  intent: string;
  retrievalSource: string;
  sources: SourceDocument[];
  confidence: number;
  processingTimeMs: number;
}

// Inventory
export interface InventoryItem {
  id: string;
  product: {
    id: string;
    sku: string;
    name: string;
    unitOfMeasure: string;
    reorderPoint: number;
    requiresColdChain: boolean;
  };
  warehouse: {
    id: string;
    code: string;
    name: string;
    city: string;
  };
  quantityOnHand: number;
  quantityAvailable: number;
  quantityReserved: number;
  expiryDate: string | null;
  lotNumber: string | null;
  isLowStock: boolean;
  updatedAt: string;
}

export interface ExpiryRecord {
  id: string;
  product: { id: string; sku: string; name: string };
  warehouse: { id: string; name: string; city: string };
  lotNumber: string;
  quantity: number;
  expiryDate: string;
  daysToExpiry: number;
  riskLevel: 'expired' | 'critical' | 'warning' | 'monitor' | 'safe';
  status: string;
}

export interface Warehouse {
  id: string;
  code: string;
  name: string;
  city: string;
  isColdStorage: boolean;
  status: string;
  managerName: string;
}

export interface DashboardStats {
  totalProducts: number;
  totalUnits: number;
  availableUnits: number;
  lowStockCount: number;
  expiryAlertCount: number;
  criticalExpiryCount: number;
}
