"use client";
import { formatCompact, formatPercent } from "@/lib/utils";

interface Props {
  impressions: number;
  clicks: number;
  addToCart: number;
  checkoutInitiated: number;
  purchases: number;
}

function FunnelStep({
  label,
  value,
  rate,
  width,
  color,
}: {
  label: string;
  value: number;
  rate?: string;
  width: number;
  color: string;
}) {
  return (
    <div className="flex items-center gap-3">
      <div className="flex-1">
        <div className="flex justify-between mb-1">
          <span className="text-xs text-gray-600">{label}</span>
          <div className="flex items-center gap-2">
            {rate && <span className="text-xs text-gray-400">{rate}</span>}
            <span className="text-xs font-semibold text-gray-800">{formatCompact(value)}</span>
          </div>
        </div>
        <div className="h-5 bg-gray-100 rounded-full overflow-hidden">
          <div
            className="h-full rounded-full transition-all"
            style={{ width: `${width}%`, background: color }}
          />
        </div>
      </div>
    </div>
  );
}

export default function ConversionFunnel({
  impressions,
  clicks,
  addToCart,
  checkoutInitiated,
  purchases,
}: Props) {
  const max = impressions || 1;
  const rate = (a: number, b: number) =>
    b > 0 ? formatPercent((a / b) * 100, 1) : "—";

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <h3 className="font-semibold text-pti-dark text-sm mb-4">Embudo de conversión</h3>
      <div className="space-y-3">
        <FunnelStep label="Impresiones" value={impressions} width={100} color="#0A1628" />
        <FunnelStep
          label="Clics"
          value={clicks}
          rate={rate(clicks, impressions)}
          width={(clicks / max) * 100}
          color="#378ADD"
        />
        <FunnelStep
          label="Agregado al carrito"
          value={addToCart}
          rate={rate(addToCart, clicks)}
          width={(addToCart / max) * 100}
          color="#7F77DD"
        />
        <FunnelStep
          label="Inicio de checkout"
          value={checkoutInitiated}
          rate={rate(checkoutInitiated, addToCart)}
          width={(checkoutInitiated / max) * 100}
          color="#E8A020"
        />
        <FunnelStep
          label="Compras"
          value={purchases}
          rate={rate(purchases, checkoutInitiated)}
          width={(purchases / max) * 100}
          color="#2D7D46"
        />
      </div>
    </div>
  );
}
