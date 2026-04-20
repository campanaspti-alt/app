"use client";

export default function AILoader() {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-4">
      <div className="relative w-16 h-16">
        <div className="absolute inset-0 rounded-full border-4 border-pti-gold/20" />
        <div className="absolute inset-0 rounded-full border-4 border-t-pti-gold animate-spin" />
        <div className="absolute inset-2 rounded-full bg-pti-dark flex items-center justify-center">
          <span className="text-pti-gold text-lg font-bold">●</span>
        </div>
      </div>
      <div className="text-center">
        <p className="font-semibold text-pti-dark">Generando análisis IA</p>
        <p className="text-sm text-gray-500 mt-1">Claude está analizando las métricas del período…</p>
      </div>
      <div className="flex gap-1.5">
        {[0, 1, 2].map((i) => (
          <div
            key={i}
            className="w-2 h-2 rounded-full bg-pti-gold animate-bounce"
            style={{ animationDelay: `${i * 0.15}s` }}
          />
        ))}
      </div>
    </div>
  );
}
