"use client";
import { cn, statusColor } from "@/lib/utils";

const STATUS_LABELS: Record<string, string> = {
  active: "Activa",
  paused: "Pausada",
  removed: "Eliminada",
  ended: "Finalizada",
  running: "Ejecutando",
  success: "Exitoso",
  failed: "Fallido",
  pending: "Pendiente",
  processed: "Procesado",
};

interface Props {
  status: string;
  size?: "sm" | "md";
}

export default function StatusPill({ status, size = "sm" }: Props) {
  const { bg, text } = statusColor(status);
  const label = STATUS_LABELS[status?.toLowerCase()] ?? status;

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full font-medium",
        bg, text,
        size === "sm" ? "px-2 py-0.5 text-xs" : "px-3 py-1 text-sm"
      )}
    >
      {label}
    </span>
  );
}
