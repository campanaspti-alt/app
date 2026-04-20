"use client";
import Link from "next/link";
import { Building2, CheckCircle, XCircle, Clock } from "lucide-react";
import type { ClientList } from "@/types";
import { COUNTRY_FLAGS, formatDate } from "@/types";
import { cn } from "@/lib/utils";

interface Props {
  client: ClientList;
}

export default function ClientCard({ client }: Props) {
  const flag = COUNTRY_FLAGS[client.country] ?? "🌎";

  return (
    <Link
      href={`/clients/${client.id}/dashboard`}
      className="block bg-white rounded-xl border border-gray-200 p-5 hover:border-pti-gold hover:shadow-md transition-all group"
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-pti-dark flex items-center justify-center text-white font-bold text-sm group-hover:bg-pti-gold transition-colors">
            {client.name.charAt(0).toUpperCase()}
          </div>
          <div>
            <p className="font-semibold text-gray-900 text-sm">{client.name}</p>
            <p className="text-xs text-gray-500">{client.company}</p>
          </div>
        </div>
        <span className="text-lg">{flag}</span>
      </div>

      <div className="flex items-center gap-3 mb-3">
        <div className={cn("flex items-center gap-1 text-xs", client.has_google ? "text-blue-600" : "text-gray-300")}>
          <CheckCircle size={12} className={client.has_google ? "" : "opacity-30"} />
          <span>Google</span>
        </div>
        <div className={cn("flex items-center gap-1 text-xs", client.has_meta ? "text-purple-600" : "text-gray-300")}>
          <CheckCircle size={12} className={client.has_meta ? "" : "opacity-30"} />
          <span>Meta</span>
        </div>
      </div>

      <div className="flex items-center gap-1 text-xs text-gray-400">
        <Clock size={11} />
        {client.last_sync ? formatDate(client.last_sync) : "Sin sync"}
      </div>
    </Link>
  );
}
