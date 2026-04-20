"use client";
import { useState } from "react";
import { Calendar, ChevronDown } from "lucide-react";
import { format } from "date-fns";
import { es } from "date-fns/locale";
import { DayPicker } from "react-day-picker";
import "react-day-picker/dist/style.css";
import type { DatePreset, DateRange } from "@/types";
import { getDateRange, dateToParam } from "@/lib/utils";

const PRESETS: { label: string; value: DatePreset }[] = [
  { label: "Hoy", value: "today" },
  { label: "Ayer", value: "yesterday" },
  { label: "Últimos 7 días", value: "7d" },
  { label: "Últimos 30 días", value: "30d" },
  { label: "Este mes", value: "this_month" },
  { label: "Mes anterior", value: "last_month" },
];

interface Props {
  value: DateRange;
  onChange: (range: DateRange, start: string, end: string) => void;
}

export default function DateRangePicker({ value, onChange }: Props) {
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<{ from?: Date; to?: Date }>({
    from: value.start,
    to: value.end,
  });

  const handlePreset = (preset: DatePreset) => {
    const range = getDateRange(preset);
    setSelected({ from: range.start, to: range.end });
    onChange(range, dateToParam(range.start), dateToParam(range.end));
    setOpen(false);
  };

  const handleCustom = (range: { from?: Date; to?: Date } | undefined) => {
    if (!range) return;
    setSelected(range);
    if (range.from && range.to) {
      const dr = { start: range.from, end: range.to };
      onChange(dr, dateToParam(range.from), dateToParam(range.to));
    }
  };

  const label =
    value.start && value.end
      ? `${format(value.start, "dd MMM", { locale: es })} — ${format(value.end, "dd MMM yyyy", { locale: es })}`
      : "Seleccionar período";

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-2 px-3 py-2 bg-white border border-gray-200 rounded-lg text-sm text-gray-700 hover:border-pti-gold transition-colors"
      >
        <Calendar size={14} className="text-gray-400" />
        <span>{label}</span>
        <ChevronDown size={14} className="text-gray-400" />
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setOpen(false)} />
          <div className="absolute right-0 top-10 z-40 bg-white border border-gray-200 rounded-xl shadow-xl flex">
            <div className="p-3 border-r border-gray-100 min-w-36">
              {PRESETS.map((p) => (
                <button
                  key={p.value}
                  onClick={() => handlePreset(p.value)}
                  className="block w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-pti-gold/10 hover:text-pti-gold rounded-lg transition-colors"
                >
                  {p.label}
                </button>
              ))}
            </div>
            <div className="p-3">
              <DayPicker
                mode="range"
                selected={selected}
                onSelect={handleCustom}
                locale={es}
                numberOfMonths={2}
                className="text-sm"
                classNames={{
                  day_selected: "bg-pti-gold text-white",
                  day_range_middle: "bg-pti-gold/20",
                }}
              />
            </div>
          </div>
        </>
      )}
    </div>
  );
}
