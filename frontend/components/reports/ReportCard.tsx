"use client";
import { FileText, Share2, Download, Trash2, Clock } from "lucide-react";
import { formatDate } from "@/lib/utils";
import type { Report } from "@/types";

interface Props {
  report: Report;
  onShare?: () => void;
  onExportPdf?: () => void;
  onExportCsv?: () => void;
  onDelete?: () => void;
  onClick?: () => void;
}

export default function ReportCard({ report, onShare, onExportPdf, onExportCsv, onDelete, onClick }: Props) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 hover:border-pti-gold/50 transition-colors">
      <div className="flex items-start justify-between gap-3 mb-3">
        <button onClick={onClick} className="flex items-center gap-3 flex-1 min-w-0 text-left">
          <div className="w-9 h-9 rounded-lg bg-pti-dark/10 flex items-center justify-center flex-shrink-0">
            <FileText size={16} className="text-pti-dark" />
          </div>
          <div className="min-w-0">
            <p className="font-semibold text-gray-900 text-sm truncate">{report.name}</p>
            {report.created_by && (
              <p className="text-xs text-gray-500">{report.created_by.name}</p>
            )}
          </div>
        </button>
      </div>

      <div className="flex items-center gap-1 text-xs text-gray-400 mb-4">
        <Clock size={11} />
        <span>Creado {formatDate(report.created_at)}</span>
        {report.last_run_at && <span>· Ejecutado {formatDate(report.last_run_at)}</span>}
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        <button
          onClick={onShare}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-gray-200 rounded-lg text-gray-600 hover:border-pti-gold hover:text-pti-gold transition-colors"
        >
          <Share2 size={12} />
          Compartir
        </button>
        <button
          onClick={onExportPdf}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-gray-200 rounded-lg text-gray-600 hover:border-pti-dark hover:text-pti-dark transition-colors"
        >
          <Download size={12} />
          PDF
        </button>
        <button
          onClick={onExportCsv}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-gray-200 rounded-lg text-gray-600 hover:border-pti-green hover:text-pti-green transition-colors"
        >
          <Download size={12} />
          CSV
        </button>
        <button
          onClick={onDelete}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs border border-gray-200 rounded-lg text-gray-400 hover:border-pti-red hover:text-pti-red transition-colors ml-auto"
        >
          <Trash2 size={12} />
        </button>
      </div>
    </div>
  );
}
