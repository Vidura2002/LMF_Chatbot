import { format, parseISO } from 'date-fns';
import { AlertTriangle, Clock } from 'lucide-react';
import type { ExpiryRecord } from '../../types';
import clsx from 'clsx';

const RISK_STYLES: Record<string, string> = {
  expired: 'bg-red-500/20 text-red-400 border-red-500/30',
  critical: 'bg-orange-500/15 text-orange-400 border-orange-500/25',
  warning: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/20',
  monitor: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
  safe: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
};

export function ExpiryAlertPanel({
  records,
  isLoading,
}: {
  records: ExpiryRecord[];
  isLoading: boolean;
}) {
  if (isLoading) {
    return (
      <div className="space-y-3">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="h-16 bg-gray-800 rounded-xl animate-pulse" />
        ))}
      </div>
    );
  }

  if (records.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <Clock className="w-8 h-8 mx-auto mb-2 opacity-30" />
        <p>No expiry alerts in this period.</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {records.map((rec) => (
        <div
          key={rec.id}
          className={clsx(
            'flex items-center justify-between p-3 rounded-xl border',
            RISK_STYLES[rec.riskLevel] || RISK_STYLES.monitor,
          )}
        >
          <div className="flex items-center gap-3 min-w-0">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <div className="min-w-0">
              <p className="text-sm font-medium truncate">{rec.product.name}</p>
              <p className="text-xs opacity-70">
                {rec.warehouse.name} · Lot: {rec.lotNumber} · Qty: {rec.quantity}
              </p>
            </div>
          </div>
          <div className="text-right flex-shrink-0 ml-4">
            <p className="text-sm font-bold">
              {rec.daysToExpiry < 0 ? 'EXPIRED' : `${rec.daysToExpiry}d`}
            </p>
            <p className="text-xs opacity-70">
              {format(parseISO(rec.expiryDate), 'dd MMM yy')}
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}
