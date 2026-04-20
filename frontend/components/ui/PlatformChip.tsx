"use client";
import { cn } from "@/lib/utils";

interface Props {
  platform: string;
  size?: "sm" | "md";
}

const PLATFORM_CONFIG: Record<string, { label: string; bg: string; text: string; dot: string }> = {
  google: { label: "Google", bg: "bg-blue-100", text: "text-blue-700", dot: "bg-[#378ADD]" },
  meta: { label: "Meta", bg: "bg-purple-100", text: "text-purple-700", dot: "bg-[#7F77DD]" },
  excel: { label: "Excel", bg: "bg-emerald-100", text: "text-emerald-700", dot: "bg-[#2D7D46]" },
  sheets: { label: "Sheets", bg: "bg-teal-100", text: "text-teal-700", dot: "bg-teal-500" },
};

export default function PlatformChip({ platform, size = "sm" }: Props) {
  const cfg = PLATFORM_CONFIG[platform?.toLowerCase()] ?? {
    label: platform,
    bg: "bg-gray-100",
    text: "text-gray-600",
    dot: "bg-gray-400",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full font-medium",
        cfg.bg, cfg.text,
        size === "sm" ? "px-2 py-0.5 text-xs" : "px-3 py-1 text-sm"
      )}
    >
      <span className={cn("rounded-full", cfg.dot, size === "sm" ? "w-1.5 h-1.5" : "w-2 h-2")} />
      {cfg.label}
    </span>
  );
}
