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
    color: 'text-blue-400',
    bg: 'bg-blue-500/10',
    border: 'border-blue-500/20',
  },
  {
    label: 'Units Available',
    value: stats.availableUnits.toLocaleString(),
    icon: Warehouse,
    color: 'text-emerald-400',
    bg: 'bg-emerald-500/10',
    border: 'border-emerald-500/20',
  },
  {
    label: 'Low Stock Items',
    value: stats.lowStockCount,
    icon: TrendingDown,
    color: stats.lowStockCount > 0 ? 'text-orange-400' : 'text-emerald-400',
    bg: stats.lowStockCount > 0 ? 'bg-orange-500/10' : 'bg-emerald-500/10',
    border: stats.lowStockCount > 0 ? 'border-orange-500/20' : 'border-emerald-500/20',
    alert: stats.lowStockCount > 0,
  },
  {
    label: 'Expiry Alerts (30d)',
    value: stats.expiryAlertCount,
    icon: Clock,
    color: stats.expiryAlertCount > 0 ? 'text-yellow-400' : 'text-emerald-400',
    bg: stats.expiryAlertCount > 0 ? 'bg-yellow-500/10' : 'bg-emerald-500/10',
    border: stats.expiryAlertCount > 0 ? 'border-yellow-500/20' : 'border-emerald-500/20',
    alert: stats.expiryAlertCount > 0,
  },
  {
    label: 'Critical Expiry',
    value: stats.criticalExpiryCount,
    icon: AlertTriangle,
    color: stats.criticalExpiryCount > 0 ? 'text-red-400' : 'text-emerald-400',
    bg: stats.criticalExpiryCount > 0 ? 'bg-red-500/10' : 'bg-emerald-500/10',
    border: stats.criticalExpiryCount > 0 ? 'border-red-500/20' : 'border-emerald-500/20',
    alert: stats.criticalExpiryCount > 0,
  },
];

export function DashboardStatCards({ stats, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="bg-gray-800 rounded-2xl p-4 animate-pulse h-24" />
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
            'bg-gray-900 rounded-2xl p-4 border transition-all',
            border,
            alert && 'ring-1 ring-offset-1 ring-offset-gray-950',
            alert && border.replace('border-', 'ring-'),
          )}
        >
          <div className={clsx('w-9 h-9 rounded-xl flex items-center justify-center mb-3', bg)}>
            <Icon className={clsx('w-5 h-5', color)} />
          </div>
          <p className={clsx('text-2xl font-bold', color)}>{value}</p>
          <p className="text-xs text-gray-400 mt-0.5">{label}</p>
        </div>
      ))}
    </div>
  );
}
