import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, Cell, ReferenceLine,
} from 'recharts';
import type { InventoryItem } from '../../types';

interface Props {
  items: InventoryItem[];
  isLoading: boolean;
}

export function StockLevelChart({ items, isLoading }: Props) {
  if (isLoading) {
    return <div className="h-64 bg-gray-800 rounded-xl animate-pulse" />;
  }

  // Show top 15 products by on-hand quantity
  const data = items
    .slice(0, 15)
    .map((item) => ({
      name: item.product.name.length > 20
        ? item.product.name.slice(0, 20) + '…'
        : item.product.name,
      available: item.quantityAvailable,
      reserved: item.quantityReserved,
      reorderPoint: item.product.reorderPoint,
      isLowStock: item.isLowStock,
    }));

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (!active || !payload) return null;
    return (
      <div className="bg-gray-800 border border-gray-700 rounded-xl p-3 text-xs">
        <p className="text-white font-medium mb-1">{label}</p>
        {payload.map((p: any) => (
          <p key={p.name} style={{ color: p.fill || p.color }}>
            {p.name}: {p.value?.toLocaleString()}
          </p>
        ))}
      </div>
    );
  };

  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 60 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" vertical={false} />
        <XAxis
          dataKey="name"
          tick={{ fill: '#9ca3af', fontSize: 10 }}
          angle={-40}
          textAnchor="end"
          interval={0}
        />
        <YAxis tick={{ fill: '#9ca3af', fontSize: 10 }} />
        <Tooltip content={<CustomTooltip />} />
        <Bar dataKey="available" name="Available" radius={[4, 4, 0, 0]}>
          {data.map((entry, index) => (
            <Cell
              key={index}
              fill={entry.isLowStock ? '#f97316' : '#10b981'}
              opacity={0.85}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
