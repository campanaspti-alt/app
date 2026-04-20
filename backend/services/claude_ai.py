import json
import logging
from datetime import datetime
import anthropic
import redis.asyncio as aioredis
from config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Sos un analista senior de performance marketing de PTI Consulting Partner,
consultora especializada en e-commerce, marketplaces y transformación digital
con presencia en Latinoamérica y España. Tus análisis están orientados a
resultados de negocio concretos: ventas, ROAS, costo por adquisición,
crecimiento de revenue. Usás lenguaje profesional pero claro y directo.
Siempre respondés en español. Cuando des recomendaciones, son específicas
y accionables, no genéricas."""


class ClaudeAIService:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._redis = None

    async def get_redis(self):
        if not self._redis:
            self._redis = await aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        return self._redis

    async def get_insights(
        self,
        client_name: str,
        country: str,
        start_date: str,
        end_date: str,
        metrics: dict,
        previous_metrics: dict,
        top_campaigns: list,
        cache_key: str,
    ) -> dict:
        redis = await self.get_redis()

        cached = await redis.get(cache_key)
        if cached:
            result = json.loads(cached)
            result["cached"] = True
            return result

        user_prompt = f"""Analizá los datos de campañas publicitarias del cliente {client_name} ({country})
para el período {start_date} al {end_date}.

MÉTRICAS DEL PERÍODO ACTUAL:
{json.dumps(metrics, indent=2, ensure_ascii=False)}

MÉTRICAS DEL PERÍODO ANTERIOR (para comparación):
{json.dumps(previous_metrics, indent=2, ensure_ascii=False)}

TOP CAMPAÑAS:
{json.dumps(top_campaigns, indent=2, ensure_ascii=False)}

Respondé ÚNICAMENTE con este JSON sin texto adicional ni backticks:
{{
  "summary": "Resumen ejecutivo en 2-3 oraciones enfocado en resultados de negocio y la evolución vs período anterior",
  "top_insights": [
    {{
      "title": "Título corto del insight",
      "description": "Explicación concreta con datos específicos del análisis",
      "impact": "high|medium|low"
    }}
  ],
  "recommendations": [
    {{
      "action": "Acción concreta a tomar",
      "reason": "Por qué esta acción basada en los datos",
      "expected_impact": "Impacto esperado cuantificado si es posible",
      "priority": "high|medium|low"
    }}
  ],
  "alerts": [
    {{
      "type": "warning|info|danger",
      "message": "Descripción del alerta",
      "campaign": "Nombre de la campaña si aplica o null"
    }}
  ]
}}"""

        message = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        content = message.content[0].text.strip()
        # Remove potential markdown fences
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        content = content.strip()

        result = json.loads(content)
        result["generated_at"] = datetime.utcnow().isoformat()
        result["cached"] = False

        await redis.setex(cache_key, 3600, json.dumps(result, ensure_ascii=False))
        return result

    async def get_campaign_analysis(
        self,
        client_name: str,
        campaign_name: str,
        metrics_evolution: list,
        comparison: list,
        cache_key: str,
    ) -> dict:
        redis = await self.get_redis()

        cached = await redis.get(cache_key)
        if cached:
            result = json.loads(cached)
            result["cached"] = True
            return result

        user_prompt = f"""Realizá un análisis profundo de la campaña "{campaign_name}" del cliente {client_name}.

EVOLUCIÓN DE MÉTRICAS (últimos 30 días):
{json.dumps(metrics_evolution, indent=2, ensure_ascii=False)}

COMPARATIVA CON OTRAS CAMPAÑAS DEL CLIENTE:
{json.dumps(comparison, indent=2, ensure_ascii=False)}

Respondé ÚNICAMENTE con este JSON:
{{
  "summary": "Resumen ejecutivo del rendimiento de la campaña",
  "performance_analysis": "Análisis detallado de la evolución de métricas clave",
  "causes": ["Causa identificada 1", "Causa identificada 2"],
  "suggestions": [
    {{
      "action": "Acción específica",
      "expected_impact": "Resultado esperado",
      "urgency": "high|medium|low"
    }}
  ],
  "benchmark_vs_account": "Comparativa vs otras campañas",
  "generated_at": "{datetime.utcnow().isoformat()}"
}}"""

        message = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )

        content = message.content[0].text.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        content = content.strip()

        result = json.loads(content)
        result["cached"] = False
        await redis.setex(cache_key, 3600, json.dumps(result, ensure_ascii=False))
        return result
