import { format, parseISO } from 'date-fns';
import type { InventoryItem } from '../../types';
import clsx from 'clsx';
import { AlertTriangle, Snowflake } from 'lucide-react';

interface Props {
  items: InventoryItem[];
  isLoading: boolean;
}

function StockBadge({ isLowStock, qty, reorderPoint }: { isLowStock: boolean; qty: number; reorderPoint: number }) {
  if (isLowStock) {
    return (
      <span className="inline-flex items-center gap-1 text-xs bg-red-50 text-red-600 border border-red-200 rounded-full px-2 py-0.5 font-medium">
        <span className="w-1.5 h-1.5 rounded-full bg-red-500" /> Critical
      </span>
    );
  }
  if (qty < reorderPoint * 1.5) {
    return (
      <span className="inline-flex items-center gap-1 text-xs bg-orange-50 text-orange-600 border border-orange-200 rounded-full px-2 py-0.5 font-medium">
        <span className="w-1.5 h-1.5 rounded-full bg-orange-500" /> Low Stock
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-xs bg-emerald-50 text-emerald-600 border border-emerald-200 rounded-full px-2 py-0.5 font-medium">
      <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" /> In Stock
    </span>
  );
}

export function InventoryTable({ items, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="space-y-2">
        {[...Array(8)].map((_, i) => (
          <div key={i} className="h-14 bg-gray-100 rounded-xl animate-pulse" />
        ))}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-2xl border border-gray-200">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-surface-muted border-b border-gray-200">
            {['SKU', 'Product', 'Warehouse', 'On Hand', 'Available', 'Reserved', 'Reorder Pt.', 'Expiry', 'Status'].map((h) => (
              <th key={h} className="text-left px-4 py-3 text-xs font-semibold text-gray-500 whitespace-nowrap uppercase tracking-wide">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {items.map((item) => (
            <tr
              key={item.id}
              className={clsx(
                'hover:bg-gray-50 transition-colors',
                item.isLowStock && 'bg-red-50/50',
              )}
            >
              <td className="px-4 py-3 font-mono text-xs text-gray-500">{item.product.sku}</td>
              <td className="px-4 py-3">
                <div className="flex items-center gap-2">
                  {item.product.requiresColdChain && (
                    <Snowflake className="w-3.5 h-3.5 text-blue-500 flex-shrink-0" />
                  )}
                  <span className="text-gray-900 font-medium">{item.product.name}</span>
                </div>
              </td>
              <td className="px-4 py-3 text-gray-600">{item.warehouse.name}</td>
              <td className="px-4 py-3 text-gray-900 font-medium">
                {item.quantityOnHand.toLocaleString()} <span className="text-gray-400 text-xs">{item.product.unitOfMeasure}</span>
              </td>
              <td className={clsx('px-4 py-3 font-semibold', item.isLowStock ? 'text-red-600' : 'text-gray-900')}>
                {item.quantityAvailable.toLocaleString()}
              </td>
              <td className="px-4 py-3 text-gray-500">{item.quantityReserved.toLocaleString()}</td>
              <td className="px-4 py-3 text-gray-500">{item.product.reorderPoint.toLocaleString()}</td>
              <td className="px-4 py-3">
                {item.expiryDate ? (
                  <span className={clsx('text-xs', new Date(item.expiryDate) < new Date() ? 'text-red-600' : 'text-gray-600')}>
                    {format(parseISO(item.expiryDate), 'dd MMM yyyy')}
                  </span>
                ) : (
                  <span className="text-gray-300">—</span>
                )}
              </td>
              <td className="px-4 py-3">
                <StockBadge
                  isLowStock={item.isLowStock}
                  qty={item.quantityAvailable}
                  reorderPoint={item.product.reorderPoint}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {items.length === 0 && (
        <div className="text-center py-12 text-gray-400">No inventory items found.</div>
      )}
    </div>
  );
}
