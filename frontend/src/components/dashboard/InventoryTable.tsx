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
      <span className="inline-flex items-center gap-1 text-xs bg-red-500/15 text-red-400 border border-red-500/20 rounded-full px-2 py-0.5">
        <AlertTriangle className="w-3 h-3" /> LOW
      </span>
    );
  }
  if (qty < reorderPoint * 1.5) {
    return <span className="text-xs bg-yellow-500/15 text-yellow-400 border border-yellow-500/20 rounded-full px-2 py-0.5">WATCH</span>;
  }
  return <span className="text-xs bg-emerald-500/15 text-emerald-400 border border-emerald-500/20 rounded-full px-2 py-0.5">OK</span>;
}

export function InventoryTable({ items, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="space-y-2">
        {[...Array(8)].map((_, i) => (
          <div key={i} className="h-14 bg-gray-800 rounded-xl animate-pulse" />
        ))}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-2xl border border-gray-800">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-gray-900 border-b border-gray-800">
            {['SKU', 'Product', 'Warehouse', 'On Hand', 'Available', 'Reserved', 'Reorder Pt.', 'Expiry', 'Status'].map((h) => (
              <th key={h} className="text-left px-4 py-3 text-xs font-semibold text-gray-400 whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-800">
          {items.map((item) => (
            <tr
              key={item.id}
              className={clsx(
                'hover:bg-gray-800/50 transition-colors',
                item.isLowStock && 'bg-red-950/10',
              )}
            >
              <td className="px-4 py-3 font-mono text-xs text-gray-400">{item.product.sku}</td>
              <td className="px-4 py-3">
                <div className="flex items-center gap-2">
                  {item.product.requiresColdChain && (
                    <Snowflake className="w-3.5 h-3.5 text-blue-400 flex-shrink-0" />
                  )}
                  <span className="text-white font-medium">{item.product.name}</span>
                </div>
              </td>
              <td className="px-4 py-3 text-gray-300">{item.warehouse.name}</td>
              <td className="px-4 py-3 text-white font-medium">
                {item.quantityOnHand.toLocaleString()} <span className="text-gray-500 text-xs">{item.product.unitOfMeasure}</span>
              </td>
              <td className={clsx('px-4 py-3 font-semibold', item.isLowStock ? 'text-red-400' : 'text-emerald-400')}>
                {item.quantityAvailable.toLocaleString()}
              </td>
              <td className="px-4 py-3 text-gray-400">{item.quantityReserved.toLocaleString()}</td>
              <td className="px-4 py-3 text-gray-400">{item.product.reorderPoint.toLocaleString()}</td>
              <td className="px-4 py-3">
                {item.expiryDate ? (
                  <span className={clsx('text-xs', new Date(item.expiryDate) < new Date() ? 'text-red-400' : 'text-gray-300')}>
                    {format(parseISO(item.expiryDate), 'dd MMM yyyy')}
                  </span>
                ) : (
                  <span className="text-gray-600">—</span>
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
        <div className="text-center py-12 text-gray-500">No inventory items found.</div>
      )}
    </div>
  );
}
