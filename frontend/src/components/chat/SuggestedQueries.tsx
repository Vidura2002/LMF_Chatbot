import { Database, FileText, AlertTriangle, BarChart2, Truck } from 'lucide-react';

const SUGGESTIONS = [
  { icon: Database,      label: 'Stock Levels',        query: 'Show me current stock levels for all products' },
  { icon: AlertTriangle, label: 'Low Stock',            query: 'Which products are currently below their reorder point?' },
  { icon: AlertTriangle, label: 'Expiry Alerts',        query: 'What products are expiring in the next 7 days?' },
  { icon: BarChart2,     label: 'Dashboard',            query: 'Give me an inventory analytics summary' },
  { icon: Truck,         label: 'Procurement',          query: 'What are our current active procurement orders?' },
  { icon: FileText,      label: 'Cold Chain Policy',    query: 'What is our cold chain handling procedure for fresh milk?' },
];

export function SuggestedQueries({ onSelect }: { onSelect: (q: string) => void }) {
  return (
    <div className="grid grid-cols-2 gap-2 w-full max-w-lg">
      {SUGGESTIONS.map(({ icon: Icon, label, query }) => (
        <button
          key={label}
          onClick={() => onSelect(query)}
          className="flex items-center gap-2 px-3 py-2.5 bg-white hover:bg-gray-50
                     border border-gray-200 hover:border-gray-300 rounded-xl text-left
                     transition-colors group shadow-sm"
        >
          <Icon className="w-4 h-4 text-brand flex-shrink-0" />
          <span className="text-xs text-gray-600 group-hover:text-gray-900 transition-colors">
            {label}
          </span>
        </button>
      ))}
    </div>
  );
}
