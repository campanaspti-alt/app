"use client";
import { useState, useEffect, useRef } from "react";
import { useParams } from "next/navigation";
import { Link2, Link2Off, Upload, ExternalLink, CheckCircle, XCircle, FileSpreadsheet, Table } from "lucide-react";
import toast from "react-hot-toast";
import { clientsApi, authApi, importApi } from "@/lib/api";
import type { AdAccount, SyncLog, ImportFile, ExcelPreview, ColumnMapping } from "@/types";
import PageHeader from "@/components/layout/PageHeader";
import StatusPill from "@/components/ui/StatusPill";
import LoadingSpinner from "@/components/shared/LoadingSpinner";
import { formatDate } from "@/lib/utils";

const EXCEL_COLUMNS = [
  { key: "campaign_name", label: "Nombre de campaña", required: true },
  { key: "date", label: "Fecha", required: true },
  { key: "spend", label: "Gasto / Inversión", required: true },
  { key: "impressions", label: "Impresiones" },
  { key: "clicks", label: "Clics" },
  { key: "conversions", label: "Conversiones" },
  { key: "revenue", label: "Revenue / Ingresos" },
  { key: "roas", label: "ROAS" },
  { key: "ctr", label: "CTR" },
  { key: "cpc", label: "CPC" },
  { key: "purchases", label: "Compras" },
  { key: "reach", label: "Alcance" },
  { key: "add_to_cart", label: "Agrego al carrito" },
];

export default function SettingsPage() {
  const { id: clientId } = useParams<{ id: string }>();
  const [accounts, setAccounts] = useState<AdAccount[]>([]);
  const [syncLogs, setSyncLogs] = useState<SyncLog[]>([]);
  const [importHistory, setImportHistory] = useState<ImportFile[]>([]);
  const [loading, setLoading] = useState(true);

  // Import state
  const [preview, setPreview] = useState<ExcelPreview | null>(null);
  const [mapping, setMapping] = useState<Partial<ColumnMapping>>({});
  const [importPlatform, setImportPlatform] = useState("excel");
  const [sheetsUrl, setSheetsUrl] = useState("");
  const [importing, setImporting] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [accs, logs, hist] = await Promise.all([
        clientsApi.accounts(clientId),
        clientsApi.syncStatus(clientId),
        clientsApi.importHistory(clientId),
      ]);
      setAccounts(accs);
      setSyncLogs(logs);
      setImportHistory(hist);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, [clientId]);

  const handleGoogleConnect = async () => {
    try {
      const url = await authApi.googleConnectUrl(clientId);
      window.location.href = url;
    } catch { toast.error("Error al conectar Google Ads"); }
  };

  const handleMetaConnect = async () => {
    try {
      const url = await authApi.metaConnectUrl(clientId);
      window.location.href = url;
    } catch { toast.error("Error al conectar Meta Ads"); }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImporting(true);
    setPreview(null);
    try {
      const result = await importApi.previewExcel(clientId, file);
      setPreview(result);
      setMapping({});
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Error al procesar el archivo");
    } finally {
      setImporting(false);
    }
  };

  const handleSheetsPreview = async () => {
    if (!sheetsUrl.includes("docs.google.com")) {
      toast.error("Ingresá una URL válida de Google Sheets");
      return;
    }
    setImporting(true);
    setPreview(null);
    try {
      const result = await importApi.previewSheets(clientId, sheetsUrl);
      setPreview(result);
      setMapping({});
      setImportPlatform("sheets");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Error al acceder al Google Sheet");
    } finally {
      setImporting(false);
    }
  };

  const handleConfirmImport = async () => {
    if (!preview) return;
    if (!mapping.campaign_name || !mapping.date || !mapping.spend) {
      toast.error("Mapeá al menos: Campaña, Fecha y Gasto");
      return;
    }
    setConfirming(true);
    try {
      const result = await importApi.confirm(clientId, preview.import_id, mapping as ColumnMapping, importPlatform);
      toast.success(`✓ ${result.rows_imported} filas importadas exitosamente`);
      setPreview(null);
      setMapping({});
      setSheetsUrl("");
      fetchData();
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Error al importar");
    } finally {
      setConfirming(false);
    }
  };

  const hasGoogle = accounts.some((a) => a.platform === "google");
  const hasMeta = accounts.some((a) => a.platform === "meta");

  if (loading) return <LoadingSpinner label="Cargando configuración…" className="mt-20" />;

  return (
    <div className="space-y-6 max-w-3xl">
      <PageHeader title="Configuración del cliente" />

      {/* API Connections */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6">
        <h3 className="font-semibold text-pti-dark mb-4">Conexiones de cuentas publicitarias</h3>
        <div className="space-y-3">
          {/* Google */}
          <div className="flex items-center justify-between p-4 rounded-xl border border-gray-100 bg-gray-50">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-[#378ADD]/10 flex items-center justify-center">
                <span className="font-bold text-[#378ADD] text-xs">G</span>
              </div>
              <div>
                <p className="font-medium text-sm text-gray-800">Google Ads</p>
                {hasGoogle ? (
                  <p className="text-xs text-pti-green flex items-center gap-1"><CheckCircle size={11} /> Conectado</p>
                ) : (
                  <p className="text-xs text-gray-400 flex items-center gap-1"><XCircle size={11} /> No conectado</p>
                )}
              </div>
            </div>
            <button
              onClick={handleGoogleConnect}
              className="flex items-center gap-1.5 px-4 py-2 text-sm border border-gray-200 rounded-xl text-gray-600 hover:border-[#378ADD] hover:text-[#378ADD] transition-colors"
            >
              <Link2 size={13} />
              {hasGoogle ? "Reconectar" : "Conectar"}
            </button>
          </div>

          {/* Meta */}
          <div className="flex items-center justify-between p-4 rounded-xl border border-gray-100 bg-gray-50">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-[#7F77DD]/10 flex items-center justify-center">
                <span className="font-bold text-[#7F77DD] text-xs">M</span>
              </div>
              <div>
                <p className="font-medium text-sm text-gray-800">Meta Ads</p>
                {hasMeta ? (
                  <p className="text-xs text-pti-green flex items-center gap-1"><CheckCircle size={11} /> Conectado</p>
                ) : (
                  <p className="text-xs text-gray-400 flex items-center gap-1"><XCircle size={11} /> No conectado</p>
                )}
              </div>
            </div>
            <button
              onClick={handleMetaConnect}
              className="flex items-center gap-1.5 px-4 py-2 text-sm border border-gray-200 rounded-xl text-gray-600 hover:border-[#7F77DD] hover:text-[#7F77DD] transition-colors"
            >
              <Link2 size={13} />
              {hasMeta ? "Reconectar" : "Conectar"}
            </button>
          </div>
        </div>
      </div>

      {/* Import from Excel / Sheets */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6">
        <h3 className="font-semibold text-pti-dark mb-1">Importar datos desde Excel / Google Sheets</h3>
        <p className="text-xs text-gray-500 mb-5">
          Cargá un archivo Excel (.xlsx, .xls, .csv) o vinculá un Google Sheet con datos de campañas.
          El sistema detecta las columnas automáticamente.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-5">
          {/* Excel upload */}
          <div
            onClick={() => fileRef.current?.click()}
            className="flex flex-col items-center justify-center gap-2 p-6 border-2 border-dashed border-gray-200 rounded-xl cursor-pointer hover:border-pti-gold hover:bg-pti-gold/5 transition-all"
          >
            <FileSpreadsheet size={28} className="text-pti-green" />
            <p className="font-medium text-sm text-gray-700">Subir Excel / CSV</p>
            <p className="text-xs text-gray-400">.xlsx, .xls, .csv</p>
          </div>
          <input ref={fileRef} type="file" accept=".xlsx,.xls,.csv" className="hidden" onChange={handleFileUpload} />

          {/* Sheets URL */}
          <div className="flex flex-col gap-2">
            <div className="flex items-center gap-2 mb-1">
              <Table size={18} className="text-teal-500" />
              <p className="font-medium text-sm text-gray-700">Vincular Google Sheets</p>
            </div>
            <input
              value={sheetsUrl}
              onChange={(e) => setSheetsUrl(e.target.value)}
              placeholder="https://docs.google.com/spreadsheets/d/..."
              className="w-full px-3 py-2.5 border border-gray-200 rounded-xl text-xs outline-none focus:border-pti-gold transition-all"
            />
            <button
              onClick={handleSheetsPreview}
              disabled={importing || !sheetsUrl}
              className="px-4 py-2 bg-teal-600 text-white rounded-xl text-sm font-medium hover:bg-teal-700 transition-colors disabled:opacity-60"
            >
              {importing ? "Cargando…" : "Previsualizar"}
            </button>
          </div>
        </div>

        {importing && <LoadingSpinner label="Procesando archivo…" />}

        {/* Preview + mapping */}
        {preview && !importing && (
          <div className="border border-pti-gold/30 rounded-xl p-5 bg-pti-gold/5">
            <div className="flex items-center justify-between mb-3">
              <p className="font-semibold text-pti-dark text-sm">
                {preview.filename} — {preview.row_count} filas detectadas
              </p>
            </div>

            <p className="text-xs text-gray-600 mb-3 font-medium">
              Mapeá las columnas del archivo a las métricas de PTI Analytics:
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mb-4">
              {EXCEL_COLUMNS.map((col) => (
                <div key={col.key} className="flex items-center gap-2">
                  <label className="text-xs text-gray-600 w-32 flex-shrink-0">
                    {col.label}{col.required && <span className="text-pti-red"> *</span>}
                  </label>
                  <select
                    value={mapping[col.key as keyof ColumnMapping] ?? ""}
                    onChange={(e) => setMapping((prev) => ({ ...prev, [col.key]: e.target.value || undefined }))}
                    className="flex-1 px-2 py-1.5 border border-gray-200 rounded-lg text-xs outline-none focus:border-pti-gold bg-white"
                  >
                    <option value="">— no mapear —</option>
                    {preview.detected_columns.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              ))}
            </div>

            {/* Preview table */}
            <div className="overflow-x-auto mb-4">
              <table className="text-xs border-collapse">
                <thead>
                  <tr>
                    {preview.detected_columns.slice(0, 6).map((c) => (
                      <th key={c} className="px-3 py-2 bg-pti-dark text-white text-left font-medium">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {preview.preview.slice(0, 3).map((row, i) => (
                    <tr key={i} className="border-b border-gray-100">
                      {preview.detected_columns.slice(0, 6).map((c) => (
                        <td key={c} className="px-3 py-2 text-gray-700">{String(row[c] ?? "")}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={() => setPreview(null)}
                className="px-4 py-2 border border-gray-200 text-gray-600 rounded-xl text-sm font-medium hover:border-gray-300 transition-colors"
              >
                Cancelar
              </button>
              <button
                onClick={handleConfirmImport}
                disabled={confirming}
                className="px-6 py-2 bg-pti-dark text-white rounded-xl text-sm font-semibold hover:bg-pti-medium transition-colors disabled:opacity-60"
              >
                {confirming ? "Importando…" : "Confirmar importación"}
              </button>
            </div>
          </div>
        )}

        {/* Import history */}
        {importHistory.length > 0 && (
          <div className="mt-5">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Historial de importaciones</p>
            <div className="space-y-2">
              {importHistory.map((f) => (
                <div key={f.id} className="flex items-center justify-between text-xs text-gray-600 bg-gray-50 rounded-lg px-3 py-2">
                  <span className="font-medium truncate max-w-48">{f.filename ?? f.sheets_url ?? "Importación"}</span>
                  <div className="flex items-center gap-3">
                    <span>{f.rows_imported} filas</span>
                    <StatusPill status={f.status} />
                    <span className="text-gray-400">{formatDate(f.created_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Sync history */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6">
        <h3 className="font-semibold text-pti-dark mb-4">Historial de sincronizaciones</h3>
        {syncLogs.length === 0 ? (
          <p className="text-sm text-gray-400 text-center py-6">Sin syncs registrados</p>
        ) : (
          <div className="space-y-2">
            {syncLogs.map((log) => (
              <div key={log.id} className="flex items-center justify-between text-sm bg-gray-50 rounded-xl px-4 py-3">
                <div className="flex items-center gap-3">
                  <StatusPill status={log.status} />
                  <span className="text-gray-600 capitalize font-medium">{log.platform}</span>
                  {log.records_synced > 0 && (
                    <span className="text-gray-400 text-xs">{log.records_synced} registros</span>
                  )}
                </div>
                <div className="text-right">
                  <p className="text-xs text-gray-500">{formatDate(log.created_at)}</p>
                  {log.error_msg && (
                    <p className="text-xs text-pti-red truncate max-w-48">{log.error_msg}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
