import { Package, AlertTriangle, Clock, Warehouse, TrendingDown } from 'lucide-react';
import type { DashboardStats } from '../../types';
import clsx from 'clsx';

interface Props {
  stats: DashboardStats;
  isLoading: boolean;
}

const STAT_CARDS = (stats: DashboardStats) => [
  {
    label: 'Total Products',
    value: stats.totalProducts.toLocaleString(),
    icon: Package,
    color: 'text-gray-700',
    bg: 'bg-gray-100',
    border: 'border-gray-200',
  },
  {
    label: 'Units Available',
    value: stats.availableUnits.toLocaleString(),
    icon: Warehouse,
    color: 'text-gray-700',
    bg: 'bg-gray-100',
    border: 'border-gray-200',
  },
  {
    label: 'Low Stock Items',
    value: stats.lowStockCount,
    icon: TrendingDown,
    color: stats.lowStockCount > 0 ? 'text-gray-900' : 'text-gray-700',
    bg: stats.lowStockCount > 0 ? 'bg-gray-100' : 'bg-gray-100',
    border: stats.lowStockCount > 0 ? 'border-gray-200' : 'border-gray-200',
    alert: stats.lowStockCount > 0,
  },
  {
    label: 'Expiry Alerts (30d)',
    value: stats.expiryAlertCount,
    icon: Clock,
    color: stats.expiryAlertCount > 0 ? 'text-gray-900' : 'text-gray-700',
    bg: stats.expiryAlertCount > 0 ? 'bg-gray-100' : 'bg-gray-100',
    border: stats.expiryAlertCount > 0 ? 'border-gray-200' : 'border-gray-200',
    alert: stats.expiryAlertCount > 0,
  },
  {
    label: 'Critical Expiry Alerts',
    value: stats.criticalExpiryCount,
    icon: AlertTriangle,
    color: stats.criticalExpiryCount > 0 ? 'text-brand' : 'text-gray-700',
    bg: stats.criticalExpiryCount > 0 ? 'bg-brand/10' : 'bg-gray-100',
    border: stats.criticalExpiryCount > 0 ? 'border-brand/30' : 'border-gray-200',
    alert: stats.criticalExpiryCount > 0,
  },
];

export function DashboardStatCards({ stats, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="bg-white rounded-2xl p-4 animate-pulse h-24 border border-gray-200" />
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
      {STAT_CARDS(stats).map(({ label, value, icon: Icon, color, bg, border, alert }) => (
        <div
          key={label}
          className={clsx(
            'bg-white rounded-2xl p-4 border transition-all shadow-sm',
            border,
            alert && border.includes('brand') && 'ring-1 ring-brand/20',
          )}
        >
          <div className={clsx('w-9 h-9 rounded-xl flex items-center justify-center mb-3', bg)}>
            <Icon className={clsx('w-5 h-5', color)} />
          </div>
          <p className={clsx('text-2xl font-bold', color)}>{value}</p>
          <p className="text-xs text-gray-500 mt-0.5">{label}</p>
        </div>
      ))}
    </div>
  );
}
