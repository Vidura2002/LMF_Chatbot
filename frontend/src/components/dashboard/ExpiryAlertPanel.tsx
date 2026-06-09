import { format, parseISO } from 'date-fns';
import { AlertTriangle, Clock } from 'lucide-react';
import type { ExpiryRecord } from '../../types';
import clsx from 'clsx';

const RISK_STYLES: Record<string, string> = {
  expired: 'bg-white border-l-4 border-l-red-500 border border-gray-200',
  critical: 'bg-white border-l-4 border-l-brand border border-gray-200',
  warning: 'bg-white border-l-4 border-l-yellow-400 border border-gray-200',
  monitor: 'bg-white border-l-4 border-l-blue-400 border border-gray-200',
  safe: 'bg-white border-l-4 border-l-emerald-400 border border-gray-200',
};

const RISK_TEXT: Record<string, string> = {
  expired: 'text-red-600',
  critical: 'text-brand',
  warning: 'text-yellow-600',
  monitor: 'text-blue-600',
  safe: 'text-emerald-600',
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
          <div key={i} className="h-16 bg-gray-100 rounded-xl animate-pulse" />
        ))}
      </div>
    );
  }

  if (records.length === 0) {
    return (
      <div className="text-center py-8 text-gray-400">
        <Clock className="w-8 h-8 mx-auto mb-2 opacity-30" />
        <p>No expiry alerts in this period.</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {records.map((rec) => {
        const riskLevel = rec.riskLevel || 'monitor';
        return (
          <div
            key={rec.id}
            className={clsx(
              'flex items-center justify-between p-3 rounded-xl shadow-sm',
              RISK_STYLES[riskLevel] || RISK_STYLES.monitor,
            )}
          >
            <div className="flex items-center gap-3 min-w-0">
              <AlertTriangle className={clsx('w-4 h-4 flex-shrink-0', RISK_TEXT[riskLevel] || RISK_TEXT.monitor)} />
              <div className="min-w-0">
                <p className="text-sm font-medium text-gray-900 truncate">{rec.product.name}</p>
                <p className="text-xs text-gray-500">
                  {rec.warehouse.name} · Lot: {rec.lotNumber} · Qty: {rec.quantity}
                </p>
              </div>
            </div>
            <div className="text-right flex-shrink-0 ml-4">
              <p className={clsx('text-sm font-bold', RISK_TEXT[riskLevel] || RISK_TEXT.monitor)}>
                {rec.daysToExpiry < 0 ? 'EXPIRED' : `${rec.daysToExpiry}d`}
              </p>
              <p className="text-xs text-gray-400">
                {format(parseISO(rec.expiryDate), 'dd MMM yy')}
              </p>
            </div>
          </div>
        );
      })}
    </div>
  );
}
