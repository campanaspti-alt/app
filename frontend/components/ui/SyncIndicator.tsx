"use client";
import { RefreshCw } from "lucide-react";
import { cn, formatDate } from "@/lib/utils";

interface Props {
  lastSync?: string;
  loading?: boolean;
  onSync?: () => void;
}

export default function SyncIndicator({ lastSync, loading, onSync }: Props) {
  return (
    <div className="flex items-center gap-2">
      {lastSync && (
        <span className="text-xs text-gray-400">
          Sync: {formatDate(lastSync)}
        </span>
      )}
      <button
        onClick={onSync}
        disabled={loading}
        title="Sync manual"
        className={cn(
          "p-1.5 rounded-lg text-gray-400 hover:text-pti-gold hover:bg-pti-gold/10 transition-colors",
          loading && "animate-spin text-pti-gold"
        )}
      >
        <RefreshCw size={14} />
      </button>
    </div>
  );
}
