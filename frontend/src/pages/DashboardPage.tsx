import { useQuery } from '@tanstack/react-query';
import { inventoryApi } from '../services/api';
import { useAuthStore } from '../store/authStore';
import { DashboardStatCards } from '../components/dashboard/DashboardStats';
import { InventoryTable } from '../components/dashboard/InventoryTable';
import { ExpiryAlertPanel } from '../components/dashboard/ExpiryAlertPanel';
import { StockLevelChart } from '../components/dashboard/StockLevelChart';

export function DashboardPage() {
  const { user } = useAuthStore();
  const wh = user?.warehouseId ?? undefined;

  const statsQuery = useQuery({
    queryKey: ['dashboard', wh],
    queryFn: () => inventoryApi.getDashboard(wh).then((r) => r.data),
    refetchInterval: 60_000,
  });

  const inventoryQuery = useQuery({
    queryKey: ['inventory', wh],
    queryFn: () => inventoryApi.getList(wh).then((r) => r.data),
    refetchInterval: 60_000,
  });

  const expiryQuery = useQuery({
    queryKey: ['expiry', wh],
    queryFn: () => inventoryApi.getExpiryAlerts(30, wh).then((r) => r.data),
    refetchInterval: 60_000,
  });

  const lowStockQuery = useQuery({
    queryKey: ['low-stock', wh],
    queryFn: () => inventoryApi.getLowStock(wh).then((r) => r.data),
    refetchInterval: 60_000,
  });

  return (
    <div className="p-6 space-y-6 overflow-y-auto">
      <div>
        <h1 className="text-xl font-bold text-white">Inventory Dashboard</h1>
        <p className="text-sm text-gray-400 mt-1">
          Real-time overview across all Lanka Milk Foods warehouses
        </p>
      </div>

      {/* Stats */}
      <DashboardStatCards
        stats={statsQuery.data ?? {
          totalProducts: 0, totalUnits: 0, availableUnits: 0,
          lowStockCount: 0, expiryAlertCount: 0, criticalExpiryCount: 0,
        }}
        isLoading={statsQuery.isLoading}
      />

      {/* Charts + Expiry Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-gray-900 rounded-2xl border border-gray-800 p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Stock Availability by Product</h3>
          <StockLevelChart items={inventoryQuery.data ?? []} isLoading={inventoryQuery.isLoading} />
        </div>

        <div className="bg-gray-900 rounded-2xl border border-gray-800 p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white">Expiry Alerts</h3>
            {expiryQuery.data && expiryQuery.data.length > 0 && (
              <span className="text-xs bg-orange-500/20 text-orange-400 border border-orange-500/30 rounded-full px-2 py-0.5">
                {expiryQuery.data.length} items
              </span>
            )}
          </div>
          <ExpiryAlertPanel
            records={expiryQuery.data ?? []}
            isLoading={expiryQuery.isLoading}
          />
        </div>
      </div>

      {/* Low Stock Alert */}
      {(lowStockQuery.data?.length ?? 0) > 0 && (
        <div className="bg-red-950/20 rounded-2xl border border-red-500/20 p-5">
          <h3 className="text-sm font-semibold text-red-400 mb-4">
            Low Stock Alert — {lowStockQuery.data!.length} products below reorder point
          </h3>
          <InventoryTable items={lowStockQuery.data!} isLoading={lowStockQuery.isLoading} />
        </div>
      )}

      {/* Full Inventory Table */}
      <div className="bg-gray-900 rounded-2xl border border-gray-800 p-5">
        <h3 className="text-sm font-semibold text-white mb-4">Full Inventory</h3>
        <InventoryTable
          items={inventoryQuery.data ?? []}
          isLoading={inventoryQuery.isLoading}
        />
      </div>
    </div>
  );
}
