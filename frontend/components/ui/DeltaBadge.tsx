"use client";
import { cn, deltaColor, deltaSign, formatDelta } from "@/lib/utils";

interface Props {
  value?: number;
  unit?: string;
  className?: string;
}

export default function DeltaBadge({ value, unit = "%", className }: Props) {
  if (value === undefined || value === null) return <span className="text-gray-400 text-xs">—</span>;

  return (
    <span className={cn("inline-flex items-center gap-0.5 text-xs font-medium", deltaColor(value), className)}>
      <span>{deltaSign(value)}</span>
      <span>{Math.abs(value).toFixed(1)}{unit}</span>
    </span>
  );
}
